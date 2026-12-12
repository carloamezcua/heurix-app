"""Carga inicial idempotente de datos de muestra para StudyTracker.

Lee `data/seed_example.json` y calcula todas las métricas derivadas,
estados DSR y Doble XP pasando estrictamente por `app/domain.py`.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, time, timedelta
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.domain import (
    TRANSFER_MASTERY_XP_BONUS,
    ActivityType,
    DailySequenceType,
    DelayedRecallCheck,
    PerceivedEffort,
    StudyMedium,
    TimerMode,
    TrackingMode,
    WorkActivityType,
    WorkBlockType,
    apply_transfer_boost,
    calculate_duration_minutes,
    calculate_session_xp,
    calculate_work_session_xp,
    classify_daily_sequence,
    classify_progress_layer,
    classify_work_progress_layer,
    determine_mastery_tier,
    determine_time_slot,
    is_in_optimal_window,
    normalize_tag_slug,
    suggest_work_block_type,
    update_topic_memory_state,
)
from app.models import SessionAppliedTopic, SessionTag, StudySession, Subject, Tag, Topic
from app.time_utils import combine_session_datetime, today_local

SEED_FILE = Path(__file__).resolve().parent.parent / "data" / "seed_example.json"


def _parse_hhmm(value: str) -> time:
    hour_str, min_str = value.split(":", 1)
    return time(int(hour_str), int(min_str))


def seed_database(db: Session, seed_path: Path = SEED_FILE) -> bool:
    """Puebla la base de datos si `subjects` está vacía. Devuelve True si insertó datos."""
    already_seeded = db.scalar(select(Subject.id).limit(1)) is not None
    if already_seeded:
        return False

    if not seed_path.exists():
        return False

    raw = json.loads(seed_path.read_text(encoding="utf-8-sig"))
    today_ref = today_local()

    # 1. Materias
    subjects_by_name: dict[str, Subject] = {}
    for item in raw.get("subjects", []):
        subject = Subject(
            name=item["name"],
            context=item["context"],
            tracking_mode=item.get("tracking_mode", "study"),
            color=item["color"],
            weekly_goal_hours=float(item["weekly_goal_hours"]),
        )
        db.add(subject)
        subjects_by_name[subject.name] = subject
    db.flush()

    # 2. Temas (en orden para resolver parent_topic_id)
    topics_by_key: dict[tuple[str, str], Topic] = {}
    topics_by_name: dict[str, Topic] = {}
    for item in raw.get("topics", []):
        subject = subjects_by_name[item["subject"]]
        parent_name = item.get("parent_topic")
        parent_id = (
            topics_by_key[(item["subject"], parent_name)].id
            if parent_name and (item["subject"], parent_name) in topics_by_key
            else None
        )
        exam_offset = item.get("target_exam_days_ahead")
        target_exam_date = (
            today_ref + timedelta(days=int(exam_offset)) if exam_offset is not None else None
        )

        topic = Topic(
            subject_id=subject.id,
            name=item["name"],
            parent_topic_id=parent_id,
            merged_aliases=list(item.get("merged_aliases", [])),
            target_exam_date=target_exam_date,
        )
        db.add(topic)
        db.flush()
        topics_by_key[(item["subject"], topic.name)] = topic
        topics_by_name[topic.name] = topic

    # 3. Sesiones en orden cronológico real para evolucionar DSR, secuencia y Doble XP
    raw_sessions = sorted(
        raw.get("sessions", []),
        key=lambda s: (-int(s["days_ago"]), s["start_time"]),
    )

    day_history: dict[date, list[tuple[int, int | None, int, str]]] = defaultdict(list)
    tags_by_slug: dict[str, Tag] = {}

    for item in raw_sessions:
        subject = subjects_by_name[item["subject"]]
        topic_name = item.get("topic")
        topic = topics_by_key[(item["subject"], topic_name)] if topic_name else None

        session_date = today_ref - timedelta(days=int(item["days_ago"]))
        start_t = _parse_hhmm(item["start_time"])
        end_t = _parse_hhmm(item["end_time"])
        duration = calculate_duration_minutes(start_t, end_t)
        time_slot = determine_time_slot(start_t)
        session_dt = combine_session_datetime(session_date, start_t)

        prior_today = day_history[session_date]
        day_entries = [(sid, tid) for sid, tid, _, _ in prior_today]
        topic_id = topic.id if topic is not None else None
        daily_seq = classify_daily_sequence(day_entries, subject.id, topic_id)
        same_topic_index = (
            sum(1 for _, tid, _, _ in prior_today if tid == topic_id) + 1
            if topic_id is not None
            else 1
        )
        prior_minutes = sum(mins for _, _, mins, _ in prior_today)
        interleaved_already = any(
            seq == DailySequenceType.INTERLEAVED_RELATED.value for _, _, _, seq in prior_today
        )

        tracking_mode = TrackingMode(subject.tracking_mode)
        timer_mode = TimerMode(item["timer_mode"])
        ai_level = int(item["ai_delegation_level"])
        effort = PerceivedEffort(item["perceived_effort"])
        interruptions = int(item.get("interruptions_count", 0))
        post_energy = (
            int(item["post_energy_level"])
            if item.get("post_energy_level") is not None
            else None
        )

        applied_topics = [
            topics_by_name[name]
            for name in item.get("applied_topics", [])
            if name in topics_by_name and topics_by_name[name].id != topic_id
        ]

        if tracking_mode == TrackingMode.WORK:
            activities = [WorkActivityType(a) for a in item["activities"]]
            medium = None
            recall = None
            work_block = (
                WorkBlockType(item["work_block_type"])
                if item.get("work_block_type") is not None
                else suggest_work_block_type(interruptions, duration)
            )
            progress_layer = classify_work_progress_layer(work_block)
            days_since = None
            was_in_optimal = False
            xp = calculate_work_session_xp(
                duration_minutes=duration,
                timer_mode=timer_mode,
                activities=activities,
                work_block_type=work_block,
                ai_delegation_level=ai_level,
                applied_topics_count=len(applied_topics),
                prior_daily_minutes=prior_minutes,
                perceived_effort=effort,
                interruptions_count=interruptions,
                post_energy_level=post_energy,
            )
        else:
            activities = [ActivityType(a) for a in item["activities"]]
            medium = StudyMedium(item["medium"])
            work_block = None
            recall = (
                DelayedRecallCheck(item["delayed_recall_check"])
                if item.get("delayed_recall_check") is not None
                else None
            )
            progress_layer = classify_progress_layer(activities, ai_level)

            days_since = None
            was_in_optimal = False
            if topic is not None and topic.last_reviewed_at is not None:
                delta_days = max(
                    0.0,
                    round((session_dt - topic.last_reviewed_at).total_seconds() / 86400.0, 2),
                )
                days_since = delta_days
                was_in_optimal = is_in_optimal_window(
                    days_since_last_touch=delta_days,
                    stability_days=topic.estimated_stability_days,
                    target_exam_date=topic.target_exam_date,
                    reference_date=session_date,
                )

            xp = calculate_session_xp(
                duration_minutes=duration,
                timer_mode=timer_mode,
                activities=activities,
                medium=medium,
                ai_delegation_level=ai_level,
                delayed_recall_check=recall,
                was_in_optimal_window=was_in_optimal,
                daily_sequence_type=daily_seq,
                same_topic_daily_block_index=same_topic_index,
                applied_topics_count=len(applied_topics),
                prior_daily_minutes=prior_minutes,
                interleaved_bonus_already_awarded_today=interleaved_already,
                perceived_effort=effort,
            )

        session = StudySession(
            subject_id=subject.id,
            topic_id=topic_id,
            session_date=session_date,
            start_time=start_t,
            end_time=end_t,
            duration_minutes=duration,
            time_slot=time_slot,
            timer_mode=timer_mode.value,
            breaks_taken=int(item.get("breaks_taken", 0)),
            interruptions_count=interruptions,
            energy_level=int(item["energy_level"]),
            post_energy_level=post_energy,
            work_block_type=work_block.value if work_block is not None else None,
            delayed_recall_check=recall.value if recall is not None else None,
            days_since_last_touch=days_since,
            was_in_optimal_window=was_in_optimal,
            activities=[a.value for a in activities],
            medium=medium.value if medium is not None else None,
            ai_delegation_level=ai_level,
            perceived_effort=effort.value,
            daily_sequence_type=daily_seq.value,
            same_topic_daily_block_index=same_topic_index,
            progress_layer=progress_layer.value,
            avatar_xp_earned=xp.avatar_xp_earned,
            mastery_xp_earned=xp.mastery_xp_earned,
            notes=item.get("notes"),
            experimental_modules={},
        )
        db.add(session)
        db.flush()

        for raw_tag in dict.fromkeys(item.get("tags", [])):
            slug = normalize_tag_slug(raw_tag)
            tag_obj = tags_by_slug.get(slug)
            if tag_obj is None:
                tag_obj = Tag(name=slug, slug=slug)
                db.add(tag_obj)
                db.flush()
                tags_by_slug[slug] = tag_obj
            db.add(SessionTag(session_id=session.id, tag_id=tag_obj.id))

        for applied_topic in applied_topics:
            db.add(SessionAppliedTopic(session_id=session.id, topic_id=applied_topic.id))
            if (
                applied_topic.subject is None
                or applied_topic.subject.tracking_mode == TrackingMode.STUDY.value
            ):
                boosted = apply_transfer_boost(
                    stability_days=applied_topic.estimated_stability_days,
                    difficulty=applied_topic.empirical_difficulty,
                )
                applied_topic.estimated_stability_days = boosted.stability_days
                applied_topic.empirical_difficulty = boosted.difficulty
                applied_topic.mastery_xp += TRANSFER_MASTERY_XP_BONUS
                applied_topic.mastery_tier = determine_mastery_tier(
                    stability_days=applied_topic.estimated_stability_days,
                    review_count=applied_topic.review_count,
                    mastery_xp=applied_topic.mastery_xp,
                ).value

        if tracking_mode == TrackingMode.STUDY and topic is not None:
            new_mem = update_topic_memory_state(
                stability_days=topic.estimated_stability_days,
                difficulty=topic.empirical_difficulty,
                review_count=topic.review_count,
                progress_layer=progress_layer,
                delayed_recall_check=recall,
                days_since_last_touch=days_since,
            )
            topic.estimated_stability_days = new_mem.stability_days
            topic.empirical_difficulty = new_mem.difficulty
            topic.review_count += 1
            topic.mastery_xp += xp.mastery_xp_earned
            topic.mastery_tier = determine_mastery_tier(
                stability_days=topic.estimated_stability_days,
                review_count=topic.review_count,
                mastery_xp=topic.mastery_xp,
            ).value
            if topic.last_reviewed_at is None or session_dt > topic.last_reviewed_at:
                topic.last_reviewed_at = session_dt

        day_history[session_date].append((subject.id, topic_id, duration, daily_seq.value))

    db.commit()
    return True


def seed_initial_data() -> bool:
    """Punto de entrada seguro para el lifespan de FastAPI (respeta AUTO_SEED)."""
    settings = get_settings()
    if not settings.auto_seed:
        return False

    db = SessionLocal()
    try:
        return seed_database(db)
    finally:
        db.close()
