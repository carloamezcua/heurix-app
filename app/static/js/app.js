/**
 * Orquestador principal del frontend de StudyTracker.
 * Conecta api.js, timer.js y charts.js con los flujos CRUD,
 * micro-chequeo condicional, previsualización en vivo y vistas tabuladas.
 */

import { api } from "./api.js";
import {
    renderAiAgencyChart,
    renderDumbbellChart,
    renderHeatmap,
    renderOptimalReviewMap,
    renderProgressLayersChart,
} from "./charts.js";
import { DualStudyTimer } from "./timer.js";

const CONTEXTS_REQUIRING_TOPIC = new Set(["Escuela", "Certificación"]);
const CONTEXT_ORDER = ["Escuela", "Certificación", "Proyecto Personal", "Interés Libre"];

const ACTIVITY_LABELS = {
    recuperacion_activa: "Recuperación",
    generativa_elaborativa: "Generativa",
    ejemplos_resueltos: "Ejemplos",
    ejecucion_construccion: "Ejecución",
    pasiva: "Pasiva",
};

const LAYER_LABELS = {
    consolidado_generativo: { text: "Consolidado", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
    construccion_andamiaje: { text: "Andamiaje", cls: "bg-amber-50 text-amber-800 border-amber-200" },
    pasivo_delegado: { text: "Pasivo / Nv.3", cls: "bg-rose-50 text-rose-700 border-rose-200" },
};

const SEQUENCE_LABELS = {
    blocked: "Bloqueado",
    interleaved_related: "Entrelazado (temas)",
    interleaved_cross_subject: "Inter-materia",
};

const MEDIUM_LABELS = {
    paper_and_screen: "Papel + pantalla",
    screen_only: "Solo pantalla",
};

const state = {
    activeTab: "dashboard",
    aiChartView: "subject", // "subject" | "weekly"
    subjects: [],
    topics: [],
    sessions: [],
    analytics: null,
    filters: {
        context: "",
        subject_id: "",
        date_from: "",
        date_to: "",
    },
    sessionFilters: {
        search: "",
        ai_delegation_level: "",
        medium: "",
        progress_layer: "",
    },
    preSession: {
        energy: 4,
        recall: null,
    },
    sessionForm: {
        activities: ["recuperacion_activa"],
        medium: "paper_and_screen",
        ai_delegation_level: 0,
        perceived_effort: "retadora",
        applied_topic_ids: [],
    },
};

let timer = null;
let previewDebounceId = null;
let searchDebounceId = null;

// ---------------------------------------------------------------------------
// Utilidades
// ---------------------------------------------------------------------------

function escapeHtml(value) {
    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
}

function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = `st-toast ${type === "error" ? "is-error" : type === "success" ? "is-success" : ""}`;
    toast.textContent = message;
    container.appendChild(toast);
    window.setTimeout(() => {
        toast.remove();
    }, 3400);
}

function openModal(id) {
    document.getElementById(id)?.classList.remove("hidden");
}

function closeModal(id) {
    document.getElementById(id)?.classList.add("hidden");
}

function todayLocalISO() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
}

function timeNowMinus(minutesAgo) {
    const dt = new Date(Date.now() - minutesAgo * 60 * 1000);
    return `${String(dt.getHours()).padStart(2, "0")}:${String(dt.getMinutes()).padStart(2, "0")}`;
}

function getSubjectById(subjectId) {
    return state.subjects.find((s) => s.id === Number(subjectId)) || null;
}

function getTopicsForSubject(subjectId) {
    return state.topics.filter((t) => t.subject_id === Number(subjectId));
}

function activeAnalyticsFilters() {
    return {
        context: state.filters.context,
        subject_id: state.filters.subject_id,
        date_from: state.filters.date_from,
        date_to: state.filters.date_to,
    };
}

function activeSessionFilters() {
    return {
        ...activeAnalyticsFilters(),
        ...state.sessionFilters,
    };
}

// ---------------------------------------------------------------------------
// Carga y refresco de datos
// ---------------------------------------------------------------------------

async function loadAllData() {
    try {
        const [subjects, topics, analytics, sessions] = await Promise.all([
            api.listSubjects(),
            api.listTopics(),
            api.getAnalyticsSummary(activeAnalyticsFilters()),
            api.listSessions(activeSessionFilters()),
        ]);
        state.subjects = subjects;
        state.topics = topics;
        state.analytics = analytics;
        state.sessions = sessions;

        populateGlobalSubjectFilter();
        renderHeaderAndKpis();
        renderDashboard();
        renderSessionsTable();
        renderCatalog();
    } catch (err) {
        showToast(err.message || "Error al cargar datos de StudyTracker.", "error");
    }
}

async function refreshFilteredViews() {
    try {
        const [analytics, sessions] = await Promise.all([
            api.getAnalyticsSummary(activeAnalyticsFilters()),
            api.listSessions(activeSessionFilters()),
        ]);
        state.analytics = analytics;
        state.sessions = sessions;
        renderHeaderAndKpis();
        renderDashboard();
        renderSessionsTable();
    } catch (err) {
        showToast(err.message || "Error al aplicar filtros.", "error");
    }
}

// ---------------------------------------------------------------------------
// Renderizado: Header, KPIs y Dashboard
// ---------------------------------------------------------------------------

