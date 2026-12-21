/**
 * Modales interactivos de Heurix:
 * - Pre-sesión (con micro-chequeo condicional de 30 s)
 * - Post-sesión (< 15 s) con preview en vivo protegido contra carreras (AbortController)
 * - Materia/Proyecto, Tema/Hito y Fusión de Temas
 */

import { api } from "./api.js";
import { renderCatalog } from "./catalog-view.js";
import {
    AI_LEVEL_CONFIG,
    BASE_TAG_SUGGESTIONS,
    LAYER_LABELS,
    SEQUENCE_LABELS,
    STUDY_ACTIVITY_CATALOG,
    WORK_ACTIVITY_CATALOG,
    closeModal,
    escapeHtml,
    formatRelativeDateLabel,
    getSubjectById,
    getSubjectTrackingMode,
    getTopicsForSubject,
    normalizeTagInputPreview,
    openModal,
    showToast,
    state,
    subjectRequiresTopic,
    timeNowMinus,
    todayLocalISO,
} from "./state.js";

let previewDebounceId = null;
let previewAbortController = null;
let previewRequestSeq = 0;
let preNoteAbortController = null;
let preNoteRequestSeq = 0;

// ---------------------------------------------------------------------------
// Modal Pre-sesión (con micro-chequeo condicional de 30 s)
// ---------------------------------------------------------------------------

function syncPreEnergyChips() {
    document.querySelectorAll("#pre-energy-group [data-energy]").forEach((btn) => {
        btn.classList.toggle("is-selected", Number(btn.dataset.energy) === state.preSession.energy);
    });
}

function syncPreRecallChips() {
    document.querySelectorAll("#pre-recall-group [data-recall]").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.dataset.recall === state.preSession.recall);
    });
}

async function checkPreRecallStatus() {
    const box = document.getElementById("pre-recall-box");
    const meta = document.getElementById("pre-recall-meta");
    const topicId = Number(document.getElementById("pre-topic").value);
    state.preSession.recall = null;
    syncPreRecallChips();

    if (!topicId) {
        box?.classList.add("hidden");
        return;
    }

    try {
        const status = await api.getTopicRecallStatus(topicId);
        if (status.show_recall_check) {
            box?.classList.remove("hidden");
            meta.textContent = `Δt ${status.days_since_last_touch}d · R ${status.retrievability_pct ?? "—"}%${status.in_optimal_window ? " · Ventana Óptima" : ""}`;
        } else {
            box?.classList.add("hidden");
        }
    } catch {
        box?.classList.add("hidden");
    }
}

async function loadPreResumeNote() {
    const box = document.getElementById("pre-resume-note-box");
    const metaEl = document.getElementById("pre-resume-note-meta");
    const textEl = document.getElementById("pre-resume-note-text");
    if (!box) return;

    const subjectId = Number(document.getElementById("pre-subject")?.value);
    const topicId = Number(document.getElementById("pre-topic")?.value) || null;
    if (!subjectId) {
        box.classList.add("hidden");
        return;
    }

    if (preNoteAbortController) {
        preNoteAbortController.abort();
    }
    preNoteAbortController = new AbortController();
    const requestSeq = ++preNoteRequestSeq;

    try {
        const res = await api.getLatestSessionNote(subjectId, topicId, {
            signal: preNoteAbortController.signal,
        });
        if (requestSeq !== preNoteRequestSeq) return;

        if (res?.has_note && res.notes) {
            const relDate = formatRelativeDateLabel(res.session_date);
            const metaParts = [relDate];
            if (!topicId && res.topic_name) {
                metaParts.push(res.topic_name);
            }
            if (metaEl) metaEl.textContent = metaParts.filter(Boolean).join(" · ");
            if (textEl) textEl.textContent = res.notes;
            box.classList.remove("hidden");
        } else {
            box.classList.add("hidden");
        }
    } catch (err) {
        if (err?.name === "AbortError" || requestSeq !== preNoteRequestSeq) return;
        box.classList.add("hidden");
    }
}

async function updatePreTopicOptions(preferredTopicId = null) {
    const subjId = Number(document.getElementById("pre-subject").value);
    const subj = getSubjectById(subjId);
    const isWork = getSubjectTrackingMode(subj) === "work";
    const requiresTopic = subjectRequiresTopic(subj);

    document.getElementById("presession-title").textContent = isWork
        ? "Preparar Sesión de Trabajo"
        : "Preparar Sesión de Estudio";
    document.getElementById("pre-subject-label").textContent = isWork ? "Proyecto" : "Materia";
    document.getElementById("pre-topic-label-text").textContent = isWork ? "Tarea / Hito" : "Tema";
    const quickInput = document.getElementById("pre-quick-topic-input");
    if (quickInput) {
        quickInput.placeholder = isWork ? "Nombre de la tarea / hito..." : "Nombre del tema nuevo...";
    }
    document.getElementById("pre-topic-req")?.classList.toggle("hidden", !requiresTopic);

    const topics = getTopicsForSubject(subjId);
    const topicSelect = document.getElementById("pre-topic");
    const placeholder = requiresTopic
        ? "Selecciona un tema..."
        : isWork
            ? "Sin tarea específica (opcional)"
            : "Sin tema específico (opcional)";
    topicSelect.innerHTML = [`<option value="">${placeholder}</option>`]
        .concat(topics.map((t) => `<option value="${t.id}">${escapeHtml(t.name)}</option>`))
        .join("");

    if (preferredTopicId && topics.some((t) => t.id === Number(preferredTopicId))) {
        topicSelect.value = String(preferredTopicId);
    } else if (requiresTopic && topics.length > 0) {
        topicSelect.value = String(topics[0].id);
    }

    if (isWork) {
        state.preSession.recall = null;
        syncPreRecallChips();
        document.getElementById("pre-recall-box")?.classList.add("hidden");
        await loadPreResumeNote();
        return;
    }

    await Promise.all([checkPreRecallStatus(), loadPreResumeNote()]);
}

export async function openPreSessionModal(prefill = {}) {
    if (state.subjects.length === 0) {
        showToast("Primero crea al menos una materia o proyecto.", "info");
        openSubjectModal();
        return;
    }

    const subjSelect = document.getElementById("pre-subject");
    subjSelect.innerHTML = state.subjects
        .map((s) => {
            const modeTag = getSubjectTrackingMode(s) === "work" ? "Trabajo" : s.context;
            return `<option value="${s.id}">${escapeHtml(s.name)} (${escapeHtml(modeTag)})</option>`;
        })
        .join("");

    if (prefill.subjectId) {
        subjSelect.value = String(prefill.subjectId);
    }

    state.preSession = { energy: 4, recall: null };
    document.getElementById("pre-quick-topic-row")?.classList.add("hidden");
    syncPreEnergyChips();
    syncPreRecallChips();
    await updatePreTopicOptions(prefill.topicId || null);
    openModal("modal-presession");
}

// ---------------------------------------------------------------------------
// Modal Post-sesión (< 15 s) + Preview en vivo
// ---------------------------------------------------------------------------

function populateSessionSubjectSelect(selectedSubjectId = null) {
    const select = document.getElementById("sess-subject");
    select.innerHTML = state.subjects
        .map((s) => {
            const modeTag = getSubjectTrackingMode(s) === "work" ? "Trabajo" : s.context;
            return `<option value="${s.id}">${escapeHtml(s.name)} (${escapeHtml(modeTag)})</option>`;
        })
        .join("");
    if (selectedSubjectId) {
        select.value = String(selectedSubjectId);
    }
}

