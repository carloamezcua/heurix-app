/**
 * Renderizado de la pestaña Sesiones (tabla filtrable de Estudio y Trabajo).
 */

import {
    ACTIVITY_LABELS,
    LAYER_LABELS,
    MEDIUM_LABELS,
    SEQUENCE_LABELS,
    WORK_BLOCK_LABELS,
    escapeHtml,
    formatMinutesCompact,
    state,
} from "./state.js";

export function renderSessionsSummary() {
    const summary = state.sessionsSummary;
    const countEl = document.getElementById("sess-sum-count");
    const hoursEl = document.getElementById("sess-sum-hours");
    const cyclesEl = document.getElementById("sess-sum-cycles");
    const avgDurEl = document.getElementById("sess-sum-avg-dur");
    const avgStreakEl = document.getElementById("sess-sum-avg-streak");
    const streakNEl = document.getElementById("sess-sum-streak-n");
    const avgEffEl = document.getElementById("sess-sum-avg-eff");
    const effNEl = document.getElementById("sess-sum-eff-n");
    if (!countEl) return;

    const totalSessions = summary?.total_sessions ?? 0;
    const totalNetMin = summary?.total_net_minutes ?? 0;
    const cyclesTotal = summary?.sustained_cycles_total ?? 0;
    const avgDur = summary?.avg_duration_minutes ?? null;
    const avgStreak = summary?.avg_longest_focus_streak_minutes ?? null;
    const streakN = summary?.longest_focus_streak_sample_count ?? 0;
    const avgEff = summary?.avg_focus_efficiency_pct ?? null;
    const effN = summary?.focus_efficiency_sample_count ?? 0;

    countEl.textContent = String(totalSessions);
    if (hoursEl) hoursEl.textContent = `${formatMinutesCompact(totalNetMin)} netos`;
    if (cyclesEl) {
        cyclesEl.textContent = String(cyclesTotal);
        cyclesEl.className = `mt-0.5 font-mono-num text-base font-semibold ${
            cyclesTotal > 0 ? "text-emerald-700" : "text-gray-900"
        }`;
    }
    if (avgDurEl) {
        avgDurEl.textContent = avgDur !== null ? `${avgDur.toFixed(1)}m` : "—";
    }
    if (avgStreakEl) {
        avgStreakEl.textContent = avgStreak !== null ? `${avgStreak.toFixed(1)}m` : "—";
    }
    if (streakNEl) {
        streakNEl.textContent = streakN > 0 ? `n=${streakN}` : "sin timeline";
    }
    if (avgEffEl) {
        avgEffEl.textContent = avgEff !== null ? `${avgEff.toFixed(1)}%` : "—";
        avgEffEl.className = `mt-0.5 font-mono-num text-base font-semibold ${
            avgEff !== null && avgEff >= 85 ? "text-emerald-700" : "text-gray-900"
        }`;
    }
    if (effNEl) {
        effNEl.textContent = effN > 0 ? `n=${effN}` : "sin pausas";
    }
}