function populateGlobalSubjectFilter() {
    const select = document.getElementById("filter-subject");
    if (!select) return;
    const prev = state.filters.subject_id;
    const filteredSubjects = state.filters.context
        ? state.subjects.filter((s) => s.context === state.filters.context)
        : state.subjects;

    select.innerHTML = ['<option value="">Todas las materias</option>']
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

function renderHeaderAndKpis() {
    if (!state.analytics) return;
    const { kpis } = state.analytics;
    const av = kpis.avatar_progress;
    const wc = kpis.weekly_consistency;

    // Header Avatar
    document.getElementById("header-avatar-level").textContent = `Nv. ${av.level}`;
    document.getElementById("header-avatar-xp").textContent = `${av.total_xp} XP`;
    document.getElementById("header-avatar-pct").textContent = `${Math.round(av.progress_pct)}%`;
    document.getElementById("header-avatar-bar").style.width = `${Math.min(100, av.progress_pct)}%`;

    // Header Consistencia
    document.getElementById("header-consistency-text").textContent =
        `${wc.active_days_this_week}/${wc.weekly_days_goal} d`;
    const dotsEl = document.getElementById("header-consistency-dots");
    if (dotsEl) {
        dotsEl.innerHTML = Array.from({ length: wc.weekly_days_goal }, (_, i) => {
            const filled = i < wc.active_days_this_week;
            return `<span class="w-2 h-2 rounded-full ${filled ? "bg-emerald-500" : "bg-gray-200"}"></span>`;
        }).join("");
    }

    // 5 Tarjetas KPI
    const ratio = kpis.total_hours > 0 ? Math.round((kpis.consolidated_hours / kpis.total_hours) * 100) : 0;
    document.getElementById("kpi-consolidated-hours").textContent = `${kpis.consolidated_hours.toFixed(1)} h`;
    document.getElementById("kpi-total-hours").textContent = `/ ${kpis.total_hours.toFixed(1)} h brutas`;
    document.getElementById("kpi-consolidated-ratio").textContent = `${ratio}%`;

    const bfEl = document.getElementById("kpi-brain-first");
    bfEl.textContent = kpis.brain_first_rate_pct !== null ? `${kpis.brain_first_rate_pct}%` : "—";
    bfEl.className = `font-mono-num text-lg font-semibold ${
        kpis.brain_first_rate_pct !== null && kpis.brain_first_rate_pct >= 60
            ? "text-emerald-700"
            : "text-gray-900"
    }`;

    const drEl = document.getElementById("kpi-delayed-retention");
    drEl.textContent =
        kpis.delayed_retention_rate_pct !== null ? `${kpis.delayed_retention_rate_pct}%` : "—";

    document.getElementById("kpi-consistency-days").textContent =
        `${wc.active_days_this_week} / ${wc.weekly_days_goal}`;
    const cBadge = document.getElementById("kpi-consistency-badge");
    cBadge.textContent = wc.goal_met ? "Meta cumplida" : "En progreso";
    cBadge.className = `text-[10px] font-medium ${wc.goal_met ? "text-emerald-700" : "text-gray-400"}`;

    document.getElementById("kpi-mastery-xp").textContent = `${kpis.total_mastery_xp} XP`;
    document.getElementById("kpi-total-sessions").textContent = `${kpis.total_sessions} sesiones`;
}

function renderDashboard() {
    if (!state.analytics) return;
    renderHeatmap(state.analytics.heatmap_time_energy);
    renderOptimalReviewMap(state.analytics.optimal_review_map, (topicMeta) => {
        openPreSessionModal({
            subjectId: topicMeta.subject_id,
            topicId: topicMeta.topic_id,
        });
    });
    renderDumbbellChart(state.analytics.fluency_vs_retention_by_method);
    renderAiAgencyChart(
        state.aiChartView === "weekly"
            ? state.analytics.ai_agency_weekly
            : state.analytics.ai_agency_by_subject,
    );
    renderProgressLayersChart(state.analytics.progress_accumulation_weekly);
    renderChartInsights(state.analytics);
    renderStrategySummary(state.analytics.sequence_and_medium_summary);
}

function renderChartInsights(analytics) {
    // 1. Ventana Óptima -> hasta 3 píldoras accionables en 1 clic
    const optBar = document.getElementById("insight-optimal");
    if (optBar) {
        const candidates = (analytics.optimal_review_map || []).filter(
            (t) => t.in_optimal_window || (t.retrievability_pct !== null && t.retrievability_pct < 65),
        );
        if (candidates.length === 0) {
            optBar.classList.add("hidden");
        } else {
            const top = candidates.slice(0, 3);
            const pills = top
                .map((t) => {
                    const riskCls = t.in_optimal_window ? "" : "is-risk";
                    return `<button type="button" class="st-quick-review-pill ${riskCls}" data-quick-study-subject="${t.subject_id}" data-quick-study-topic="${t.topic_id}" title="Iniciar sesión de repaso para ${escapeHtml(t.topic_name)} (${escapeHtml(t.subject_name)})">` +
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
        const withRev = (analytics.fluency_vs_retention_by_method || []).filter(
            (i) => i.delayed_retention_rate_pct !== null && i.fluency_rate_pct !== null,
        );
        if (withRev.length === 0) {
            dumbBar.classList.add("hidden");
        } else {
            const biggestGap = [...withRev].sort(
                (a, b) => (b.fluency_rate_pct - b.delayed_retention_rate_pct) - (a.fluency_rate_pct - a.delayed_retention_rate_pct),
            )[0];
            const bestRet = [...withRev].sort(
                (a, b) => b.delayed_retention_rate_pct - a.delayed_retention_rate_pct,
            )[0];
            const parts = [];
            if (biggestGap.fluency_rate_pct - biggestGap.delayed_retention_rate_pct > 15) {
                parts.push(
                    `<span>Mayor brecha: <strong class="text-rose-600">${ACTIVITY_LABELS[biggestGap.activity] || biggestGap.activity}</strong> <span class="font-mono-num">(${biggestGap.fluency_rate_pct}% fluida → ${biggestGap.delayed_retention_rate_pct}% ret.)</span></span>`,
                );
            }
            parts.push(
                `<span>Mayor retención: <strong class="text-emerald-700">${ACTIVITY_LABELS[bestRet.activity] || bestRet.activity}</strong> <span class="font-mono-num">(${bestRet.delayed_retention_rate_pct}%)</span></span>`,
            );
            dumbBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
            dumbBar.classList.remove("hidden");
        }
    }

    // 3. Circadiano -> celda pico real del usuario
    const heatBar = document.getElementById("insight-heatmap");
    if (heatBar) {
        const cells = analytics.heatmap_time_energy || [];
        if (cells.length === 0) {
            heatBar.classList.add("hidden");
        } else {
            const sorted = [...cells].sort(
                (a, b) =>
                    b.avg_duration_minutes * Math.min(b.session_count, 5) -
                    a.avg_duration_minutes * Math.min(a.session_count, 5),
            );
            const peak = sorted[0];
            heatBar.innerHTML =
                `<span>Pico real: <strong class="text-indigo-700">${escapeHtml(peak.time_slot)} · E${peak.energy_level}</strong></span>` +
                `<span class="font-mono-num text-gray-400">(${Math.round(peak.avg_duration_minutes)}m media · ${Math.round(peak.flow_rate_pct)}% Flow · n=${peak.session_count})</span>`;
            heatBar.classList.remove("hidden");
        }
    }

    // 4. Agencia IA -> última semana vs acumulado (ipsativo)
    const aiBar = document.getElementById("insight-ai");
    if (aiBar) {
        const weeks = analytics.ai_agency_weekly || [];
        const globalBf = analytics.kpis?.brain_first_rate_pct;
        if (weeks.length === 0) {
            aiBar.classList.add("hidden");
        } else {
            const latest = weeks[weeks.length - 1];
            const latestBf = Math.round((latest.level_0_pct + latest.level_1_pct) * 10) / 10;
            const cls = latestBf >= 60 ? "text-emerald-700" : "text-amber-700";
            aiBar.innerHTML =
                `<span>Última semana (<span class="font-mono-num">${escapeHtml(latest.label)}</span>): <strong class="font-mono-num ${cls}">${latestBf}% Brain-First</strong></span>` +
                (globalBf !== null ? `<span class="font-mono-num text-gray-400">(acumulado: ${globalBf}%)</span>` : "");
            aiBar.classList.remove("hidden");
        }
    }

    // 5. Capas Semanales -> % consolidado en la última semana
    const layersBar = document.getElementById("insight-layers");
    if (layersBar) {
        const weeks = analytics.progress_accumulation_weekly || [];
        if (weeks.length === 0) {
            layersBar.classList.add("hidden");
        } else {
            const latest = weeks[weeks.length - 1];
            const totalW =
                latest.consolidado_generativo_hours +
                latest.construccion_andamiaje_hours +
                latest.pasivo_delegado_hours;
            const pct = totalW > 0 ? Math.round((latest.consolidado_generativo_hours / totalW) * 100) : 0;
            layersBar.innerHTML =
                `<span>Última semana (<span class="font-mono-num">${escapeHtml(latest.iso_week)}</span>): <strong class="font-mono-num text-emerald-700">${pct}% consolidadas</strong></span>` +
                `<span class="font-mono-num text-gray-400">(${latest.consolidado_generativo_hours.toFixed(1)}h / ${totalW.toFixed(1)}h)</span>`;
            layersBar.classList.remove("hidden");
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

// ---------------------------------------------------------------------------
// Renderizado: Tabla de Sesiones
// ---------------------------------------------------------------------------

function renderSessionsTable() {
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
            const layer = LAYER_LABELS[s.progress_layer] || { text: s.progress_layer, cls: "bg-gray-100 text-gray-700" };
            const acts = (s.activities || [])
                .map((a) => `<span class="px-1.5 py-0.5 rounded bg-gray-100 text-gray-700 text-[10px]">${ACTIVITY_LABELS[a] || a}</span>`)
                .join(" ");
            const aiCls =
                s.ai_delegation_level <= 1
                    ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                    : s.ai_delegation_level === 2
                        ? "bg-amber-50 text-amber-800 border-amber-200"
                        : "bg-rose-50 text-rose-700 border-rose-200";

            const modeBadge =
                s.timer_mode === "pomodoro_to_flow"
                    ? '<span class="ml-1 px-1 py-0.2 rounded bg-emerald-100 text-emerald-800 text-[10px] font-medium">Flow</span>'
                    : "";

            return `
                <tr class="hover:bg-gray-50/80 transition">
                    <td class="py-2 px-3 whitespace-nowrap">
                        <div class="font-mono-num font-medium text-gray-900">${escapeHtml(s.session_date)}</div>
                        <div class="font-mono-num text-[10px] text-gray-400">${s.start_time.slice(0, 5)}–${s.end_time.slice(0, 5)} · ${escapeHtml(s.time_slot)}</div>
                    </td>
                    <td class="py-2 px-3">
                        <div class="flex items-center gap-1.5">
                            <span class="w-2 h-2 rounded-full shrink-0" style="background:${escapeHtml(s.subject_color || "#4f46e5")}"></span>
                            <span class="font-medium text-gray-900">${escapeHtml(s.subject_name || "")}</span>
                        </div>
                        <div class="text-[11px] text-gray-500 pl-3.5">${escapeHtml(s.topic_name || "Sin tema específico")}</div>
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap">
                        <span class="font-mono-num font-semibold text-gray-900">${s.duration_minutes}m</span>${modeBadge}
                        <div class="text-[10px] text-gray-400 font-mono-num">E${s.energy_level} · ${s.interruptions_count} int</div>
                    </td>
                    <td class="py-2 px-3">
                        <div class="flex flex-wrap gap-1">${acts}</div>
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap">
                        <span class="font-mono-num text-[10px] font-medium px-1.5 py-0.5 rounded border ${aiCls}">IA Nv.${s.ai_delegation_level}</span>
                        <div class="text-[10px] text-gray-500 mt-0.5">${MEDIUM_LABELS[s.medium] || s.medium}</div>
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap">
                        <span class="text-[10px] font-medium px-1.5 py-0.5 rounded border ${layer.cls}">${layer.text}</span>
                        <div class="text-[10px] text-gray-400 mt-0.5">${SEQUENCE_LABELS[s.daily_sequence_type] || s.daily_sequence_type}</div>
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap text-right font-mono-num">
                        <span class="text-indigo-700 font-medium">+${s.avatar_xp_earned}</span>
                        <span class="text-gray-300">/</span>
                        <span class="text-emerald-700 font-semibold">+${s.mastery_xp_earned}</span>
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

// ---------------------------------------------------------------------------
// Renderizado: Catálogo de Materias y Temas (Jerarquía 3 Niveles)
// ---------------------------------------------------------------------------

function renderCatalog() {
    const container = document.getElementById("catalog-container");
    if (!container) return;

    if (state.subjects.length === 0) {
        container.innerHTML =
            '<div class="st-card p-8 text-center space-y-2">' +
                '<p class="text-sm font-medium text-gray-700">Aún no tienes materias ni proyectos registrados.</p>' +
                '<p class="text-xs text-gray-400">Crea tu primera materia para empezar a registrar sesiones.</p>' +
            "</div>";
        return;
    }

    const topicNameById = new Map(state.topics.map((t) => [t.id, t.name]));
    const sections = [];

    for (const ctx of CONTEXT_ORDER) {
        const subjectsInCtx = state.subjects.filter((s) => s.context === ctx);
        if (subjectsInCtx.length === 0) continue;

        const cards = subjectsInCtx
            .map((subj) => {
                const subjTopics = getTopicsForSubject(subj.id);
                const bfText = subj.brain_first_rate_pct !== null ? `${subj.brain_first_rate_pct}% BF` : "— BF";
                const topicRows =
                    subjTopics.length === 0
                        ? '<div class="px-3.5 py-3 text-xs text-gray-400">Sin temas creados en esta materia.</div>'
                        : subjTopics
                              .map((t) => {
                                  const parentTag =
                                      t.parent_topic_id && topicNameById.has(t.parent_topic_id)
                                          ? `<span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">← ${escapeHtml(topicNameById.get(t.parent_topic_id))}</span>`
                                          : "";
                                  const aliasTag =
                                      t.merged_aliases && t.merged_aliases.length > 0
                                          ? `<span class="text-[10px] px-1.5 py-0.5 rounded bg-amber-50 text-amber-700 border border-amber-200" title="Alias fusionados: ${escapeHtml(t.merged_aliases.join(", "))}">+${t.merged_aliases.length} alias</span>`
                                          : "";
                                  const optBadge = t.in_optimal_window
                                      ? '<span class="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">Ventana Óptima</span>'
                                      : "";
                                  const rText = t.retrievability_pct !== null ? `R ${t.retrievability_pct}%` : "Nuevo";
                                  const canMerge = subjTopics.length >= 2;

                                  return `
                                    <div class="px-3.5 py-2 flex flex-wrap items-center justify-between gap-2 border-t border-gray-100 hover:bg-gray-50/70">
                                        <div class="flex flex-wrap items-center gap-1.5 min-w-0">
                                            <span class="text-xs font-medium text-gray-900">${escapeHtml(t.name)}</span>
                                            <span class="tier-badge tier-${escapeHtml(t.mastery_tier)}">${escapeHtml(t.mastery_tier.replace("_", " "))}</span>
                                            ${optBadge}
                                            ${parentTag}
                                            ${aliasTag}
                                        </div>
                                        <div class="flex items-center gap-3 text-[11px]">
                                            <span class="font-mono-num text-gray-500" title="Estabilidad S / Accesibilidad R / Maestría XP">
                                                S ${t.estimated_stability_days}d · ${rText} · ${t.mastery_xp} XP
                                            </span>
                                            <div class="flex items-center gap-2">
                                                <button type="button" class="text-indigo-600 hover:text-indigo-900 font-medium" data-edit-topic="${t.id}">Editar</button>
                                                ${canMerge ? `<button type="button" class="text-amber-700 hover:text-amber-900 font-medium" data-merge-topic="${t.id}">Fusionar</button>` : ""}
                                                <button type="button" class="text-rose-600 hover:text-rose-900 font-medium" data-delete-topic="${t.id}">Eliminar</button>
                                            </div>
                                        </div>
                                    </div>
                                `;
                              })
                              .join("");

                return `
                    <div class="st-card overflow-hidden">
                        <div class="px-3.5 py-2.5 bg-gray-50/70 border-b border-gray-200/80 flex flex-wrap items-center justify-between gap-2">
                            <div class="flex items-center gap-2">
                                <span class="w-3 h-3 rounded-full shrink-0" style="background:${escapeHtml(subj.color)}"></span>
                                <h4 class="text-sm font-semibold text-gray-900">${escapeHtml(subj.name)}</h4>
                                <span class="font-mono-num text-[11px] text-gray-500">Meta ${subj.weekly_goal_hours}h/sem</span>
                            </div>
                            <div class="flex flex-wrap items-center gap-3 text-xs">
                                <span class="font-mono-num text-[11px] text-gray-600">
                                    <strong>${subj.consolidated_hours.toFixed(1)}h</strong> / ${subj.total_hours.toFixed(1)}h · ${bfText} · ${subj.session_count} ses.
                                </span>
                                <div class="flex items-center gap-2">
                                    <button type="button" class="px-2 py-0.5 rounded bg-white border border-gray-200 text-[11px] font-medium text-gray-700 hover:bg-gray-50" data-add-topic-for="${subj.id}">+ Tema</button>
                                    <button type="button" class="text-indigo-600 hover:text-indigo-900 text-[11px] font-medium" data-edit-subject="${subj.id}">Editar</button>
                                    <button type="button" class="text-rose-600 hover:text-rose-900 text-[11px] font-medium" data-delete-subject="${subj.id}">Eliminar</button>
                                </div>
                            </div>
                        </div>
                        <div>${topicRows}</div>
                    </div>
                `;
            })
            .join("");

        sections.push(`
            <div class="space-y-2">
                <div class="flex items-center gap-2">
                    <span class="text-[11px] font-semibold uppercase tracking-wider text-gray-500">${escapeHtml(ctx)}</span>
                    <span class="font-mono-num text-[10px] px-1.5 py-0.5 rounded bg-gray-200/70 text-gray-600">${subjectsInCtx.length}</span>
                </div>
                <div class="grid grid-cols-1 xl:grid-cols-2 gap-3">${cards}</div>
            </div>
        `);
    }

    container.innerHTML = sections.join("");
}

// ---------------------------------------------------------------------------
// Modal Pre-sesión (con micro-chequeo condicional de 30 s)
// ---------------------------------------------------------------------------

async function openPreSessionModal(prefill = {}) {
    if (state.subjects.length === 0) {
        showToast("Primero crea al menos una materia o proyecto.", "info");
        openSubjectModal();
        return;
    }

    const subjSelect = document.getElementById("pre-subject");
    subjSelect.innerHTML = state.subjects
        .map((s) => `<option value="${s.id}">${escapeHtml(s.name)} (${escapeHtml(s.context)})</option>`)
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

async function updatePreTopicOptions(preferredTopicId = null) {
    const subjId = Number(document.getElementById("pre-subject").value);
    const subj = getSubjectById(subjId);
    const requiresTopic = subj && CONTEXTS_REQUIRING_TOPIC.has(subj.context);
    document.getElementById("pre-topic-req")?.classList.toggle("hidden", !requiresTopic);

    const topics = getTopicsForSubject(subjId);
    const topicSelect = document.getElementById("pre-topic");
    const placeholder = requiresTopic ? "Selecciona un tema..." : "Sin tema específico (opcional)";
    topicSelect.innerHTML = [`<option value="">${placeholder}</option>`]
        .concat(topics.map((t) => `<option value="${t.id}">${escapeHtml(t.name)}</option>`))
        .join("");

    if (preferredTopicId && topics.some((t) => t.id === Number(preferredTopicId))) {
        topicSelect.value = String(preferredTopicId);
    } else if (requiresTopic && topics.length > 0) {
        topicSelect.value = String(topics[0].id);
    }

    await checkPreRecallStatus();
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

// ---------------------------------------------------------------------------
// Modal Post-sesión (< 15 s) + Preview en vivo
// ---------------------------------------------------------------------------

function populateSessionSubjectSelect(selectedSubjectId = null) {
    const select = document.getElementById("sess-subject");
    select.innerHTML = state.subjects
        .map((s) => `<option value="${s.id}">${escapeHtml(s.name)} (${escapeHtml(s.context)})</option>`)
        .join("");
    if (selectedSubjectId) {
        select.value = String(selectedSubjectId);
    }
}

function populateSessionTopicSelect(subjectId, selectedTopicId = null) {
    const subj = getSubjectById(subjectId);
    const requiresTopic = subj && CONTEXTS_REQUIRING_TOPIC.has(subj.context);
    document.getElementById("sess-topic-req")?.classList.toggle("hidden", !requiresTopic);

    const topics = getTopicsForSubject(subjectId);
    const select = document.getElementById("sess-topic");
    const placeholder = requiresTopic ? "Selecciona un tema (obligatorio)..." : "Sin tema específico";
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

function renderAppliedTopicChips(excludeTopicId) {
    const container = document.getElementById("sess-applied-chips");
    if (!container) return;

    state.sessionForm.applied_topic_ids = state.sessionForm.applied_topic_ids.filter(
        (id) => id !== excludeTopicId,
    );
    const selectedSet = new Set(state.sessionForm.applied_topic_ids);
    const candidates = state.topics.filter((t) => t.id !== excludeTopicId);

    if (candidates.length === 0) {
        container.innerHTML =
            '<span class="text-[11px] text-gray-400">Aún no hay otros temas creados para enlazar.</span>';
    } else {
        container.innerHTML = candidates
            .map((t) => {
                const selected = selectedSet.has(t.id);
                const label = `${t.subject_name ? `${t.subject_name} · ` : ""}${t.name}`;
                return `<button type="button" class="st-chip text-[11px] ${selected ? "is-selected-emerald" : ""}" data-applied-topic="${t.id}">${escapeHtml(label)}</button>`;
            })
            .join("");
    }

    syncOptionalDetailsBadge();
}

function syncOptionalDetailsBadge() {
    const count = state.sessionForm.applied_topic_ids.length;
    const hasNotes = Boolean(document.getElementById("sess-notes")?.value.trim());
    const countEl = document.getElementById("sess-applied-count");
    if (countEl) {
        countEl.textContent = `${count} ${count === 1 ? "enlazado" : "enlazados"}`;
    }
    const badgeEl = document.getElementById("sess-optional-badge");
    if (badgeEl) {
        const parts = [];
        if (count > 0) parts.push(`${count} transf.`);
        if (hasNotes) parts.push("notas");
        badgeEl.textContent = parts.join(" · ");
    }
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
            await updatePreTopicOptions();
            document.getElementById("pre-topic").value = String(created.id);
            await checkPreRecallStatus();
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

function syncSessionChipStyles() {
    // Actividades (1–2)
    document.querySelectorAll("#sess-activities-group [data-activity]").forEach((btn) => {
        btn.classList.toggle("is-selected", state.sessionForm.activities.includes(btn.dataset.activity));
    });
    const hint = document.getElementById("sess-activities-hint");
    if (hint) hint.textContent = `${state.sessionForm.activities.length} / 2`;

    // Soporte
    document.querySelectorAll("#sess-medium-group [data-medium]").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.dataset.medium === state.sessionForm.medium);
    });

    // IA 0-3 con codificación semántica
    document.querySelectorAll("#sess-ai-group [data-ai]").forEach((btn) => {
        const level = Number(btn.dataset.ai);
        const active = level === state.sessionForm.ai_delegation_level;
        btn.classList.remove("is-selected", "is-selected-emerald", "is-selected-amber", "is-selected-rose");
        if (active) {
            if (level <= 1) btn.classList.add("is-selected-emerald");
            else if (level === 2) btn.classList.add("is-selected-amber");
            else btn.classList.add("is-selected-rose");
        }
    });

    // Esfuerzo percibido
    document.querySelectorAll("#sess-effort-group [data-effort]").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.dataset.effort === state.sessionForm.perceived_effort);
    });
}