function renderActivityChipsForMode(trackingMode) {
    const group = document.getElementById("sess-activities-group");
    if (!group) return;
    const catalog = trackingMode === "work" ? WORK_ACTIVITY_CATALOG : STUDY_ACTIVITY_CATALOG;
    group.innerHTML = catalog
        .map(
            (item) =>
                `<button type="button" class="hx-chip" data-activity="${item.value}" data-hx-tip="${escapeHtml(item.tip || "")}">${escapeHtml(item.label)}</button>`,
        )
        .join("");
}

function renderAiButtonsForMode(trackingMode) {
    const group = document.getElementById("sess-ai-group");
    if (!group) return;
    const items = AI_LEVEL_CONFIG[trackingMode] || AI_LEVEL_CONFIG.study;
    group.innerHTML = items
        .map(
            (item) =>
                `<button type="button" class="hx-chip justify-center" data-ai="${item.level}" data-hx-tip="${escapeHtml(item.title)}">${escapeHtml(item.text)}</button>`,
        )
        .join("");
}

function syncNotesResumeCue() {
    const isWork = state.sessionForm.tracking_mode === "work";
    const isStuck = state.sessionForm.perceived_effort === "me_atore";
    const notesLabel = document.getElementById("sess-notes-label");
    const notesInput = document.getElementById("sess-notes");
    if (notesLabel) {
        notesLabel.textContent = isStuck
            ? "Pista rápida para retomar (reduce residuo de atención)"
            : isWork
                ? "Siguiente paso / dónde te quedaste (opcional)"
                : "Siguiente paso / nota breve (opcional)";
    }
    if (notesInput) {
        notesInput.placeholder = isStuck
            ? "¿Dónde te quedaste y cuál es el primer paso concreto al volver?"
            : "¿Dónde te quedaste o cuál es el primer paso concreto al volver?";
    }
}

function syncOptionalDetailsBadge() {
    const count = state.sessionForm.applied_topic_ids.length;
    const countEl = document.getElementById("sess-applied-count");
    if (countEl) {
        countEl.textContent = `${count} ${count === 1 ? "enlazado" : "enlazados"}`;
    }
    const badgeEl = document.getElementById("sess-optional-badge");
    if (badgeEl) {
        badgeEl.textContent = count > 0 ? `${count} transf.` : "";
    }
}

function renderAppliedTopicChips(excludeTopicId) {
    const container = document.getElementById("sess-applied-chips");
    if (!container) return;

    state.sessionForm.applied_topic_ids = state.sessionForm.applied_topic_ids.filter(
        (id) => id !== excludeTopicId,
    );
    const selectedSet = new Set(state.sessionForm.applied_topic_ids);
    const candidates = state.topics.filter(
        (t) => t.id !== excludeTopicId && t.subject_tracking_mode !== "work",
    );

    if (candidates.length === 0) {
        container.innerHTML =
            '<span class="text-[11px] text-gray-400">Aún no hay otros temas creados para enlazar.</span>';
    } else {
        container.innerHTML = candidates
            .map((t) => {
                const selected = selectedSet.has(t.id);
                const label = `${t.subject_name ? `${t.subject_name} · ` : ""}${t.name}`;
                return `<button type="button" class="hx-chip text-[11px] ${selected ? "is-selected-emerald" : ""}" data-applied-topic="${t.id}">${escapeHtml(label)}</button>`;
            })
            .join("");
    }

    syncOptionalDetailsBadge();
}

function populateSessionTopicSelect(subjectId, selectedTopicId = null) {
    const subj = getSubjectById(subjectId);
    const isWork = getSubjectTrackingMode(subj) === "work";
    const requiresTopic = subjectRequiresTopic(subj);
    document.getElementById("sess-topic-req")?.classList.toggle("hidden", !requiresTopic);

    const topics = getTopicsForSubject(subjectId);
    const select = document.getElementById("sess-topic");
    const placeholder = requiresTopic
        ? "Selecciona un tema (obligatorio)..."
        : isWork
            ? "Sin tarea específica (opcional)"
            : "Sin tema específico";
    select.innerHTML = [`<option value="">${placeholder}</option>`]
        .concat(topics.map((t) => `<option value="${t.id}">${escapeHtml(t.name)}</option>`))
        .join("");

    if (selectedTopicId) {
        select.value = String(selectedTopicId);
    } else if (requiresTopic && topics.length > 0) {
        select.value = String(topics[0].id);
    }

    renderAppliedTopicChips(Number(select.value) || null);
}

function syncSessionChipStyles() {
    const isWork = state.sessionForm.tracking_mode === "work";

    document.querySelectorAll("#sess-activities-group [data-activity]").forEach((btn) => {
        btn.classList.toggle("is-selected", state.sessionForm.activities.includes(btn.dataset.activity));
    });
    const hint = document.getElementById("sess-activities-hint");
    if (hint) hint.textContent = `${state.sessionForm.activities.length} / 2`;

    document.querySelectorAll("#sess-work-block-group [data-work-block]").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.dataset.workBlock === state.sessionForm.work_block_type);
    });
    const blockHint = document.getElementById("sess-work-block-hint");
    if (blockHint) {
        blockHint.textContent = state.sessionForm.workBlockTouched
            ? "Elegido manualmente"
            : "Sugerido según tramo y pausas";
    }

    document.querySelectorAll("#sess-medium-group [data-medium]").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.dataset.medium === state.sessionForm.medium);
    });

    document.querySelectorAll("#sess-ai-group [data-ai]").forEach((btn) => {
        const level = Number(btn.dataset.ai);
        const active = level === state.sessionForm.ai_delegation_level;
        btn.classList.remove("is-selected", "is-selected-emerald", "is-selected-amber", "is-selected-rose");
        if (active) {
            if (isWork) {
                btn.classList.add(level <= 2 ? "is-selected-emerald" : "is-selected-rose");
            } else if (level <= 1) {
                btn.classList.add("is-selected-emerald");
            } else if (level === 2) {
                btn.classList.add("is-selected-amber");
            } else {
                btn.classList.add("is-selected-rose");
            }
        }
    });

    document.querySelectorAll("#sess-processing-group [data-processing]").forEach((btn) => {
        const mod = btn.dataset.processing;
        const active = mod === state.sessionForm.processing_modality;
        btn.classList.remove("is-selected", "is-selected-emerald", "is-selected-amber", "is-selected-rose");
        if (active) {
            if (mod === "extraccion_esforzada") btn.classList.add("is-selected-emerald");
            else if (mod === "reconocimiento_fluido") btn.classList.add("is-selected-amber");
            else btn.classList.add("is-selected-rose");
        }
    });
    const showAiDesign = !isWork && state.sessionForm.ai_delegation_level > 0;
    document.getElementById("sess-ai-design-wrap")?.classList.toggle("hidden", !showAiDesign);
    document.querySelectorAll("#sess-ai-design-group [data-ai-design]").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.dataset.aiDesign === state.sessionForm.ai_design_mode);
    });

    document.querySelectorAll("#sess-effort-group [data-effort]").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.dataset.effort === state.sessionForm.perceived_effort);
    });

    document.querySelectorAll("#sess-post-energy-group [data-post-energy]").forEach((btn) => {
        btn.classList.toggle(
            "is-selected",
            Number(btn.dataset.postEnergy) === state.sessionForm.post_energy_level,
        );
    });
    const deltaEl = document.getElementById("sess-energy-delta-hint");
    if (deltaEl) {
        const preE = Number(document.getElementById("sess-energy")?.value || 4);
        const postE = state.sessionForm.post_energy_level;
        if (postE === null || postE === undefined) {
            deltaEl.textContent = "Sin capturar";
            deltaEl.className = "font-mono-num text-[11px] text-gray-400";
        } else {
            const d = postE - preE;
            const sign = d > 0 ? `+${d}` : String(d);
            const label = d < 0 ? "drenaje" : d > 0 ? "recarga" : "estable";
            const cls = d < 0 ? "text-amber-700" : d > 0 ? "text-emerald-700" : "text-gray-600";
            deltaEl.textContent = `ΔE ${sign} (${label})`;
            deltaEl.className = `font-mono-num text-[11px] font-medium ${cls}`;
        }
    }
}