export function renderSessionsTable() {
    const tbody = document.getElementById("sessions-table-body");
    const countLabel = document.getElementById("sessions-count-label");
    if (!tbody) return;

    if (countLabel) {
        countLabel.textContent = `${state.sessions.length} ${state.sessions.length === 1 ? "sesión" : "sesiones"}`;
    }

    if (state.sessions.length === 0) {
        tbody.innerHTML =
            '<tr><td colspan="8" class="py-10 text-center text-xs text-gray-400">No hay sesiones que coincidan con los filtros activos.</td></tr>';
        return;
    }

    tbody.innerHTML = state.sessions
        .map((s) => {
            const isWork = s.subject_tracking_mode === "work";
            const layer = LAYER_LABELS[s.progress_layer] || {
                text: s.progress_layer,
                cls: "bg-gray-100 text-gray-700",
            };
            const acts = (s.activities || [])
                .map(
                    (a) =>
                        `<span class="px-1.5 py-0.5 rounded bg-gray-100 text-gray-700 text-[10px]">${ACTIVITY_LABELS[a] || a}</span>`,
                )
                .join(" ");
            const tagPills = (s.tags || [])
                .map(
                    (t) =>
                        `<span class="font-mono-num px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200 text-[9px]">#${escapeHtml(t.slug)}</span>`,
                )
                .join(" ");
            const aiCls = isWork
                ? s.ai_delegation_level <= 2
                    ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                    : "bg-rose-50 text-rose-700 border-rose-200"
                : s.ai_delegation_level <= 1
                    ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                    : s.ai_delegation_level === 2
                        ? "bg-amber-50 text-amber-800 border-amber-200"
                        : "bg-rose-50 text-rose-700 border-rose-200";

            const modeBadge =
                s.timer_mode === "pomodoro_to_flow" || s.has_flow_immersion
                    ? '<span class="ml-1 px-1 py-0.5 rounded bg-emerald-100 text-emerald-800 text-[10px] font-medium cursor-help" data-hx-tip="Inmersión continua (Flow): tramo ≥40 min de foco sostenido.">Flow</span>'
                    : "";
            const cycleBadge =
                s.sustained_cycles_count > 0
                    ? `<span class="ml-1 px-1 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200 text-[10px] font-mono-num font-medium cursor-help" data-hx-tip="${s.sustained_cycles_count} bloques encadenados con botón Descanso (regla 3:1).">↻ ${s.sustained_cycles_count}</span>`
                    : "";

            const energyText =
                s.post_energy_level !== null && s.post_energy_level !== undefined
                    ? `E${s.energy_level}→E${s.post_energy_level} (${s.energy_delta >= 0 ? `+${s.energy_delta}` : s.energy_delta})`
                    : `E${s.energy_level}`;

            const supportOrBlock = isWork
                ? WORK_BLOCK_LABELS[s.work_block_type] || "Modo Trabajo"
                : MEDIUM_LABELS[s.medium] || s.medium || "—";

            const emptyTopicLabel = isWork ? "Sin tarea específica" : "Sin tema específico";
            const masteryCell = isWork
                ? '<span class="text-gray-400" title="Maestría XP solo aplica en modo Estudio">—</span>'
                : `<span class="text-emerald-700 font-semibold">+${s.mastery_xp_earned}</span>`;

            const debtBadge =
                !isWork && s.cognitive_debt_score !== null && s.cognitive_debt_score !== undefined
                    ? (() => {
                          const dCls =
                              s.cognitive_debt_risk === "baja"
                                  ? "text-emerald-700"
                                  : s.cognitive_debt_risk === "moderada"
                                      ? "text-amber-700"
                                      : "text-rose-600";
                          const gapTag = s.intention_processing_gap ? " · brecha" : "";
                          return `<div class="font-mono-num text-[9px] ${dCls} mt-0.5">Deuda ${s.cognitive_debt_score}${gapTag}</div>`;
                      })()
                    : "";

            const pauseParts = [];
            if (s.break_minutes !== null && s.break_minutes !== undefined && s.break_minutes > 0) {
                pauseParts.push(`☕ ${s.break_minutes}m`);
            }
            if (
                s.paused_minutes !== null &&
                s.paused_minutes !== undefined &&
                s.paused_minutes > 0
            ) {
                pauseParts.push(`⏸ ${s.paused_minutes}m`);
            }
            if (
                s.longest_focus_streak_minutes !== null &&
                s.longest_focus_streak_minutes !== undefined &&
                (pauseParts.length > 0 || s.longest_focus_streak_minutes < s.duration_minutes)
            ) {
                pauseParts.push(`tramo ${s.longest_focus_streak_minutes}m`);
            }
            const pauseLine =
                pauseParts.length > 0
                    ? `<div class="text-[10px] text-gray-500 font-mono-num mt-0.5">${pauseParts.join(" · ")}${s.focus_efficiency_pct !== null && s.focus_efficiency_pct !== undefined ? ` · ${Math.round(s.focus_efficiency_pct)}% foco` : ""}</div>`
                    : "";

            const actualEndShort = s.actual_end_time ? s.actual_end_time.slice(0, 5) : null;
            const endShort = s.end_time.slice(0, 5);
            const actualEndSuffix =
                actualEndShort && actualEndShort !== endShort ? ` · cierre ${actualEndShort}` : "";

            return `
                <tr class="hover:bg-gray-50/80 transition">
                    <td class="py-2 px-3 whitespace-nowrap">
                        <div class="font-mono-num font-medium text-gray-900">${escapeHtml(s.session_date)}</div>
                        <div class="font-mono-num text-[10px] text-gray-400"${actualEndShort && actualEndShort !== endShort ? ` title="Cierre real del bloque: ${escapeHtml(actualEndShort)}"` : ""}>${s.start_time.slice(0, 5)}–${endShort}${escapeHtml(actualEndSuffix)} · ${escapeHtml(s.time_slot)}</div>
                    </td>
                    <td class="py-2 px-3">
                        <div class="flex items-center gap-1.5">
                            <span class="w-2 h-2 rounded-full shrink-0" style="background:${escapeHtml(s.subject_color || "#4f46e5")}"></span>
                            <span class="font-medium text-gray-900">${escapeHtml(s.subject_name || "")}</span>
                            ${isWork ? '<span class="hx-badge-work text-[9px] font-medium px-1.5 py-0.5 rounded">Trabajo</span>' : ""}
                        </div>
                        <div class="text-[11px] text-gray-500 pl-3.5">${escapeHtml(s.topic_name || emptyTopicLabel)}</div>
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap">
                        <span class="font-mono-num font-semibold text-gray-900">${s.duration_minutes}m</span>${modeBadge}${cycleBadge}
                        <div class="text-[10px] text-gray-400 font-mono-num">${energyText} · ${s.interruptions_count} int</div>
                        ${pauseLine}
                    </td>
                    <td class="py-2 px-3">
                        <div class="flex flex-wrap gap-1">${acts}</div>
                        ${tagPills ? `<div class="flex flex-wrap gap-1 mt-1">${tagPills}</div>` : ""}
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap">
                        <span class="font-mono-num text-[10px] font-medium px-1.5 py-0.5 rounded border ${aiCls}">IA Nv.${s.ai_delegation_level}</span>
                        <div class="text-[10px] text-gray-500 mt-0.5">${escapeHtml(supportOrBlock)}</div>
                        ${debtBadge}
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap">
                        <span class="text-[10px] font-medium px-1.5 py-0.5 rounded border ${layer.cls}">${layer.text}</span>
                        <div class="text-[10px] text-gray-400 mt-0.5">${SEQUENCE_LABELS[s.daily_sequence_type] || s.daily_sequence_type}</div>
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap text-right font-mono-num">
                        <span class="text-indigo-700 font-medium">+${s.avatar_xp_earned}</span>
                        <span class="text-gray-300">/</span>
                        ${masteryCell}
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap text-right">
                        <button type="button" class="text-indigo-600 hover:text-indigo-900 font-medium mr-2" data-edit-session="${s.id}">Editar</button>
                        <button type="button" class="text-rose-600 hover:text-rose-900 font-medium" data-delete-session="${s.id}">Eliminar</button>
                    </td>
                </tr>
            `;
        })
        .join("");
}
