/**
 * Renderizado de barra superior, KPIs adaptativos, filtros globales y Dashboard analítico.
 * Consume los resúmenes ipsativos (`analytics.insights`) ya calculados por el backend.
 */

import {
    renderAiAgencyChart,
    renderBreakPatternsChart,
    renderCognitiveDebtChart,
    renderConcentrationBandsChart,
    renderDumbbellChart,
    renderFocusEfficiencyChart,
    renderHeatmap,
    renderOptimalReviewMap,
    renderProgressLayersChart,
    renderWorkFragmentationChart,
    renderWorkSaturationChart,
} from "./charts.js";
import {
    ACTIVITY_LABELS,
    AI_DESIGN_MODE_LABELS,
    MEDIUM_LABELS,
    SEQUENCE_LABELS,
    dateOffsetLocalISO,
    escapeHtml,
    formatMinutesCompact,
    getSubjectTrackingMode,
    state,
    todayLocalISO,
} from "./state.js";

export function populateGlobalSubjectFilter() {
    const select = document.getElementById("filter-subject");
    if (!select) return;
    const prev = state.filters.subject_id;
    let filteredSubjects = state.subjects;
    if (state.filters.tracking_mode) {
        filteredSubjects = filteredSubjects.filter(
            (s) => getSubjectTrackingMode(s) === state.filters.tracking_mode,
        );
    }
    if (state.filters.context) {
        filteredSubjects = filteredSubjects.filter((s) => s.context === state.filters.context);
    }

    select.innerHTML = ['<option value="">Todos los espacios</option>']
        .concat(
            filteredSubjects.map(
                (s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`,
            ),
        )
        .join("");

    if (prev && filteredSubjects.some((s) => String(s.id) === String(prev))) {
        select.value = prev;
    } else {
        state.filters.subject_id = "";
        select.value = "";
    }
}

export function populateGlobalTagFilter() {
    const select = document.getElementById("filter-tag");
    const datalist = document.getElementById("tags-datalist");
    if (datalist) {
        datalist.innerHTML = state.tags
            .map((t) => `<option value="${escapeHtml(t.slug)}">#${escapeHtml(t.slug)} (${t.session_count})</option>`)
            .join("");
    }
    if (!select) return;
    const prev = state.filters.tag;
    select.innerHTML = ['<option value="">Todas las #etiquetas</option>']
        .concat(
            state.tags.map(
                (t) =>
                    `<option value="${escapeHtml(t.slug)}">#${escapeHtml(t.slug)} (${t.session_count})</option>`,
            ),
        )
        .join("");
    if (prev && state.tags.some((t) => t.slug === prev)) {
        select.value = prev;
    } else {
        state.filters.tag = "";
        select.value = "";
    }
}

export function syncTagFilterModeButton() {
    const btn = document.getElementById("btn-filter-tag-mode");
    if (!btn) return;
    const isExclude = state.filters.tag_mode === "exclude";
    btn.textContent = isExclude ? "Sin" : "Con";
    btn.classList.toggle("is-exclude", isExclude);
    btn.setAttribute("aria-pressed", String(isExclude));
    btn.setAttribute(
        "data-hx-tip",
        isExclude
            ? "Excluyendo sesiones con esta #etiqueta (clic para volver a Incluir)"
            : "Incluyendo sesiones con esta #etiqueta (clic para cambiar a Excluir)",
    );
}

export function syncModeFilterButtons() {
    document.querySelectorAll("#filter-mode-group [data-mode-filter]").forEach((btn) => {
        const active = btn.dataset.modeFilter === state.filters.tracking_mode;
        btn.className = active
            ? "px-2.5 py-1 rounded-md font-medium bg-indigo-600 text-white transition"
            : "px-2.5 py-1 rounded-md font-medium text-gray-600 hover:text-gray-900 transition";
    });
}

export function syncPeriodFilterButtons() {
    document.querySelectorAll("#filter-period-group [data-period-filter]").forEach((btn) => {
        const active = btn.dataset.periodFilter === state.filters.period;
        btn.className = active
            ? "px-2 py-1 rounded-md font-medium bg-indigo-600 text-white transition"
            : "px-2 py-1 rounded-md font-medium text-gray-600 hover:text-gray-900 transition";
    });
}

export function applyPeriodFilterPreset(periodValue) {
    const normalized = ["7", "30", "90", "all"].includes(periodValue) ? periodValue : "all";
    state.filters.period = normalized;
    if (normalized === "all") {
        state.filters.date_from = "";
        state.filters.date_to = "";
    } else {
        const days = Number(normalized);
        state.filters.date_from = dateOffsetLocalISO(days - 1);
        state.filters.date_to = todayLocalISO();
    }
    const fromEl = document.getElementById("filter-date-from");
    const toEl = document.getElementById("filter-date-to");
    if (fromEl) fromEl.value = state.filters.date_from;
    if (toEl) toEl.value = state.filters.date_to;
    syncPeriodFilterButtons();
}

export function inferPeriodFromDates() {
    const { date_from: fromVal, date_to: toVal } = state.filters;
    if (!fromVal && !toVal) {
        state.filters.period = "all";
    } else if (toVal === todayLocalISO()) {
        if (fromVal === dateOffsetLocalISO(6)) state.filters.period = "7";
        else if (fromVal === dateOffsetLocalISO(29)) state.filters.period = "30";
        else if (fromVal === dateOffsetLocalISO(89)) state.filters.period = "90";
        else state.filters.period = "custom";
    } else {
        state.filters.period = "custom";
    }
    syncPeriodFilterButtons();
}

export function renderHeaderGamification() {
    const profile = state.profile;
    const isMinimal = Boolean(profile?.minimal_mode);

    document.querySelectorAll("[data-rpg-chrome]").forEach((el) => {
        el.classList.toggle("hidden", isMinimal);
    });
    const settingsToggle = document.getElementById("settings-minimal-mode");
    const sidebarToggle = document.getElementById("sidebar-minimal-mode");
    if (settingsToggle) settingsToggle.checked = isMinimal;
    if (sidebarToggle) sidebarToggle.checked = isMinimal;
    if (!profile) return;

    const emblemEl = document.getElementById("header-emblem-emoji");
    const titleEl = document.getElementById("header-active-title");
    const coinsEl = document.getElementById("header-coins-balance");
    const gemsEl = document.getElementById("header-gems-balance");

    if (emblemEl) emblemEl.textContent = profile.equipped_emblem?.icon_emoji || "🧠";
    if (titleEl) titleEl.textContent = profile.equipped_title?.name || profile.display_name || "Explorador";
    if (coinsEl) coinsEl.textContent = String(profile.coins_balance ?? 0);
    if (gemsEl) gemsEl.textContent = String(profile.gems_balance ?? 0);

    const pulseCoinsEl = document.getElementById("pulse-rpg-coins");
    const pulseGemsEl = document.getElementById("pulse-rpg-gems");
    const pulseLevelEl = document.getElementById("pulse-rpg-level");
    if (pulseCoinsEl) pulseCoinsEl.textContent = String(profile.coins_balance ?? 0);
    if (pulseGemsEl) pulseGemsEl.textContent = String(profile.gems_balance ?? 0);
    if (pulseLevelEl) {
        const level = profile.global_progress?.level ?? state.analytics?.kpis?.avatar_progress?.level ?? 1;
        pulseLevelEl.textContent = `Nv. ${level}`;
    }
}

function renderTodayPulse(pulse) {
    if (!pulse) return;
    const dotEl = document.getElementById("today-pulse-dot");
    const sessEl = document.getElementById("today-pulse-sessions");
    const cyclesEl = document.getElementById("today-pulse-cycles");
    const netEl = document.getElementById("today-pulse-net");
    const metaEl = document.getElementById("today-pulse-meta");

    const hasActivity = pulse.sessions_count > 0;
    if (dotEl) {
        dotEl.className = `w-2 h-2 rounded-full ${hasActivity ? "bg-emerald-500" : "bg-gray-200"}`;
    }
    if (sessEl) {
        sessEl.textContent = `${pulse.sessions_count} ${pulse.sessions_count === 1 ? "sesión" : "sesiones"}`;
    }
    if (cyclesEl) {
        const c = pulse.sustained_cycles_count || 0;
        cyclesEl.textContent = `${c} ${c === 1 ? "bloque encadenado" : "bloques encadenados"}`;
        cyclesEl.className = `font-mono-num cursor-help ${c > 0 ? "text-emerald-700 font-semibold" : "text-gray-500"}`;
    }
    if (netEl) {
        netEl.textContent = `${formatMinutesCompact(pulse.net_minutes)} netos`;
    }
    if (metaEl) {
        const parts = [];
        if (
            pulse.longest_focus_streak_minutes !== null &&
            pulse.longest_focus_streak_minutes !== undefined
        ) {
            parts.push(`<span>tramo máx. <strong class="text-gray-900">${pulse.longest_focus_streak_minutes}m</strong></span>`);
        }
        if (hasActivity && !state.profile?.minimal_mode) {
            parts.push(
                `<span class="cursor-help" data-hx-tip="Bonos de continuidad (+15 Avatar XP por Flow ≥40 min continuos o por cada retorno tras Descanso válido 3:1, tope diario saludable de ${pulse.continuity_bonuses_cap}).">continuidad ${pulse.continuity_bonuses_used}/${pulse.continuity_bonuses_cap}</span>`,
            );
        }
        metaEl.innerHTML = parts.join('<span class="text-gray-400">·</span>');
    }
}

export function renderHeaderAndKpis() {
    if (!state.analytics) return;
    const { kpis, today_pulse: todayPulse } = state.analytics;
    const av = kpis.avatar_progress;
    const wc = kpis.weekly_consistency;
    const isWorkView = state.filters.tracking_mode === "work";
    const isStudyView = state.filters.tracking_mode === "study";

    const avLevelEl = document.getElementById("header-avatar-level");
    const avXpEl = document.getElementById("header-avatar-xp");
    const avPctEl = document.getElementById("header-avatar-pct");
    const avBarEl = document.getElementById("header-avatar-bar");
    if (avLevelEl) avLevelEl.textContent = `Nv. ${av.level}`;
    if (avXpEl) avXpEl.textContent = `${av.total_xp} XP`;
    if (avPctEl) avPctEl.textContent = `${Math.round(av.progress_pct)}%`;
    if (avBarEl) avBarEl.style.width = `${Math.min(100, av.progress_pct)}%`;

    renderHeaderGamification();

    const consTextEl = document.getElementById("header-consistency-text");
    if (consTextEl) consTextEl.textContent = `${wc.active_days_this_week}/${wc.weekly_days_goal} d`;
    const dotsEl = document.getElementById("header-consistency-dots");
    if (dotsEl) {
        dotsEl.innerHTML = Array.from({ length: wc.weekly_days_goal }, (_, i) => {
            const filled = i < wc.active_days_this_week;
            return `<span class="w-2 h-2 rounded-full ${filled ? "bg-emerald-500" : "bg-gray-200"}"></span>`;
        }).join("");
    }

    const ratio = kpis.total_hours > 0 ? Math.round((kpis.consolidated_hours / kpis.total_hours) * 100) : 0;
    document.getElementById("kpi-hours-label").textContent = isWorkView
        ? "Horas Profundas"
        : "Horas Consolidadas";
    document.getElementById("kpi-consolidated-hours").textContent = `${kpis.consolidated_hours.toFixed(1)} h`;
    document.getElementById("kpi-total-hours").textContent = `/ ${kpis.total_hours.toFixed(1)} h totales`;
    document.getElementById("kpi-consolidated-ratio").textContent = `${ratio}%`;

    const bfEl = document.getElementById("kpi-brain-first");
    if (isWorkView) {
        document.getElementById("kpi-agency-label").textContent = "Agencia Verificada";
        document.getElementById("kpi-agency-target").textContent = "IA Nv. 0–2";
        document.getElementById("kpi-agency-sub").textContent = "con revisión humana";
        const verRate = kpis.work_verified_agency_rate_pct;
        bfEl.textContent = verRate !== null && verRate !== undefined ? `${verRate}%` : "—";
        bfEl.className = `font-mono-num text-lg font-semibold ${
            verRate !== null && verRate >= 80 ? "text-emerald-700" : "text-gray-900"
        }`;
    } else {
        document.getElementById("kpi-agency-label").textContent = "Tasa Brain-First";
        document.getElementById("kpi-agency-target").textContent = "Meta ≥60%";
        document.getElementById("kpi-agency-sub").textContent = "IA Nv. 0–1";
        bfEl.textContent = kpis.brain_first_rate_pct !== null ? `${kpis.brain_first_rate_pct}%` : "—";
        bfEl.className = `font-mono-num text-lg font-semibold ${
            kpis.brain_first_rate_pct !== null && kpis.brain_first_rate_pct >= 60
                ? "text-emerald-700"
                : "text-gray-900"
        }`;
    }

    const pulseLevelEl = document.getElementById("pulse-rpg-level");
    const pulseMasteryEl = document.getElementById("pulse-rpg-mastery");
    if (pulseLevelEl) pulseLevelEl.textContent = `Nv. ${av.level}`;
    if (pulseMasteryEl) pulseMasteryEl.textContent = `${kpis.total_mastery_xp} XP`;

    const drEl = document.getElementById("kpi-delayed-retention");
    if (isStudyView) {
        document.getElementById("kpi-third-label").textContent = "Retención Diferida";
        document.getElementById("kpi-third-tag").textContent = "≥ 24h";
        document.getElementById("kpi-third-sub").textContent = "evocación real";
        drEl.textContent =
            kpis.delayed_retention_rate_pct !== null ? `${kpis.delayed_retention_rate_pct}%` : "—";
    } else {
        document.getElementById("kpi-third-label").textContent = "Cambio de Energía";
        document.getElementById("kpi-third-tag").textContent = "ΔE medio";
        document.getElementById("kpi-third-sub").textContent = "final − inicial";
        const dE = kpis.avg_energy_delta;
        drEl.textContent = dE !== null && dE !== undefined ? `${dE > 0 ? `+${dE}` : dE}` : "—";
    }

    document.getElementById("kpi-consistency-days").textContent =
        `${wc.active_days_this_week} / ${wc.weekly_days_goal}`;
    const cBadge = document.getElementById("kpi-consistency-badge");
    cBadge.textContent = wc.goal_met ? "Meta cumplida" : "En progreso";
    cBadge.className = `text-[10px] font-medium ${wc.goal_met ? "text-emerald-700" : "text-gray-400"}`;

    const fifthEl = document.getElementById("kpi-mastery-xp");
    if (isWorkView) {
        document.getElementById("kpi-fifth-label").textContent = "Bloques Profundos";
        fifthEl.textContent =
            kpis.work_deep_block_rate_pct !== null && kpis.work_deep_block_rate_pct !== undefined
                ? `${kpis.work_deep_block_rate_pct}%`
                : "—";
        fifthEl.className = "font-mono-num text-lg font-semibold text-gray-900";
        document.getElementById("kpi-fifth-sub").textContent = "sin interrupciones";
    } else {
        document.getElementById("kpi-fifth-label").textContent = "Duración Promedio";
        fifthEl.textContent =
            kpis.total_sessions > 0
                ? `${Math.round((kpis.total_hours * 60) / kpis.total_sessions)} min`
                : "—";
        fifthEl.className = "font-mono-num text-lg font-semibold text-gray-900";
        document.getElementById("kpi-fifth-sub").textContent = "por sesión neta";
    }
    document.getElementById("kpi-total-sessions").textContent = `${kpis.total_sessions} sesiones`;
    renderTodayPulse(todayPulse);
}

function renderChartInsights(analytics) {
    const ins = analytics.insights || {};

    // 1. Ventana Óptima -> píldoras accionables en 1 clic
    const optBar = document.getElementById("insight-optimal");
    if (optBar) {
        const candidates = ins.optimal_review_candidates || [];
        if (candidates.length === 0) {
            optBar.classList.add("hidden");
        } else {
            const pills = candidates
                .map((t) => {
                    const riskCls = t.in_optimal_window ? "" : "is-risk";
                    return `<button type="button" class="hx-quick-review-pill ${riskCls}" data-quick-study-subject="${t.subject_id}" data-quick-study-topic="${t.topic_id}" title="Iniciar sesión de repaso para ${escapeHtml(t.topic_name)} (${escapeHtml(t.subject_name)})">` +
                        `<span>${escapeHtml(t.topic_name)}</span>` +
                        `<span class="font-mono-num opacity-80">R ${t.retrievability_pct}%</span>` +
                    "</button>";
                })
                .join("");
            optBar.innerHTML = `<span class="text-gray-400 shrink-0">Repasar hoy (1 clic):</span>${pills}`;
            optBar.classList.remove("hidden");
        }
    }

    // 2. Dumbbell -> mayor brecha de Ilusión de Competencia vs mejor retención
    const dumbBar = document.getElementById("insight-dumbbell");
    if (dumbBar) {
        const hl = ins.fluency_gap_highlight;
        if (!hl) {
            dumbBar.classList.add("hidden");
        } else {
            const parts = [];
            if (hl.biggest_gap_activity) {
                parts.push(
                    `<span>Mayor brecha: <strong class="text-rose-600">${ACTIVITY_LABELS[hl.biggest_gap_activity] || hl.biggest_gap_activity}</strong> <span class="font-mono-num">(${hl.biggest_gap_fluency_pct}% fluida → ${hl.biggest_gap_retention_pct}% ret.)</span></span>`,
                );
            }
            parts.push(
                `<span>Mayor retención: <strong class="text-emerald-700">${ACTIVITY_LABELS[hl.best_retention_activity] || hl.best_retention_activity}</strong> <span class="font-mono-num">(${hl.best_retention_pct}%)</span></span>`,
            );
            dumbBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
            dumbBar.classList.remove("hidden");
        }
    }

    // 3. Circadiano -> celda pico real del usuario
    const heatBar = document.getElementById("insight-heatmap");
    if (heatBar) {
        const peak = ins.circadian_peak;
        if (!peak) {
            heatBar.classList.add("hidden");
        } else {
            heatBar.innerHTML =
                `<span>Pico real: <strong class="text-indigo-700">${escapeHtml(peak.time_slot)} · E${peak.energy_level}</strong></span>` +
                `<span class="font-mono-num text-gray-400">(${Math.round(peak.avg_duration_minutes)}m media · ${Math.round(peak.flow_rate_pct)}% Flow · n=${peak.session_count})</span>`;
            heatBar.classList.remove("hidden");
        }
    }

    // 4. Agencia IA -> Estudio (Brain-First) vs Trabajo (Agencia verificada + Bugfix)
    const aiBar = document.getElementById("insight-ai");
    if (aiBar) {
        const latestAi = ins.ai_latest_week;
        if (!latestAi) {
            aiBar.classList.add("hidden");
        } else if (state.filters.tracking_mode === "work") {
            const verRate = analytics.kpis?.work_verified_agency_rate_pct;
            const bugAct = (analytics.work_activity_breakdown || []).find(
                (a) => a.activity === "depuracion_bugfix",
            );
            const parts = [];
            if (verRate !== null && verRate !== undefined) {
                parts.push(
                    `<span>Agencia verificada (Nv. 0–2): <strong class="font-mono-num text-emerald-700">${verRate}%</strong></span>`,
                );
            }
            if (bugAct) {
                parts.push(
                    `<span>Depuración/Bugfix: <strong class="font-mono-num text-amber-700">${bugAct.total_hours}h</strong> <span class="font-mono-num text-gray-400">(n=${bugAct.session_count})</span></span>`,
                );
            }
            if (parts.length > 0) {
                aiBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
                aiBar.classList.remove("hidden");
            } else {
                aiBar.classList.add("hidden");
            }
        } else {
            const cls = latestAi.brain_first_pct >= 60 ? "text-emerald-700" : "text-amber-700";
            aiBar.innerHTML =
                `<span>Última semana (<span class="font-mono-num">${escapeHtml(latestAi.label)}</span>): <strong class="font-mono-num ${cls}">${latestAi.brain_first_pct}% Brain-First</strong></span>` +
                (latestAi.global_brain_first_pct !== null
                    ? `<span class="font-mono-num text-gray-400">(acumulado: ${latestAi.global_brain_first_pct}%)</span>`
                    : "");
            aiBar.classList.remove("hidden");
        }
    }

    // 5. Capas Semanales
    const layersBar = document.getElementById("insight-layers");
    if (layersBar) {
        const latest = ins.layers_latest_week;
        if (!latest) {
            layersBar.classList.add("hidden");
        } else {
            layersBar.innerHTML =
                `<span>Última semana (<span class="font-mono-num">${escapeHtml(latest.iso_week)}</span>): <strong class="font-mono-num text-emerald-700">${latest.consolidated_pct}% consolidadas</strong></span>` +
                `<span class="font-mono-num text-gray-400">(${latest.consolidated_hours.toFixed(1)}h / ${latest.total_hours.toFixed(1)}h)</span>`;
            layersBar.classList.remove("hidden");
        }
    }

    // 6. Trabajo — Insight de Fragmentación
    const fragBar = document.getElementById("insight-work-fragmentation");
    if (fragBar) {
        const frag = ins.work_fragmentation_summary;
        if (!frag) {
            fragBar.classList.add("hidden");
        } else {
            const parts = [];
            if (frag.zero_int_fluida_pct !== null && frag.zero_int_fluida_pct !== undefined) {
                parts.push(
                    `<span>Sin cortes: <strong class="font-mono-num text-emerald-700">${frag.zero_int_fluida_pct}% fluida</strong></span>`,
                );
            }
            if (
                frag.high_int_heavy_or_stuck_pct !== null &&
                frag.high_int_heavy_or_stuck_pct !== undefined
            ) {
                parts.push(
                    `<span>3+ int.: <strong class="font-mono-num text-rose-600">${frag.high_int_heavy_or_stuck_pct}% pesada/atorado</strong></span>`,
                );
            }
            parts.push(
                `<span class="font-mono-num text-gray-400">(n=${frag.total_n}${frag.is_initial_sample ? " · muestra inicial" : ""})</span>`,
            );
            fragBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
            fragBar.classList.remove("hidden");
        }
    }

    // 7. Trabajo — Insight de Saturación Diaria (~4h)
    const satBar = document.getElementById("insight-work-saturation");
    if (satBar) {
        const sat = ins.work_saturation_summary;
        if (!sat) {
            satBar.classList.add("hidden");
        } else {
            const fmt = (v) => (v > 0 ? `+${v}` : String(v));
            const parts = [];
            if (sat.under_or_eq_4h_avg_delta !== null && sat.under_or_eq_4h_avg_delta !== undefined) {
                parts.push(
                    `<span>≤ 4h/día: <strong class="font-mono-num text-emerald-700">ΔE ${fmt(sat.under_or_eq_4h_avg_delta)}</strong> <span class="text-gray-400">(${sat.under_or_eq_4h_days}d)</span></span>`,
                );
            }
            if (sat.over_4h_avg_delta !== null && sat.over_4h_avg_delta !== undefined) {
                parts.push(
                    `<span>&gt; 4h/día: <strong class="font-mono-num text-amber-700">ΔE ${fmt(sat.over_4h_avg_delta)}</strong> <span class="text-gray-400">(${sat.over_4h_days}d)</span></span>`,
                );
            }
            satBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
            satBar.classList.remove("hidden");
        }
    }

    // 8. Estudio — Insight de Deuda Cognitiva y Brecha de Procesamiento (HU-008)
    const debtBar = document.getElementById("insight-cognitive-debt");
    if (debtBar) {
        const debt = ins.cognitive_debt_highlight;
        if (!debt) {
            debtBar.classList.add("hidden");
        } else {
            const scoreCls =
                debt.overall_avg_debt_score <= 25
                    ? "text-emerald-700"
                    : debt.overall_avg_debt_score <= 60
                        ? "text-amber-700"
                        : "text-rose-600";
            const parts = [
                `<span>Deuda media: <strong class="font-mono-num ${scoreCls}">${debt.overall_avg_debt_score}/100</strong></span>`,
                `<span>Brecha intención→proc.: <strong class="font-mono-num text-amber-700">${debt.overall_gap_rate_pct}%</strong></span>`,
            ];
            if (debt.highest_gap_mode) {
                parts.push(
                    `<span>Mayor brecha: <strong class="text-rose-600">${escapeHtml(AI_DESIGN_MODE_LABELS[debt.highest_gap_mode] || debt.highest_gap_mode)}</strong> <span class="font-mono-num">(${debt.highest_gap_rate_pct}%)</span></span>`,
                );
            }
            if (debt.best_extraction_mode) {
                parts.push(
                    `<span>Mayor extracción: <strong class="text-emerald-700">${escapeHtml(AI_DESIGN_MODE_LABELS[debt.best_extraction_mode] || debt.best_extraction_mode)}</strong> <span class="font-mono-num">(${debt.best_extraction_pct}%)</span></span>`,
                );
            }
            parts.push(
                `<span class="font-mono-num text-gray-400">(n=${debt.n_evaluated}${debt.is_initial_sample ? " · muestra inicial" : ""})</span>`,
            );
            debtBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
            debtBar.classList.remove("hidden");
        }
    }

    // 9. HU-016 — Insights transversales de Foco, Concentración y Descansos
    const focusData = analytics.focus_analytics || {};
    const focusUnlocked = Boolean(focusData.unlocked);
    const fIns = focusData.insight || {};

    const concBar = document.getElementById("insight-concentration-bands");
    if (concBar) {
        if (!focusUnlocked || focusData.timeline_sessions_count === 0) {
            concBar.classList.add("hidden");
        } else {
            const parts = [];
            if (fIns.peak_distraction_band) {
                parts.push(
                    `<span>Pico corte: <strong class="font-mono-num text-rose-600">${escapeHtml(fIns.peak_distraction_band)}</strong></span>`,
                );
            }
            if (fIns.peak_break_band) {
                parts.push(
                    `<span>1.er descanso: <strong class="font-mono-num text-emerald-700">${escapeHtml(fIns.peak_break_band)}</strong></span>`,
                );
            }
            if (
                fIns.avg_longest_streak_minutes !== null &&
                fIns.avg_longest_streak_minutes !== undefined
            ) {
                parts.push(
                    `<span>Tramo máx. medio: <strong class="font-mono-num text-gray-900">${fIns.avg_longest_streak_minutes}m</strong></span>`,
                );
            }
            if (fIns.clean_sessions_count > 0) {
                parts.push(
                    `<span class="font-mono-num text-gray-400">(${fIns.clean_sessions_count} sin cortes)</span>`,
                );
            }
            if (parts.length > 0) {
                concBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
                concBar.classList.remove("hidden");
            } else {
                concBar.classList.add("hidden");
            }
        }
    }

    const patBar = document.getElementById("insight-break-patterns");
    if (patBar) {
        if (!focusUnlocked || !fIns.best_pattern_label) {
            patBar.classList.add("hidden");
        } else {
            const fmt = (v) => (v > 0 ? `+${v}` : String(v));
            const parts = [
                `<span>Mejor patrón: <strong class="text-emerald-700">${escapeHtml(fIns.best_pattern_label)}</strong></span>`,
            ];
            if (
                fIns.best_pattern_energy_delta !== null &&
                fIns.best_pattern_energy_delta !== undefined
            ) {
                parts.push(
                    `<span class="font-mono-num text-gray-700">ΔE ${fmt(fIns.best_pattern_energy_delta)}</span>`,
                );
            }
            if (
                fIns.best_pattern_fluida_pct !== null &&
                fIns.best_pattern_fluida_pct !== undefined
            ) {
                parts.push(
                    `<span class="font-mono-num text-gray-400">${fIns.best_pattern_fluida_pct}% fluida</span>`,
                );
            }
            patBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
            patBar.classList.remove("hidden");
        }
    }

    const effBar = document.getElementById("insight-focus-efficiency");
    if (effBar) {
        if (
            !focusUnlocked ||
            (fIns.overall_focus_efficiency_pct === null ||
                fIns.overall_focus_efficiency_pct === undefined)
        ) {
            effBar.classList.add("hidden");
        } else {
            const parts = [
                `<span>Media: <strong class="font-mono-num text-indigo-700">${fIns.overall_focus_efficiency_pct}%</strong></span>`,
            ];
            if (fIns.best_efficiency_slot) {
                parts.push(
                    `<span>Mejor franja: <strong class="text-emerald-700">${escapeHtml(fIns.best_efficiency_slot)}</strong> <span class="font-mono-num">(${fIns.best_efficiency_slot_pct}%)</span></span>`,
                );
            }
            parts.push(
                `<span class="font-mono-num text-gray-400">(n=${focusData.filtered_timed_sessions_count})</span>`,
            );
            effBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
            effBar.classList.remove("hidden");
        }
    }
}

function renderStrategySummary(summary) {
    const el = document.getElementById("strategy-summary-strip");
    if (!el) return;
    const pills = [];

    for (const item of summary?.by_sequence || []) {
        const ret = item.delayed_retention_rate_pct !== null ? `${item.delayed_retention_rate_pct}%` : "s/d";
        pills.push(
            `<span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-gray-50 border border-gray-200">` +
                `<span class="text-gray-600">${SEQUENCE_LABELS[item.category] || item.category}:</span>` +
                `<strong class="font-mono-num text-gray-900">${ret}</strong>` +
                `<span class="font-mono-num text-[10px] text-gray-400">(n=${item.n_sessions})</span>` +
            "</span>",
        );
    }

    for (const item of summary?.by_medium || []) {
        const ret = item.delayed_retention_rate_pct !== null ? `${item.delayed_retention_rate_pct}%` : "s/d";
        pills.push(
            `<span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-indigo-50/50 border border-indigo-200/70">` +
                `<span class="text-indigo-900">${MEDIUM_LABELS[item.category] || item.category}:</span>` +
                `<strong class="font-mono-num text-indigo-700">${ret}</strong>` +
                `<span class="font-mono-num text-[10px] text-indigo-400">(n=${item.n_sessions})</span>` +
            "</span>",
        );
    }

    el.innerHTML =
        pills.length > 0
            ? pills.join("")
            : '<span class="text-gray-400">Registra sesiones y revisitas para ver evidencia comparada.</span>';
}

export function renderDashboard(onQuickReviewTopic) {
    if (!state.analytics) return;
    const mode = state.filters.tracking_mode;
    const isWorkOnly = mode === "work";
    const hasFragOrSatData =
        (state.analytics.work_fragmentation_impact || []).length > 0 ||
        (state.analytics.work_daily_saturation || []).length > 0;
    const focusData = state.analytics.focus_analytics || null;
    const showFocusHu016Row = Boolean(focusData?.unlocked);

    // Fragmentación y Saturación ahora son transversales (Todo, Estudio y Trabajo)
    const showWorkRow = isWorkOnly || hasFragOrSatData;
    document.getElementById("dashboard-work-row")?.classList.toggle("hidden", !showWorkRow);
    document.getElementById("dashboard-focus-hu016-row")?.classList.toggle("hidden", !showFocusHu016Row);

    const focusEnergySection = document.getElementById("dashboard-focus-energy-section");
    if (focusEnergySection) {
        focusEnergySection.classList.toggle("hidden", !showWorkRow && !showFocusHu016Row);
        focusEnergySection.classList.toggle("order-1", isWorkOnly);
        focusEnergySection.classList.toggle("order-4", !isWorkOnly);
    }

    document.getElementById("dashboard-study-row")?.classList.toggle("hidden", isWorkOnly);
    document.getElementById("card-progress-layers")?.classList.toggle("hidden", isWorkOnly);
    document.getElementById("card-cognitive-debt")?.classList.toggle("hidden", isWorkOnly);
    document.getElementById("card-strategy-summary")?.classList.toggle("hidden", isWorkOnly);

    const heatCard = document.getElementById("card-heatmap");
    const aiCard = document.getElementById("card-ai-agency");
    if (heatCard) {
        heatCard.className = `hx-card ${isWorkOnly ? "lg:col-span-6" : "lg:col-span-4"} flex flex-col`;
    }
    if (aiCard) {
        aiCard.className = `hx-card ${isWorkOnly ? "lg:col-span-6" : "lg:col-span-4"} flex flex-col`;
    }

    const satSub = document.getElementById("subtitle-work-saturation");
    if (satSub) {
        satSub.textContent =
            mode === "work"
                ? "Horas acumuladas de trabajo × ΔE promedio · referencias en 4h y 6h"
                : mode === "study"
                    ? "Horas acumuladas de estudio × ΔE promedio · referencias en 4h y 6h"
                    : "Horas acumuladas del día × ΔE promedio · referencias en 4h y 6h";
    }

    const heatSub = document.getElementById("subtitle-heatmap");
    if (heatSub) {
        heatSub.textContent = isWorkOnly
            ? "Luminancia = duración media · etiqueta inferior = % Profundo · tooltip = ΔE"
            : "Luminancia = duración media · etiqueta inferior = % Flow";
    }
    const aiSub = document.getElementById("subtitle-ai-agency");
    if (aiSub) {
        aiSub.textContent = isWorkOnly
            ? "Proporción de tiempo: Sin IA / Puntual / Agente verificado (Nv. 0–2) vs. Opaca (Nv. 3)"
            : "Proporción de tiempo en Niveles 0–3 · línea en 60% Brain-First";
    }

    renderHeatmap(state.analytics.heatmap_time_energy, mode);
    renderAiAgencyChart(
        state.aiChartView === "weekly"
            ? state.analytics.ai_agency_weekly
            : state.analytics.ai_agency_by_subject,
        mode,
        state.aiChartView === "weekly",
    );

    if (showWorkRow) {
        renderWorkFragmentationChart(state.analytics.work_fragmentation_impact);
        renderWorkSaturationChart(state.analytics.work_daily_saturation, mode);
    }

    if (showFocusHu016Row && focusData) {
        renderConcentrationBandsChart(focusData.concentration_bands);
        renderBreakPatternsChart(
            focusData.break_pattern_comparison,
            state.breakPatternChartView,
        );
        renderFocusEfficiencyChart(
            state.focusEffChartView === "subject"
                ? focusData.efficiency_by_subject
                : focusData.efficiency_by_time_slot,
        );
    }

    if (!isWorkOnly) {
        renderOptimalReviewMap(state.analytics.optimal_review_map, onQuickReviewTopic);
        renderDumbbellChart(state.analytics.fluency_vs_retention_by_method);
        renderProgressLayersChart(state.analytics.progress_accumulation_weekly);
        renderCognitiveDebtChart(state.analytics.cognitive_debt_summary);
        renderStrategySummary(state.analytics.sequence_and_medium_summary);
    }

    renderChartInsights(state.analytics);
}