function applySessionModeUI(subject, { preserveSelection = false } = {}) {
    const mode = getSubjectTrackingMode(subject);
    const isWork = mode === "work";
    const isEdit = Boolean(document.getElementById("sess-id")?.value);
    const prevMode = state.sessionForm.tracking_mode;
    state.sessionForm.tracking_mode = mode;

    document.getElementById("session-modal-title").textContent = isEdit
        ? isWork
            ? "Editar Sesión de Trabajo"
            : "Editar Sesión de Estudio"
        : isWork
            ? "Registrar Sesión de Trabajo"
            : "Registrar Sesión de Estudio";

    document.getElementById("sess-subject-label").textContent = isWork ? "Proyecto" : "Materia";
    document.getElementById("sess-topic-label-text").textContent = isWork ? "Tarea / Hito" : "Tema";
    const quickInput = document.getElementById("sess-quick-topic-input");
    if (quickInput) {
        quickInput.placeholder = isWork ? "Nombre de la tarea / hito..." : "Nombre del tema nuevo...";
    }

    document.getElementById("sess-recall-wrap")?.classList.toggle("hidden", isWork);
    document.getElementById("sess-work-block-wrap")?.classList.toggle("hidden", !isWork);
    document.getElementById("sess-medium-wrap")?.classList.toggle("hidden", isWork);
    document.getElementById("sess-cognitive-wrap")?.classList.toggle("hidden", isWork);
    const aiWrap = document.getElementById("sess-ai-wrap");
    if (aiWrap) aiWrap.className = isWork ? "sm:col-span-12" : "sm:col-span-7";
    document.getElementById("sess-ai-label").textContent = isWork
        ? "Agencia y verificación con IA (0 → 3)"
        : "Uso de IA (Agencia 0 → 3)";

    const effortWrap = document.getElementById("sess-effort-wrap");
    if (effortWrap) effortWrap.className = "sm:col-span-7";
    document.getElementById("sess-post-energy-wrap")?.classList.remove("hidden");
    document.getElementById("prev-mastery-wrap")?.classList.toggle("hidden", isWork);

    const validSet = new Set(
        (isWork ? WORK_ACTIVITY_CATALOG : STUDY_ACTIVITY_CATALOG).map((i) => i.value),
    );
    const currentValid = (state.sessionForm.activities || []).filter((a) => validSet.has(a));
    if (!preserveSelection || currentValid.length === 0 || prevMode !== mode) {
        state.sessionForm.activities =
            currentValid.length === 0
                ? [isWork ? "programacion" : "recuperacion_activa"]
                : currentValid.slice(0, 2);
    }

    if (isWork && !preserveSelection) {
        state.sessionForm.workBlockTouched = false;
        state.sessionForm.work_block_type = null;
    }

    renderActivityChipsForMode(mode);
    renderAiButtonsForMode(mode);
    renderSessionTagsUI();
    syncNotesResumeCue();
    syncSessionChipStyles();
}

function renderSessionTagsUI() {
    const selectedEl = document.getElementById("sess-selected-tags");
    const suggestedEl = document.getElementById("sess-suggested-tags");
    const hintEl = document.getElementById("sess-tags-hint");
    const selected = state.sessionForm.tags || [];

    if (hintEl) hintEl.textContent = `${selected.length} / 5 · sugerido ≤3`;
    if (selectedEl) {
        selectedEl.innerHTML = selected
            .map(
                (slug) =>
                    `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-indigo-50 text-indigo-700 border border-indigo-200 text-[11px] font-mono-num">` +
                        `#${escapeHtml(slug)}` +
                        `<button type="button" class="text-indigo-400 hover:text-rose-600 leading-none" data-remove-tag="${escapeHtml(slug)}" aria-label="Quitar ${escapeHtml(slug)}">&times;</button>` +
                    "</span>",
            )
            .join("");
    }
    if (suggestedEl) {
        const selectedSet = new Set(selected);
        const existingTags = state.tags
            .filter((t) => !selectedSet.has(t.slug))
            .slice(0, 6)
            .map((t) => ({ slug: t.slug, isBase: false }));

        const seen = new Set([...selectedSet, ...existingTags.map((t) => t.slug)]);
        const mode = state.sessionForm.tracking_mode === "work" ? "work" : "study";
        const baseCandidates = BASE_TAG_SUGGESTIONS[mode] || [];
        const combined = [...existingTags];
        for (const slug of baseCandidates) {
            if (combined.length >= 6) break;
            if (!seen.has(slug)) {
                seen.add(slug);
                combined.push({ slug, isBase: true });
            }
        }

        suggestedEl.innerHTML = combined
            .map(
                (t) =>
                    `<button type="button" class="hx-chip text-[10px] font-mono-num py-0.5 px-2" data-quick-tag="${escapeHtml(t.slug)}"${t.isBase ? ' data-hx-tip="Sugerencia base de la Guía de Taxonomía"' : ""}>+ #${escapeHtml(t.slug)}</button>`,
            )
            .join("");
    }
}

function addSessionTagFromRaw(rawValue) {
    const slug = normalizeTagInputPreview(rawValue);
    if (!slug || state.sessionForm.tags.includes(slug)) return;
    if (state.sessionForm.tags.length >= 5) {
        showToast("Máximo 5 etiquetas por sesión.", "info");
        return;
    }
    state.sessionForm.tags.push(slug);
    renderSessionTagsUI();
}

function parseOptionalNonNegInt(elementId) {
    const raw = document.getElementById(elementId)?.value?.trim() ?? "";
    if (raw === "") return null;
    const parsed = Number(raw);
    return Number.isFinite(parsed) ? Math.max(0, Math.round(parsed)) : null;
}