function openSessionModal(prefill = {}) {
    if (state.subjects.length === 0) {
        showToast("Primero crea una materia o proyecto.", "info");
        openSubjectModal();
        return;
    }

    const isEdit = Boolean(prefill.id);
    document.getElementById("session-modal-title").textContent = isEdit
        ? "Editar Sesión de Estudio"
        : "Registrar Sesión de Estudio";
    document.getElementById("btn-save-session").textContent = isEdit
        ? "Guardar Cambios"
        : "Guardar Sesión";
    document.getElementById("sess-id").value = prefill.id || "";

    const subjectId = prefill.subject_id || state.subjects[0].id;
    populateSessionSubjectSelect(subjectId);
    populateSessionTopicSelect(subjectId, prefill.topic_id || null);

    document.getElementById("sess-date").value = prefill.session_date || todayLocalISO();
    document.getElementById("sess-start").value = prefill.start_time || timeNowMinus(30);
    document.getElementById("sess-end").value = prefill.end_time || timeNowMinus(0);
    document.getElementById("sess-energy").value = String(prefill.energy_level || 4);
    document.getElementById("sess-timer-mode").value = prefill.timer_mode || "pomodoro";
    document.getElementById("sess-breaks").value = String(prefill.breaks_taken ?? 0);
    document.getElementById("sess-interruptions").value = String(prefill.interruptions_count ?? 0);
    document.getElementById("sess-recall").value = prefill.delayed_recall_check || "";
    document.getElementById("sess-notes").value = prefill.notes || "";

    state.sessionForm = {
        activities: Array.isArray(prefill.activities) && prefill.activities.length > 0
            ? [...prefill.activities]
            : ["recuperacion_activa"],
        medium: prefill.medium || "paper_and_screen",
        ai_delegation_level: prefill.ai_delegation_level ?? 0,
        perceived_effort: prefill.perceived_effort || "retadora",
        applied_topic_ids: Array.isArray(prefill.applied_topic_ids)
            ? prefill.applied_topic_ids.map(Number)
            : [],
    };

    renderAppliedTopicChips(Number(document.getElementById("sess-topic").value) || null);
    syncSessionChipStyles();

    // Divulgación progresiva: al venir del temporizador ocultamos campos ya prellenados
    const fromTimer = Boolean(prefill.fromTimer);
    const summaryBar = document.getElementById("sess-timer-summary");
    const detailsBlock = document.getElementById("sess-details-block");
    const toggleBtn = document.getElementById("btn-toggle-sess-details");

    if (fromTimer) {
        const subj = getSubjectById(subjectId);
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
            modeLabel,
            `E${prefill.energy_level || 4}`,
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
        optDetails.open =
            state.sessionForm.applied_topic_ids.length > 0 || Boolean(prefill.notes);
    }
    document.getElementById("sess-quick-topic-row")?.classList.add("hidden");

    openModal("modal-session");
    scheduleSessionPreview();
}