function collectSessionFormPayload() {
    const subjectId = Number(document.getElementById("sess-subject").value);
    const subj = getSubjectById(subjectId);
    const isWork = getSubjectTrackingMode(subj) === "work";
    const rawTopic = document.getElementById("sess-topic").value;
    const topicId = rawTopic ? Number(rawTopic) : null;
    const rawRecall = document.getElementById("sess-recall").value;
    const isEdit = Boolean(document.getElementById("sess-id")?.value);
    const startTime = document.getElementById("sess-start").value;
    const endTime = document.getElementById("sess-end").value;
    const breakMinutes = parseOptionalNonNegInt("sess-break-minutes");
    const pausedMinutes = parseOptionalNonNegInt("sess-paused-minutes");

    const init = state.sessionForm.initialTiming;
    const timingChangedOnEdit =
        isEdit &&
        init &&
        (init.start_time !== startTime ||
            init.end_time !== endTime ||
            init.break_minutes !== breakMinutes ||
            init.paused_minutes !== pausedMinutes);

    const payload = {
        subject_id: subjectId,
        topic_id: topicId,
        session_date: document.getElementById("sess-date").value,
        start_time: startTime,
        end_time: endTime,
        timer_mode: document.getElementById("sess-timer-mode").value,
        breaks_taken: Math.max(0, Number(document.getElementById("sess-breaks").value || 0)),
        break_minutes: breakMinutes,
        paused_minutes: pausedMinutes,
        interruptions_count: Math.max(
            0,
            Number(document.getElementById("sess-interruptions").value || 0),
        ),
        energy_level: Number(document.getElementById("sess-energy").value),
        post_energy_level: state.sessionForm.post_energy_level,
        work_block_type:
            isWork && state.sessionForm.workBlockTouched
                ? state.sessionForm.work_block_type
                : null,
        delayed_recall_check: isWork ? null : rawRecall || null,
        activities: [...state.sessionForm.activities],
        medium: isWork ? null : state.sessionForm.medium,
        ai_delegation_level: state.sessionForm.ai_delegation_level,
        ai_design_mode:
            isWork || state.sessionForm.ai_delegation_level === 0
                ? null
                : state.sessionForm.ai_design_mode,
        processing_modality: isWork ? null : state.sessionForm.processing_modality,
        perceived_effort: state.sessionForm.perceived_effort,
        applied_topic_ids: [...state.sessionForm.applied_topic_ids],
        tags: [...(state.sessionForm.tags || [])],
        notes: document.getElementById("sess-notes").value.trim() || null,
    };

    if (!timingChangedOnEdit && state.sessionForm.actual_end_time) {
        payload.actual_end_time = state.sessionForm.actual_end_time;
    }
    if (!isEdit && Array.isArray(state.sessionForm.pause_events)) {
        payload.pause_events = state.sessionForm.pause_events;
    }

    return payload;
}

function scheduleSessionPreview() {
    window.clearTimeout(previewDebounceId);
    previewDebounceId = window.setTimeout(runSessionPreview, 220);
}

async function runSessionPreview() {
    const payload = collectSessionFormPayload();
    if (!payload.subject_id || !payload.session_date || !payload.start_time || !payload.end_time) {
        return;
    }
    if (payload.start_time === payload.end_time || payload.activities.length === 0) {
        document.getElementById("prev-duration").textContent = "—";
        return;
    }

    if (previewAbortController) {
        previewAbortController.abort();
    }
    previewAbortController = new AbortController();
    const requestSeq = ++previewRequestSeq;

    try {
        const res = await api.previewSession(
            {
                subject_id: payload.subject_id,
                topic_id: payload.topic_id,
                session_date: payload.session_date,
                start_time: payload.start_time,
                end_time: payload.end_time,
                actual_end_time: payload.actual_end_time || null,
                timer_mode: payload.timer_mode,
                break_minutes: payload.break_minutes,
                paused_minutes: payload.paused_minutes,
                pause_events: Array.isArray(state.sessionForm.pause_events)
                    ? state.sessionForm.pause_events
                    : null,
                interruptions_count: payload.interruptions_count,
                work_block_type:
                    state.sessionForm.tracking_mode === "work" && !state.sessionForm.workBlockTouched
                        ? null
                        : payload.work_block_type,
                delayed_recall_check: payload.delayed_recall_check,
                activities: payload.activities,
                medium: payload.medium,
                ai_delegation_level: payload.ai_delegation_level,
                perceived_effort: payload.perceived_effort,
                applied_topic_ids: payload.applied_topic_ids,
            },
            { signal: previewAbortController.signal },
        );

        if (requestSeq !== previewRequestSeq) return;

        // Sincronizar el tipo de bloque sugerido directamente desde el dominio backend
        if (
            res.tracking_mode === "work" &&
            !state.sessionForm.workBlockTouched &&
            res.work_block_type
        ) {
            state.sessionForm.work_block_type = res.work_block_type;
            syncSessionChipStyles();
        }

        const layerInfo = LAYER_LABELS[res.progress_layer] || {
            text: res.progress_layer,
            cls: "bg-gray-200 text-gray-700",
        };
        document.getElementById("prev-duration").textContent = `${res.duration_minutes}m (${res.time_slot})`;
        const layerEl = document.getElementById("prev-layer");
        layerEl.textContent = layerInfo.text;
        layerEl.className = `px-2 py-0.5 rounded-full text-[11px] font-medium border ${layerInfo.cls}`;
        document.getElementById("prev-sequence").textContent =
            SEQUENCE_LABELS[res.daily_sequence_type] || res.daily_sequence_type;
        const contEl = document.getElementById("prev-continuity");
        if (contEl) {
            const contParts = [];
            if (res.sustained_cycles_count > 0) {
                contParts.push(
                    `↻ ${res.sustained_cycles_count} ${res.sustained_cycles_count === 1 ? "bloque encadenado" : "bloques encadenados"}`,
                );
                contEl.setAttribute(
                    "data-hx-tip",
                    "Bloques de foco ≥20 min enlazados con el botón Descanso dentro de esta sesión (regla 3:1).",
                );
            } else if (res.has_flow_immersion) {
                contParts.push("Flow ≥40m");
                contEl.setAttribute(
                    "data-hx-tip",
                    "Inmersión continua (Flow): +15 Avatar XP por sostener ≥40 min de foco continuo.",
                );
            } else {
                contEl.removeAttribute("data-hx-tip");
            }
            if (
                res.longest_focus_streak_minutes !== null &&
                res.longest_focus_streak_minutes !== undefined &&
                res.longest_focus_streak_minutes < res.duration_minutes
            ) {
                contParts.push(`tramo máx. ${res.longest_focus_streak_minutes}m`);
            }
            if (contParts.length > 0) {
                contEl.textContent = contParts.join(" · ");
                contEl.classList.remove("hidden");
            } else {
                contEl.classList.add("hidden");
            }
        }
        document.getElementById("prev-avatar-xp").textContent = `+${res.avatar_xp_earned}`;
        document.getElementById("prev-mastery-xp").textContent = `+${res.mastery_xp_earned}`;
    } catch (err) {
        if (err?.name === "AbortError" || requestSeq !== previewRequestSeq) return;
        document.getElementById("prev-duration").textContent = "—";
    }
}

export function openSessionModal(prefill = {}) {
    if (state.subjects.length === 0) {
        showToast("Primero crea una materia o proyecto.", "info");
        openSubjectModal();
        return;
    }

    const isEdit = Boolean(prefill.id);
    document.getElementById("btn-save-session").textContent = isEdit
        ? "Guardar Cambios"
        : "Guardar Sesión";
    document.getElementById("sess-id").value = prefill.id || "";

    const subjectId = prefill.subject_id || state.subjects[0].id;
    const subj = getSubjectById(subjectId);
    const mode = getSubjectTrackingMode(subj);
    populateSessionSubjectSelect(subjectId);
    populateSessionTopicSelect(subjectId, prefill.topic_id || null);

    const startVal = prefill.start_time || timeNowMinus(30);
    const endVal = prefill.end_time || timeNowMinus(0);
    const intsVal = prefill.interruptions_count ?? 0;
    const breakMinVal =
        prefill.break_minutes !== null && prefill.break_minutes !== undefined
            ? Number(prefill.break_minutes)
            : null;
    const pausedMinVal =
        prefill.paused_minutes !== null && prefill.paused_minutes !== undefined
            ? Number(prefill.paused_minutes)
            : null;

    document.getElementById("sess-date").value = prefill.session_date || todayLocalISO();
    document.getElementById("sess-start").value = startVal;
    document.getElementById("sess-end").value = endVal;
    document.getElementById("sess-energy").value = String(prefill.energy_level || 4);
    document.getElementById("sess-timer-mode").value = prefill.timer_mode || "pomodoro";
    document.getElementById("sess-breaks").value = String(prefill.breaks_taken ?? 0);
    document.getElementById("sess-break-minutes").value =
        breakMinVal !== null ? String(breakMinVal) : "";
    document.getElementById("sess-paused-minutes").value =
        pausedMinVal !== null ? String(pausedMinVal) : "";
    document.getElementById("sess-interruptions").value = String(intsVal);
    document.getElementById("sess-recall").value = prefill.delayed_recall_check || "";
    document.getElementById("sess-notes").value = prefill.notes || "";

    const hasExplicitBlock = Boolean(prefill.work_block_type);
    state.sessionForm = {
        tracking_mode: mode,
        work_block_type: prefill.work_block_type || null,
        workBlockTouched: hasExplicitBlock,
        post_energy_level:
            prefill.post_energy_level !== undefined ? prefill.post_energy_level : null,
        actual_end_time: prefill.actual_end_time || null,
        pause_events: Array.isArray(prefill.pause_events)
            ? prefill.pause_events.map((ev) => ({ ...ev }))
            : null,
        initialTiming: {
            start_time: startVal,
            end_time: endVal,
            break_minutes: breakMinVal,
            paused_minutes: pausedMinVal,
        },
        activities:
            Array.isArray(prefill.activities) && prefill.activities.length > 0
                ? [...prefill.activities]
                : [mode === "work" ? "programacion" : "recuperacion_activa"],
        medium: prefill.medium || "paper_and_screen",
        ai_delegation_level: prefill.ai_delegation_level ?? 0,
        ai_design_mode: prefill.ai_design_mode || null,
        processing_modality: prefill.processing_modality || null,
        perceived_effort: prefill.perceived_effort || "retadora",
        applied_topic_ids: Array.isArray(prefill.applied_topic_ids)
            ? prefill.applied_topic_ids.map(Number)
            : [],
        tags: Array.isArray(prefill.tags)
            ? prefill.tags
                  .map((t) => normalizeTagInputPreview(typeof t === "string" ? t : t?.slug || t?.name))
                  .filter(Boolean)
            : [],
    };

    const tagInput = document.getElementById("sess-tag-input");
    if (tagInput) tagInput.value = "";
    renderSessionTagsUI();
    renderAppliedTopicChips(Number(document.getElementById("sess-topic").value) || null);
    applySessionModeUI(subj, { preserveSelection: true });

    const fromTimer = Boolean(prefill.fromTimer);
    const summaryBar = document.getElementById("sess-timer-summary");
    const detailsBlock = document.getElementById("sess-details-block");
    const toggleBtn = document.getElementById("btn-toggle-sess-details");

    if (fromTimer) {
        const topicId = Number(document.getElementById("sess-topic").value) || null;
        const topic = state.topics.find((t) => t.id === topicId);
        const modeLabel =
            prefill.timer_mode === "pomodoro_to_flow"
                ? "Pomodoro → Flow"
                : prefill.timer_mode === "free_stopwatch"
                    ? "Libre"
                    : "Pomodoro";
        const parts = [
            subj ? subj.name : "",
            topic ? topic.name : "",
            `${prefill.start_time}–${prefill.end_time}`,
            prefill.actual_end_time && prefill.actual_end_time !== prefill.end_time
                ? `cierre ${prefill.actual_end_time}`
                : "",
            modeLabel,
            `E${prefill.energy_level || 4}`,
            breakMinVal && breakMinVal > 0 ? `${breakMinVal}m desc` : "",
            pausedMinVal && pausedMinVal > 0 ? `${pausedMinVal}m pausa` : "",
            `${prefill.interruptions_count ?? 0} int`,
        ].filter(Boolean);
        document.getElementById("sess-timer-summary-text").textContent = parts.join(" · ");
        summaryBar?.classList.remove("hidden");
        detailsBlock?.classList.add("hidden");
        if (toggleBtn) toggleBtn.textContent = "Editar horario y datos";
    } else {
        summaryBar?.classList.add("hidden");
        detailsBlock?.classList.remove("hidden");
    }

    const optDetails = document.getElementById("sess-optional-details");
    if (optDetails) {
        optDetails.open = state.sessionForm.applied_topic_ids.length > 0;
    }
    document.getElementById("sess-quick-topic-row")?.classList.add("hidden");

    openModal("modal-session");
    scheduleSessionPreview();
}

async function createQuickTopicInline(prefix) {
    const subjectId = Number(document.getElementById(`${prefix}-subject`)?.value);
    const input = document.getElementById(`${prefix}-quick-topic-input`);
    const name = input?.value.trim() || "";
    if (!subjectId) {
        showToast("Selecciona una materia primero.", "error");
        return;
    }
    if (!name) {
        showToast("Escribe el nombre del nuevo tema.", "error");
        input?.focus();
        return;
    }

    try {
        const created = await api.createTopic({ subject_id: subjectId, name });
        state.topics.push(created);
        state.topics.sort((a, b) => a.name.localeCompare(b.name));
        input.value = "";
        document.getElementById(`${prefix}-quick-topic-row`)?.classList.add("hidden");

        if (prefix === "pre") {
            await updatePreTopicOptions(created.id);
        } else {
            populateSessionTopicSelect(subjectId, created.id);
            scheduleSessionPreview();
        }

        renderCatalog();
        showToast(`Tema '${created.name}' creado y seleccionado.`, "success");
    } catch (err) {
        showToast(err.message || "No se pudo crear el tema.", "error");
    }
}

// ---------------------------------------------------------------------------
// Modales de Materia, Tema y Fusión
// ---------------------------------------------------------------------------

function syncSubjectTrackingModeChips() {
    const isWork = state.subjectForm.tracking_mode === "work";
    document
        .querySelectorAll("#subj-tracking-mode-group [data-tracking-mode]")
        .forEach((btn) => {
            btn.classList.toggle("is-selected", btn.dataset.trackingMode === state.subjectForm.tracking_mode);
        });
    const nameInput = document.getElementById("subj-name");
    if (nameInput) {
        nameInput.placeholder = isWork ? "Ej. Heurix v1.2" : "Ej. Cálculo Integral";
    }
}