function collectSessionFormPayload() {
    const subjectId = Number(document.getElementById("sess-subject").value);
    const rawTopic = document.getElementById("sess-topic").value;
    const topicId = rawTopic ? Number(rawTopic) : null;
    const rawRecall = document.getElementById("sess-recall").value;
    const appliedIds = [...state.sessionForm.applied_topic_ids];

    return {
        subject_id: subjectId,
        topic_id: topicId,
        session_date: document.getElementById("sess-date").value,
        start_time: document.getElementById("sess-start").value,
        end_time: document.getElementById("sess-end").value,
        timer_mode: document.getElementById("sess-timer-mode").value,
        breaks_taken: Math.max(0, Number(document.getElementById("sess-breaks").value || 0)),
        interruptions_count: Math.max(
            0,
            Number(document.getElementById("sess-interruptions").value || 0),
        ),
        energy_level: Number(document.getElementById("sess-energy").value),
        delayed_recall_check: rawRecall || null,
        activities: [...state.sessionForm.activities],
        medium: state.sessionForm.medium,
        ai_delegation_level: state.sessionForm.ai_delegation_level,
        perceived_effort: state.sessionForm.perceived_effort,
        applied_topic_ids: appliedIds,
        notes: document.getElementById("sess-notes").value.trim() || null,
    };
}