export function openSubjectModal(subject = null) {
    document.getElementById("subject-modal-title").textContent = subject
        ? "Editar Materia / Proyecto"
        : "Nueva Materia / Proyecto";
    document.getElementById("subj-id").value = subject ? subject.id : "";
    document.getElementById("subj-name").value = subject ? subject.name : "";
    state.subjectForm.tracking_mode = subject ? getSubjectTrackingMode(subject) : "study";
    document.getElementById("subj-context").value = subject ? subject.context : "Escuela";
    document.getElementById("subj-goal").value = subject ? subject.weekly_goal_hours : 4;
    const color = subject ? subject.color : "#4f46e5";
    document.getElementById("subj-color").value = color;
    document.getElementById("subj-color-picker").value = color;
    syncSubjectTrackingModeChips();
    openModal("modal-subject");
}

function syncTopicModalModeUI(subjectId) {
    const subj = getSubjectById(subjectId);
    const isWork = getSubjectTrackingMode(subj) === "work";
    const isEdit = Boolean(document.getElementById("topic-id")?.value);

    document.getElementById("topic-modal-title").textContent = isEdit
        ? isWork
            ? "Editar Tarea / Hito"
            : "Editar Tema"
        : isWork
            ? "Nueva Tarea / Hito"
            : "Nuevo Tema";
    document.getElementById("topic-subject-label").textContent = isWork ? "Proyecto" : "Materia";
    document.getElementById("topic-name-label").textContent = isWork
        ? "Nombre de la tarea / hito"
        : "Nombre del tema";
    document.getElementById("topic-name").placeholder = isWork
        ? "Ej. Implementar migración Alembic"
        : "Ej. Sumas de Riemann";
    document.getElementById("topic-parent-label").textContent = isWork
        ? "Viene de... (hito padre opcional)"
        : "Viene de... (tema padre opcional)";
    document.getElementById("topic-exam-date-wrap")?.classList.toggle("hidden", isWork);
}

function populateTopicParentOptions(subjectId, excludeTopicId = null, selectedParentId = null) {
    const topics = getTopicsForSubject(subjectId).filter((t) => t.id !== excludeTopicId);
    const select = document.getElementById("topic-parent");
    select.innerHTML = ['<option value="">Ninguno (raíz)</option>']
        .concat(topics.map((t) => `<option value="${t.id}">${escapeHtml(t.name)}</option>`))
        .join("");
    select.value = selectedParentId ? String(selectedParentId) : "";
}

export function openTopicModal({ topic = null, defaultSubjectId = null } = {}) {
    if (state.subjects.length === 0) {
        showToast("Primero crea una materia o proyecto.", "info");
        openSubjectModal();
        return;
    }

    document.getElementById("topic-id").value = topic ? topic.id : "";

    const subjSelect = document.getElementById("topic-subject");
    subjSelect.innerHTML = state.subjects
        .map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`)
        .join("");
    const subjId = topic ? topic.subject_id : defaultSubjectId || state.subjects[0].id;
    subjSelect.value = String(subjId);
    subjSelect.disabled = Boolean(topic);

    document.getElementById("topic-name").value = topic ? topic.name : "";
    document.getElementById("topic-exam-date").value = topic?.target_exam_date || "";
    populateTopicParentOptions(subjId, topic ? topic.id : null, topic?.parent_topic_id || null);
    syncTopicModalModeUI(subjId);

    openModal("modal-topic");
}

export function openMergeModal(targetTopicId) {
    const target = state.topics.find((t) => t.id === targetTopicId);
    if (!target) return;
    const siblings = getTopicsForSubject(target.subject_id).filter((t) => t.id !== target.id);
    if (siblings.length === 0) {
        showToast("Se necesitan al menos 2 temas en la misma materia para fusionar.", "info");
        return;
    }

    document.getElementById("merge-target-id").value = String(target.id);
    document.getElementById("merge-target-name").textContent = target.name;
    document.getElementById("merge-source-id").innerHTML = siblings
        .map((t) => `<option value="${t.id}">${escapeHtml(t.name)} (${t.review_count} ses.)</option>`)
        .join("");
    openModal("modal-merge");
}

function syncTagMergeWarning() {
    const tagId = Number(document.getElementById("tag-edit-id")?.value);
    const rawName = document.getElementById("tag-edit-name")?.value || "";
    const slug = normalizeTagInputPreview(rawName);
    const box = document.getElementById("tag-merge-confirm-box");
    const textEl = document.getElementById("tag-merge-confirm-text");
    const checkbox = document.getElementById("tag-edit-merge");
    const saveBtn = document.getElementById("btn-save-tag");

    const collision = slug
        ? state.tags.find((t) => t.slug === slug && t.id !== tagId) || null
        : null;

    if (collision && box && textEl) {
        textEl.textContent = `Ya existe #${collision.slug} (${collision.session_count} ses.). Si confirmas la fusión, las sesiones de esta etiqueta pasarán a #${collision.slug}.`;
        box.classList.remove("hidden");
        if (saveBtn) saveBtn.textContent = "Fusionar etiquetas";
    } else {
        box?.classList.add("hidden");
        if (checkbox) checkbox.checked = false;
        if (saveBtn) saveBtn.textContent = "Guardar";
    }
}

export function openTagModal(tag) {
    if (!tag) return;
    document.getElementById("tag-edit-id").value = String(tag.id);
    document.getElementById("tag-edit-name").value = tag.slug;
    const color = tag.color || "#7aa2f7";
    document.getElementById("tag-edit-color").value = color;
    document.getElementById("tag-edit-color-picker").value = color;
    const mergeCheck = document.getElementById("tag-edit-merge");
    if (mergeCheck) mergeCheck.checked = false;
    syncTagMergeWarning();
    openModal("modal-tag");
}

// ---------------------------------------------------------------------------
// Registro de eventos de todos los modales
// ---------------------------------------------------------------------------

export function bindModalEvents({ getTimer, onDataMutated }) {
    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
        btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
    });
    document.querySelectorAll(".hx-modal-backdrop").forEach((backdrop) => {
        backdrop.addEventListener("click", (e) => {
            if (e.target === backdrop) closeModal(backdrop.id);
        });
    });
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            document.querySelectorAll(".hx-modal-backdrop:not(.hidden)").forEach((m) => closeModal(m.id));
        }
    });

    ["pre", "sess"].forEach((prefix) => {
        document.getElementById(`btn-${prefix}-quick-topic`)?.addEventListener("click", () => {
            const row = document.getElementById(`${prefix}-quick-topic-row`);
            row?.classList.toggle("hidden");
            if (!row?.classList.contains("hidden")) {
                document.getElementById(`${prefix}-quick-topic-input`)?.focus();
            }
        });
        document.getElementById(`btn-${prefix}-quick-topic-cancel`)?.addEventListener("click", () => {
            document.getElementById(`${prefix}-quick-topic-row`)?.classList.add("hidden");
        });
        document.getElementById(`btn-${prefix}-quick-topic-save`)?.addEventListener("click", () => {
            createQuickTopicInline(prefix);
        });
        document.getElementById(`${prefix}-quick-topic-input`)?.addEventListener("keydown", (e) => {
            if (e.key === "Enter") {
                e.preventDefault();
                createQuickTopicInline(prefix);
            }
        });
    });

    document.getElementById("btn-toggle-sess-details")?.addEventListener("click", () => {
        const block = document.getElementById("sess-details-block");
        const btn = document.getElementById("btn-toggle-sess-details");
        const isHidden = block?.classList.toggle("hidden");
        if (btn) btn.textContent = isHidden ? "Editar horario y datos" : "Ocultar detalles";
    });

    // Pre-sesión
    document.getElementById("pre-subject")?.addEventListener("change", () => updatePreTopicOptions());
    document.getElementById("pre-topic")?.addEventListener("change", () => {
        const subj = getSubjectById(Number(document.getElementById("pre-subject")?.value));
        if (getSubjectTrackingMode(subj) !== "work") {
            checkPreRecallStatus();
        }
        loadPreResumeNote();
    });
    document.getElementById("pre-energy-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-energy]");
        if (!btn) return;
        state.preSession.energy = Number(btn.dataset.energy);
        syncPreEnergyChips();
    });
    document.getElementById("pre-recall-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-recall]");
        if (!btn) return;
        state.preSession.recall =
            state.preSession.recall === btn.dataset.recall ? null : btn.dataset.recall;
        syncPreRecallChips();
    });
    document.getElementById("btn-pre-to-manual")?.addEventListener("click", () => {
        const prefill = {
            subject_id: Number(document.getElementById("pre-subject").value),
            topic_id: Number(document.getElementById("pre-topic").value) || null,
            energy_level: state.preSession.energy,
            delayed_recall_check: state.preSession.recall,
        };
        closeModal("modal-presession");
        openSessionModal(prefill);
    });
    document.getElementById("form-presession")?.addEventListener("submit", (e) => {
        e.preventDefault();
        const subjectId = Number(document.getElementById("pre-subject").value);
        const topicId = Number(document.getElementById("pre-topic").value) || null;
        const subj = getSubjectById(subjectId);
        if (subj && subjectRequiresTopic(subj) && !topicId) {
            showToast(`Selecciona un tema para la materia de ${subj.context}.`, "error");
            return;
        }
        const topic = state.topics.find((t) => t.id === topicId);
        const focusLabel = topic ? `${subj.name} · ${topic.name}` : subj.name;
        const isWork = getSubjectTrackingMode(subj) === "work";
        getTimer()?.startWithContext({
            subject_id: subjectId,
            topic_id: topicId,
            focusLabel,
            energy_level: state.preSession.energy,
            delayed_recall_check: isWork ? null : state.preSession.recall,
        });
        closeModal("modal-presession");
        showToast(
            isWork
                ? "Temporizador iniciado. ¡Buen bloque de foco!"
                : "Temporizador iniciado. ¡Buen estudio!",
            "success",
        );
    });

    // Post-sesión
    document.getElementById("sess-subject")?.addEventListener("change", (e) => {
        const subjectId = Number(e.target.value);
        populateSessionTopicSelect(subjectId);
        applySessionModeUI(getSubjectById(subjectId), { preserveSelection: false });
        scheduleSessionPreview();
    });
    document.getElementById("sess-topic")?.addEventListener("change", (e) => {
        renderAppliedTopicChips(Number(e.target.value) || null);
        scheduleSessionPreview();
    });
    [
        "sess-date",
        "sess-start",
        "sess-end",
        "sess-timer-mode",
        "sess-break-minutes",
        "sess-paused-minutes",
        "sess-recall",
        "sess-interruptions",
    ].forEach((id) => {
        document.getElementById(id)?.addEventListener("change", () => {
            scheduleSessionPreview();
        });
    });
    document.getElementById("sess-energy")?.addEventListener("change", () => {
        syncSessionChipStyles();
    });

    document.getElementById("sess-applied-chips")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-applied-topic]");
        if (!btn) return;
        const tid = Number(btn.dataset.appliedTopic);
        const idx = state.sessionForm.applied_topic_ids.indexOf(tid);
        if (idx >= 0) state.sessionForm.applied_topic_ids.splice(idx, 1);
        else state.sessionForm.applied_topic_ids.push(tid);
        renderAppliedTopicChips(Number(document.getElementById("sess-topic").value) || null);
        scheduleSessionPreview();
    });

    document.getElementById("sess-activities-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-activity]");
        if (!btn) return;
        const act = btn.dataset.activity;
        const idx = state.sessionForm.activities.indexOf(act);
        if (idx >= 0) {
            if (state.sessionForm.activities.length === 1) {
                showToast("Debe permanecer al menos 1 actividad seleccionada.", "info");
                return;
            }
            state.sessionForm.activities.splice(idx, 1);
        } else {
            if (state.sessionForm.activities.length >= 2) {
                showToast("Máximo 2 chips de actividad por sesión.", "info");
                return;
            }
            state.sessionForm.activities.push(act);
        }
        syncSessionChipStyles();
        scheduleSessionPreview();
    });

    document.getElementById("sess-medium-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-medium]");
        if (!btn) return;
        state.sessionForm.medium = btn.dataset.medium;
        syncSessionChipStyles();
        scheduleSessionPreview();
    });

    document.getElementById("sess-ai-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-ai]");
        if (!btn) return;
        state.sessionForm.ai_delegation_level = Number(btn.dataset.ai);
        if (state.sessionForm.ai_delegation_level === 0) {
            state.sessionForm.ai_design_mode = null;
        }
        syncSessionChipStyles();
        scheduleSessionPreview();
    });

    document.getElementById("sess-processing-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-processing]");
        if (!btn) return;
        const val = btn.dataset.processing;
        state.sessionForm.processing_modality =
            state.sessionForm.processing_modality === val ? null : val;
        syncSessionChipStyles();
    });

    document.getElementById("sess-ai-design-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-ai-design]");
        if (!btn) return;
        const val = btn.dataset.aiDesign;
        state.sessionForm.ai_design_mode = state.sessionForm.ai_design_mode === val ? null : val;
        syncSessionChipStyles();
    });

    document.getElementById("sess-work-block-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-work-block]");
        if (!btn) return;
        state.sessionForm.work_block_type = btn.dataset.workBlock;
        state.sessionForm.workBlockTouched = true;
        syncSessionChipStyles();
        scheduleSessionPreview();
    });

    document.getElementById("sess-post-energy-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-post-energy]");
        if (!btn) return;
        const val = Number(btn.dataset.postEnergy);
        state.sessionForm.post_energy_level =
            state.sessionForm.post_energy_level === val ? null : val;
        syncSessionChipStyles();
    });

    document.getElementById("sess-effort-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-effort]");
        if (!btn) return;
        state.sessionForm.perceived_effort = btn.dataset.effort;
        syncNotesResumeCue();
        syncSessionChipStyles();
    });

    const commitTagInput = () => {
        const input = document.getElementById("sess-tag-input");
        if (!input || !input.value.trim()) return;
        input.value
            .split(",")
            .map((part) => part.trim())
            .filter(Boolean)
            .forEach(addSessionTagFromRaw);
        input.value = "";
    };
    document.getElementById("btn-add-sess-tag")?.addEventListener("click", commitTagInput);
    document.getElementById("sess-tag-input")?.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === ",") {
            e.preventDefault();
            commitTagInput();
        }
    });
    document.getElementById("sess-selected-tags")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-remove-tag]");
        if (!btn) return;
        const slug = btn.dataset.removeTag;
        state.sessionForm.tags = state.sessionForm.tags.filter((t) => t !== slug);
        renderSessionTagsUI();
    });
    document.getElementById("sess-suggested-tags")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-quick-tag]");
        if (!btn) return;
        addSessionTagFromRaw(btn.dataset.quickTag);
    });

    document.getElementById("form-session")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const sessionId = document.getElementById("sess-id").value;
        const payload = collectSessionFormPayload();

        try {
            if (sessionId) {
                await api.updateSession(Number(sessionId), payload);
                showToast("Sesión actualizada y métricas recalculadas.", "success");
            } else {
                const created = await api.createSession(payload);
                const minimalMode = Boolean(state.profile?.minimal_mode);
                const delta = created.gamification_delta;
                if (minimalMode) {
                    const plainMsg =
                        created.subject_tracking_mode === "work"
                            ? "Sesión de trabajo guardada."
                            : "Sesión guardada.";
                    showToast(plainMsg, "success");
                } else {
                    const rewardParts = [];
                    if (delta) {
                        if (delta.coins_delta > 0) rewardParts.push(`+${delta.coins_delta} 🪙`);
                        if (delta.gems_delta > 0) rewardParts.push(`+${delta.gems_delta} 💎`);
                    }
                    const rewardSuffix = rewardParts.length > 0 ? ` · ${rewardParts.join(" · ")}` : "";
                    const xpMsg =
                        created.subject_tracking_mode === "work"
                            ? `Sesión de trabajo guardada (+${created.avatar_xp_earned} Avatar XP${rewardSuffix}).`
                            : `Sesión guardada (+${created.avatar_xp_earned} Avatar XP · +${created.mastery_xp_earned} Maestría XP${rewardSuffix}).`;
                    showToast(xpMsg, "success");

                    if (delta?.newly_unlocked_achievements?.length > 0) {
                        const names = delta.newly_unlocked_achievements
                            .map((a) => `${a.icon_emoji} ${a.name}`)
                            .join(", ");
                        showToast(`Logro desbloqueado: ${names}`, "success");
                    }
                }
            }
            closeModal("modal-session");
            await onDataMutated();
        } catch (err) {
            showToast(err.message || "No se pudo guardar la sesión.", "error");
        }
    });

    // Formulario Materia / Proyecto
    document.getElementById("subj-tracking-mode-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-tracking-mode]");
        if (!btn) return;
        const nextMode = btn.dataset.trackingMode;
        state.subjectForm.tracking_mode = nextMode;
        const ctxSelect = document.getElementById("subj-context");
        if (ctxSelect && !document.getElementById("subj-id")?.value) {
            if (nextMode === "work" && ["Escuela", "Certificación"].includes(ctxSelect.value)) {
                ctxSelect.value = "Proyecto Personal";
            } else if (nextMode === "study" && ctxSelect.value === "Trabajo") {
                ctxSelect.value = "Escuela";
            }
        }
        syncSubjectTrackingModeChips();
    });

    const colorPicker = document.getElementById("subj-color-picker");
    const colorText = document.getElementById("subj-color");
    colorPicker?.addEventListener("input", () => {
        colorText.value = colorPicker.value;
    });
    colorText?.addEventListener("input", () => {
        if (/^#[0-9A-Fa-f]{6}$/.test(colorText.value)) {
            colorPicker.value = colorText.value;
        }
    });

    document.getElementById("form-subject")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const id = document.getElementById("subj-id").value;
        const payload = {
            name: document.getElementById("subj-name").value.trim(),
            context: document.getElementById("subj-context").value,
            tracking_mode: state.subjectForm.tracking_mode,
            weekly_goal_hours: Number(document.getElementById("subj-goal").value),
            color: document.getElementById("subj-color").value.trim(),
        };
        const kindLabel = payload.tracking_mode === "work" ? "Proyecto" : "Materia";
        try {
            if (id) {
                await api.updateSubject(Number(id), payload);
                showToast(`${kindLabel} actualizado.`, "success");
            } else {
                await api.createSubject(payload);
                showToast(`${kindLabel} creado.`, "success");
            }
            closeModal("modal-subject");
            await onDataMutated();
        } catch (err) {
            showToast(err.message || "Error al guardar espacio.", "error");
        }
    });

    // Formulario Tema / Hito
    document.getElementById("topic-subject")?.addEventListener("change", (e) => {
        const subjId = Number(e.target.value);
        const topicId = Number(document.getElementById("topic-id").value) || null;
        populateTopicParentOptions(subjId, topicId, null);
        syncTopicModalModeUI(subjId);
    });

    document.getElementById("form-topic")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const id = document.getElementById("topic-id").value;
        const subjId = Number(document.getElementById("topic-subject").value);
        const isWork = getSubjectTrackingMode(getSubjectById(subjId)) === "work";
        const rawParent = document.getElementById("topic-parent").value;
        const rawExam = isWork ? "" : document.getElementById("topic-exam-date").value;

        try {
            if (id) {
                await api.updateTopic(Number(id), {
                    name: document.getElementById("topic-name").value.trim(),
                    parent_topic_id: rawParent ? Number(rawParent) : null,
                    target_exam_date: rawExam || null,
                });
                showToast("Tema actualizado.", "success");
            } else {
                await api.createTopic({
                    subject_id: subjId,
                    name: document.getElementById("topic-name").value.trim(),
                    parent_topic_id: rawParent ? Number(rawParent) : null,
                    target_exam_date: rawExam || null,
                });
                showToast("Tema creado.", "success");
            }
            closeModal("modal-topic");
            await onDataMutated();
        } catch (err) {
            showToast(err.message || "Error al guardar tema.", "error");
        }
    });

    // Formulario Fusión de Temas
    document.getElementById("form-merge")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const targetId = Number(document.getElementById("merge-target-id").value);
        const sourceId = Number(document.getElementById("merge-source-id").value);
        try {
            const merged = await api.mergeTopics(targetId, sourceId);
            showToast(`Temas fusionados en '${merged.name}'.`, "success");
            closeModal("modal-merge");
            await onDataMutated();
        } catch (err) {
            showToast(err.message || "No se pudo fusionar los temas.", "error");
        }
    });

    // Formulario Editar / Fusionar #Etiqueta (HU-025)
    const tagColorPicker = document.getElementById("tag-edit-color-picker");
    const tagColorText = document.getElementById("tag-edit-color");
    tagColorPicker?.addEventListener("input", () => {
        if (tagColorText) tagColorText.value = tagColorPicker.value;
    });
    tagColorText?.addEventListener("input", () => {
        if (tagColorPicker && /^#[0-9A-Fa-f]{6}$/.test(tagColorText.value)) {
            tagColorPicker.value = tagColorText.value;
        }
    });
    document.getElementById("tag-edit-name")?.addEventListener("input", syncTagMergeWarning);

    document.getElementById("form-tag")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const tagId = Number(document.getElementById("tag-edit-id").value);
        const rawName = document.getElementById("tag-edit-name").value.trim();
        const color = document.getElementById("tag-edit-color").value.trim();
        const mergeIfExists = Boolean(document.getElementById("tag-edit-merge")?.checked);
        const previousTag = state.tags.find((t) => t.id === tagId);

        try {
            const updated = await api.updateTag(tagId, {
                name: rawName,
                color,
                merge_if_exists: mergeIfExists,
            });
            if (previousTag && state.filters.tag === previousTag.slug) {
                state.filters.tag = updated.slug;
            }
            showToast(
                updated.merged_into_existing
                    ? `Etiqueta fusionada en #${updated.slug}.`
                    : `Etiqueta actualizada a #${updated.slug}.`,
                "success",
            );
            closeModal("modal-tag");
            await onDataMutated();
        } catch (err) {
            showToast(err.message || "No se pudo actualizar la etiqueta.", "error");
        }
    });
}