function scheduleSessionPreview() {
    window.clearTimeout(previewDebounceId);
    previewDebounceId = window.setTimeout(runSessionPreview, 250);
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

    try {
        const res = await api.previewSession({
            subject_id: payload.subject_id,
            topic_id: payload.topic_id,
            session_date: payload.session_date,
            start_time: payload.start_time,
            end_time: payload.end_time,
            timer_mode: payload.timer_mode,
            delayed_recall_check: payload.delayed_recall_check,
            activities: payload.activities,
            medium: payload.medium,
            ai_delegation_level: payload.ai_delegation_level,
            perceived_effort: payload.perceived_effort,
            applied_topic_ids: payload.applied_topic_ids,
        });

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
        document.getElementById("prev-avatar-xp").textContent = `+${res.avatar_xp_earned}`;
        document.getElementById("prev-mastery-xp").textContent = `+${res.mastery_xp_earned}`;
    } catch {
        document.getElementById("prev-duration").textContent = "—";
    }
}

// ---------------------------------------------------------------------------
// Modales de Materia, Tema y Fusión
// ---------------------------------------------------------------------------

function openSubjectModal(subject = null) {
    document.getElementById("subject-modal-title").textContent = subject
        ? "Editar Materia / Proyecto"
        : "Nueva Materia / Proyecto";
    document.getElementById("subj-id").value = subject ? subject.id : "";
    document.getElementById("subj-name").value = subject ? subject.name : "";
    document.getElementById("subj-context").value = subject ? subject.context : "Escuela";
    document.getElementById("subj-goal").value = subject ? subject.weekly_goal_hours : 4;
    const color = subject ? subject.color : "#4f46e5";
    document.getElementById("subj-color").value = color;
    document.getElementById("subj-color-picker").value = color;
    openModal("modal-subject");
}

function populateTopicParentOptions(subjectId, excludeTopicId = null, selectedParentId = null) {
    const topics = getTopicsForSubject(subjectId).filter((t) => t.id !== excludeTopicId);
    const select = document.getElementById("topic-parent");
    select.innerHTML = ['<option value="">Ninguno (tema raíz)</option>']
        .concat(topics.map((t) => `<option value="${t.id}">${escapeHtml(t.name)}</option>`))
        .join("");
    select.value = selectedParentId ? String(selectedParentId) : "";
}

function openTopicModal({ topic = null, defaultSubjectId = null } = {}) {
    if (state.subjects.length === 0) {
        showToast("Primero crea una materia para asociar el tema.", "info");
        openSubjectModal();
        return;
    }

    document.getElementById("topic-modal-title").textContent = topic
        ? "Editar Tema / Hito"
        : "Nuevo Tema / Hito";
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

    openModal("modal-topic");
}

function openMergeModal(targetTopicId) {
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

// ---------------------------------------------------------------------------
// Eventos globales y handlers de formularios
// ---------------------------------------------------------------------------

function switchTab(tabName) {
    state.activeTab = tabName;
    document.querySelectorAll("[data-tab]").forEach((btn) => {
        const active = btn.dataset.tab === tabName;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-selected", String(active));
    });

    document.getElementById("view-dashboard")?.classList.toggle("hidden", tabName !== "dashboard");
    document.getElementById("view-sessions")?.classList.toggle("hidden", tabName !== "sessions");
    document.getElementById("view-catalog")?.classList.toggle("hidden", tabName !== "catalog");

    if (tabName === "dashboard") {
        renderDashboard();
    }
}

function bindEvents() {
    // Pestañas
    document.querySelectorAll("[data-tab]").forEach((btn) => {
        btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    // Guías "?" de interpretación en cada gráfica del Dashboard
    document.querySelectorAll("[data-toggle-guide]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const target = document.getElementById(btn.dataset.toggleGuide);
            if (!target) return;
            const isNowHidden = target.classList.toggle("hidden");
            btn.classList.toggle("is-open", !isNowHidden);
        });
    });

    // Acción en 1 clic desde las píldoras de "Repasar hoy"
    document.getElementById("insight-optimal")?.addEventListener("click", (e) => {
        const pill = e.target.closest("[data-quick-study-topic]");
        if (!pill) return;
        openPreSessionModal({
            subjectId: Number(pill.dataset.quickStudySubject),
            topicId: Number(pill.dataset.quickStudyTopic),
        });
    });

    // Cerrar modales por botón, backdrop o Escape
    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
        btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
    });
    document.querySelectorAll(".st-modal-backdrop").forEach((backdrop) => {
        backdrop.addEventListener("click", (e) => {
            if (e.target === backdrop) closeModal(backdrop.id);
        });
    });
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            document.querySelectorAll(".st-modal-backdrop:not(.hidden)").forEach((m) => closeModal(m.id));
        }
    });

    // Filtros globales
    document.getElementById("filter-context")?.addEventListener("change", (e) => {
        state.filters.context = e.target.value;
        populateGlobalSubjectFilter();
        refreshFilteredViews();
    });
    document.getElementById("filter-subject")?.addEventListener("change", (e) => {
        state.filters.subject_id = e.target.value;
        refreshFilteredViews();
    });
    document.getElementById("filter-date-from")?.addEventListener("change", (e) => {
        state.filters.date_from = e.target.value;
        refreshFilteredViews();
    });
    document.getElementById("filter-date-to")?.addEventListener("change", (e) => {
        state.filters.date_to = e.target.value;
        refreshFilteredViews();
    });
    document.getElementById("btn-clear-filters")?.addEventListener("click", () => {
        state.filters = { context: "", subject_id: "", date_from: "", date_to: "" };
        document.getElementById("filter-context").value = "";
        document.getElementById("filter-date-from").value = "";
        document.getElementById("filter-date-to").value = "";
        populateGlobalSubjectFilter();
        refreshFilteredViews();
    });

    // Toggle Gráfica IA (Materia vs Semanal)
    const btnAiSubj = document.getElementById("ai-view-subject");
    const btnAiWeek = document.getElementById("ai-view-weekly");
    const setAiView = (mode) => {
        state.aiChartView = mode;
        btnAiSubj.className = `px-2 py-0.5 rounded font-medium ${mode === "subject" ? "bg-white text-gray-900 shadow-2xs" : "text-gray-500 hover:text-gray-900"}`;
        btnAiWeek.className = `px-2 py-0.5 rounded font-medium ${mode === "weekly" ? "bg-white text-gray-900 shadow-2xs" : "text-gray-500 hover:text-gray-900"}`;
        if (state.analytics) {
            renderAiAgencyChart(
                mode === "weekly" ? state.analytics.ai_agency_weekly : state.analytics.ai_agency_by_subject,
            );
        }
    };
    btnAiSubj?.addEventListener("click", () => setAiView("subject"));
    btnAiWeek?.addEventListener("click", () => setAiView("weekly"));

    // Filtros secundarios de Sesiones + CSV
    document.getElementById("sessions-search")?.addEventListener("input", (e) => {
        state.sessionFilters.search = e.target.value;
        window.clearTimeout(searchDebounceId);
        searchDebounceId = window.setTimeout(refreshFilteredViews, 250);
    });
    document.getElementById("sessions-filter-ai")?.addEventListener("change", (e) => {
        state.sessionFilters.ai_delegation_level = e.target.value;
        refreshFilteredViews();
    });
    document.getElementById("sessions-filter-medium")?.addEventListener("change", (e) => {
        state.sessionFilters.medium = e.target.value;
        refreshFilteredViews();
    });
    document.getElementById("sessions-filter-layer")?.addEventListener("change", (e) => {
        state.sessionFilters.progress_layer = e.target.value;
        refreshFilteredViews();
    });
    document.getElementById("btn-export-csv")?.addEventListener("click", () => {
        const url = api.getSessionsCsvUrl(activeSessionFilters());
        window.location.href = url;
    });

    // Botones principales de creación
    document.getElementById("btn-open-session-flow")?.addEventListener("click", () => openSessionModal());
    document.getElementById("btn-new-subject")?.addEventListener("click", () => openSubjectModal());
    document.getElementById("btn-new-topic")?.addEventListener("click", () => openTopicModal());

    // Creación rápida de tema en línea (Pre-sesión y Post-sesión)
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

    // Toggle de detalles prellenados cuando se viene del temporizador
    document.getElementById("btn-toggle-sess-details")?.addEventListener("click", () => {
        const block = document.getElementById("sess-details-block");
        const btn = document.getElementById("btn-toggle-sess-details");
        const isHidden = block?.classList.toggle("hidden");
        if (btn) btn.textContent = isHidden ? "Editar horario y datos" : "Ocultar detalles";
    });

    // Pre-sesión eventos
    document.getElementById("pre-subject")?.addEventListener("change", () => updatePreTopicOptions());
    document.getElementById("pre-topic")?.addEventListener("change", checkPreRecallStatus);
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
        if (subj && CONTEXTS_REQUIRING_TOPIC.has(subj.context) && !topicId) {
            showToast(`Selecciona un tema para la materia de ${subj.context}.`, "error");
            return;
        }
        const topic = state.topics.find((t) => t.id === topicId);
        const focusLabel = topic ? `${subj.name} · ${topic.name}` : subj.name;
        timer.startWithContext({
            subject_id: subjectId,
            topic_id: topicId,
            focusLabel,
            energy_level: state.preSession.energy,
            delayed_recall_check: state.preSession.recall,
        });
        closeModal("modal-presession");
        showToast("Temporizador iniciado. ¡Buen estudio!", "success");
    });

    // Post-sesión eventos e interactividad de chips
    document.getElementById("sess-subject")?.addEventListener("change", (e) => {
        populateSessionTopicSelect(Number(e.target.value));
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
        "sess-recall",
    ].forEach((id) => {
        document.getElementById(id)?.addEventListener("change", scheduleSessionPreview);
    });

    document.getElementById("sess-applied-chips")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-applied-topic]");
        if (!btn) return;
        const tid = Number(btn.dataset.appliedTopic);
        const idx = state.sessionForm.applied_topic_ids.indexOf(tid);
        if (idx >= 0) {
            state.sessionForm.applied_topic_ids.splice(idx, 1);
        } else {
            state.sessionForm.applied_topic_ids.push(tid);
        }
        renderAppliedTopicChips(Number(document.getElementById("sess-topic").value) || null);
        scheduleSessionPreview();
    });

    document.getElementById("sess-notes")?.addEventListener("input", syncOptionalDetailsBadge);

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
        syncSessionChipStyles();
        scheduleSessionPreview();
    });

    document.getElementById("sess-effort-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-effort]");
        if (!btn) return;
        state.sessionForm.perceived_effort = btn.dataset.effort;
        syncSessionChipStyles();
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
                showToast(
                    `Sesión guardada (+${created.avatar_xp_earned} Avatar XP · +${created.mastery_xp_earned} Maestría XP).`,
                    "success",
                );
            }
            closeModal("modal-session");
            await loadAllData();
        } catch (err) {
            showToast(err.message || "No se pudo guardar la sesión.", "error");
        }
    });

    // Acciones en tabla de sesiones (delegación)
    document.getElementById("sessions-table-body")?.addEventListener("click", async (e) => {
        const editBtn = e.target.closest("[data-edit-session]");
        if (editBtn) {
            const sess = state.sessions.find((s) => s.id === Number(editBtn.dataset.editSession));
            if (sess) {
                openSessionModal({
                    ...sess,
                    start_time: sess.start_time.slice(0, 5),
                    end_time: sess.end_time.slice(0, 5),
                    applied_topic_ids: (sess.applied_topics || []).map((t) => t.id),
                });
            }
            return;
        }
        const delBtn = e.target.closest("[data-delete-session]");
        if (delBtn) {
            if (!window.confirm("¿Eliminar esta sesión de estudio?")) return;
            try {
                await api.deleteSession(Number(delBtn.dataset.deleteSession));
                showToast("Sesión eliminada.", "success");
                await loadAllData();
            } catch (err) {
                showToast(err.message || "Error al eliminar sesión.", "error");
            }
        }
    });

    // Acciones en Catálogo (delegación)
    document.getElementById("catalog-container")?.addEventListener("click", async (e) => {
        const addTopicBtn = e.target.closest("[data-add-topic-for]");
        if (addTopicBtn) {
            openTopicModal({ defaultSubjectId: Number(addTopicBtn.dataset.addTopicFor) });
            return;
        }
        const editSubjBtn = e.target.closest("[data-edit-subject]");
        if (editSubjBtn) {
            const subj = getSubjectById(Number(editSubjBtn.dataset.editSubject));
            if (subj) openSubjectModal(subj);
            return;
        }
        const delSubjBtn = e.target.closest("[data-delete-subject]");
        if (delSubjBtn) {
            if (!window.confirm("¿Eliminar esta materia junto con todos sus temas y sesiones?")) return;
            try {
                await api.deleteSubject(Number(delSubjBtn.dataset.deleteSubject));
                showToast("Materia eliminada.", "success");
                await loadAllData();
            } catch (err) {
                showToast(err.message || "Error al eliminar materia.", "error");
            }
            return;
        }
        const editTopicBtn = e.target.closest("[data-edit-topic]");
        if (editTopicBtn) {
            const topic = state.topics.find((t) => t.id === Number(editTopicBtn.dataset.editTopic));
            if (topic) openTopicModal({ topic });
            return;
        }
        const mergeBtn = e.target.closest("[data-merge-topic]");
        if (mergeBtn) {
            openMergeModal(Number(mergeBtn.dataset.mergeTopic));
            return;
        }
        const delTopicBtn = e.target.closest("[data-delete-topic]");
        if (delTopicBtn) {
            if (!window.confirm("¿Eliminar este tema? Tus sesiones conservarán su historial.")) return;
            try {
                await api.deleteTopic(Number(delTopicBtn.dataset.deleteTopic));
                showToast("Tema eliminado.", "success");
                await loadAllData();
            } catch (err) {
                showToast(err.message || "Error al eliminar tema.", "error");
            }
        }
    });

    // Formulario Materia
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
            weekly_goal_hours: Number(document.getElementById("subj-goal").value),
            color: document.getElementById("subj-color").value.trim(),
        };
        try {
            if (id) {
                await api.updateSubject(Number(id), payload);
                showToast("Materia actualizada.", "success");
            } else {
                await api.createSubject(payload);
                showToast("Materia creada.", "success");
            }
            closeModal("modal-subject");
            await loadAllData();
        } catch (err) {
            showToast(err.message || "Error al guardar materia.", "error");
        }
    });

    // Formulario Tema
    document.getElementById("topic-subject")?.addEventListener("change", (e) => {
        const topicId = Number(document.getElementById("topic-id").value) || null;
        populateTopicParentOptions(Number(e.target.value), topicId, null);
    });

    document.getElementById("form-topic")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const id = document.getElementById("topic-id").value;
        const rawParent = document.getElementById("topic-parent").value;
        const rawExam = document.getElementById("topic-exam-date").value;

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
                    subject_id: Number(document.getElementById("topic-subject").value),
                    name: document.getElementById("topic-name").value.trim(),
                    parent_topic_id: rawParent ? Number(rawParent) : null,
                    target_exam_date: rawExam || null,
                });
                showToast("Tema creado.", "success");
            }
            closeModal("modal-topic");
            await loadAllData();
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
            await loadAllData();
        } catch (err) {
            showToast(err.message || "No se pudo fusionar los temas.", "error");
        }
    });
}

// ---------------------------------------------------------------------------
// Inicialización
// ---------------------------------------------------------------------------

async function init() {
    timer = new DualStudyTimer({
        onToast: showToast,
        onRequestStart() {
            openPreSessionModal();
        },
        onFinish(summary) {
            const pre = summary.preSession || {};
            openSessionModal({
                fromTimer: true,
                subject_id: pre.subject_id || null,
                topic_id: pre.topic_id || null,
                energy_level: pre.energy_level || 4,
                delayed_recall_check: pre.delayed_recall_check || null,
                session_date: summary.sessionDate,
                start_time: summary.startTime,
                end_time: summary.endTime,
                timer_mode: summary.timerMode,
                breaks_taken: summary.breaksTaken,
                interruptions_count: summary.interruptionsCount,
            });
        },
    });

    bindEvents();

    try {
        const health = await api.getHealth();
        const pill = document.getElementById("app-version-pill");
        if (pill && health?.version) {
            pill.textContent = `v${health.version}`;
        }
    } catch {
        // Silencioso: loadAllData reportará si el backend no responde
    }

    await loadAllData();
}

document.addEventListener("DOMContentLoaded", init);
