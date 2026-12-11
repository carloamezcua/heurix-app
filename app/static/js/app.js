/**
 * Orquestador principal del frontend de Heurix (Estudio + Trabajo intelectual).
 * Conecta api.js, timer.js y charts.js con los flujos CRUD,
 * micro-chequeo condicional, captura adaptativa (< 15 s) y vistas tabuladas.
 */

import { api } from "./api.js?v=1.1.0";
import {
    renderAiAgencyChart,
    renderDumbbellChart,
    renderHeatmap,
    renderOptimalReviewMap,
    renderProgressLayersChart,
    renderWorkFragmentationChart,
    renderWorkSaturationChart,
} from "./charts.js?v=1.1.0";
import { DualStudyTimer } from "./timer.js?v=1.1.0";

const CONTEXTS_REQUIRING_TOPIC = new Set(["Escuela", "Certificación"]);
const CONTEXT_ORDER = ["Escuela", "Certificación", "Proyecto Personal", "Trabajo", "Interés Libre"];

const STUDY_ACTIVITY_CATALOG = [
    { value: "recuperacion_activa", label: "Recuperación activa" },
    { value: "generativa_elaborativa", label: "Generativa / Feynman" },
    { value: "ejemplos_resueltos", label: "Ejemplos resueltos" },
    { value: "ejecucion_construccion", label: "Ejecución / Construcción" },
    { value: "pasiva", label: "Pasiva (leer / ver video)" },
];

const WORK_ACTIVITY_CATALOG = [
    { value: "diseno_planeacion", label: "Diseño / Planeación" },
    { value: "programacion", label: "Programación" },
    { value: "depuracion_bugfix", label: "Depuración / Bugfix" },
    { value: "pruebas_revision", label: "Pruebas / Revisión" },
    { value: "investigacion", label: "Investigación" },
    { value: "documentacion", label: "Documentación" },
    { value: "gestion_otros", label: "Gestión / Otros" },
];

const ACTIVITY_LABELS = {
    recuperacion_activa: "Recuperación",
    generativa_elaborativa: "Generativa",
    ejemplos_resueltos: "Ejemplos",
    ejecucion_construccion: "Ejecución",
    pasiva: "Pasiva",
    diseno_planeacion: "Diseño / Planeación",
    programacion: "Programación",
    depuracion_bugfix: "Depuración / Bugfix",
    pruebas_revision: "Pruebas / Revisión",
    investigacion: "Investigación",
    documentacion: "Documentación",
    gestion_otros: "Gestión / Otros",
};

const WORK_BLOCK_LABELS = {
    profundo: "Bloque profundo",
    fragmentado: "Bloque fragmentado",
    superficial: "Bloque superficial",
};

const AI_LEVEL_CONFIG = {
    study: [
        { level: 0, text: "Nv. 0 Sin IA", title: "Trabajo autónomo sin IA" },
        { level: 1, text: "Nv. 1 Pistas", title: "Brain-First: intento propio + pistas/verificación" },
        { level: 2, text: "Nv. 2 Guía", title: "Explicación y andamiaje guiado" },
        { level: 3, text: "Nv. 3 Directa", title: "Respuesta directa / delegación total" },
    ],
    work: [
        { level: 0, text: "Nv. 0 Sin IA", title: "Brain-First: diseño, código o depuración manual" },
        { level: 1, text: "Nv. 1 Puntual", title: "Consultas puntuales o autocompletado acotado" },
        { level: 2, text: "Nv. 2 Verificado", title: "Agente/copiloto con revisión activa, pruebas y comprensión" },
        { level: 3, text: "Nv. 3 Opaca", title: "Cambios aceptados rápido sin revisión/comprensión profunda (Honestidad Protegida)" },
    ],
};

const LAYER_LABELS = {
    consolidado_generativo: { text: "Consolidado", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
    construccion_andamiaje: { text: "Andamiaje", cls: "bg-amber-50 text-amber-800 border-amber-200" },
    pasivo_delegado: { text: "Pasivo / Nv.3", cls: "bg-rose-50 text-rose-700 border-rose-200" },
    trabajo_profundo: { text: "Trabajo profundo", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
    trabajo_fragmentado: { text: "Fragmentado", cls: "bg-amber-50 text-amber-800 border-amber-200" },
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
    tags: [],
    analytics: null,
    filters: {
        tracking_mode: "",
        context: "",
        subject_id: "",
        tag: "",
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
    subjectForm: {
        tracking_mode: "study",
    },
    sessionForm: {
        tracking_mode: "study",
        work_block_type: "profundo",
        workBlockTouched: false,
        post_energy_level: null,
        activities: ["recuperacion_activa"],
        medium: "paper_and_screen",
        ai_delegation_level: 0,
        perceived_effort: "retadora",
        applied_topic_ids: [],
        tags: [],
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

function getSubjectTrackingMode(subject) {
    return subject?.tracking_mode === "work" ? "work" : "study";
}

function subjectRequiresTopic(subject) {
    return Boolean(
        subject &&
        getSubjectTrackingMode(subject) === "study" &&
        CONTEXTS_REQUIRING_TOPIC.has(subject.context),
    );
}

function suggestClientWorkBlockType(interruptionsCount, startTime, endTime) {
    const ints = Math.max(0, Number(interruptionsCount || 0));
    let duration = 30;
    if (startTime && endTime && startTime.includes(":") && endTime.includes(":")) {
        const [sh, sm] = startTime.split(":").map(Number);
        const [eh, em] = endTime.split(":").map(Number);
        let diff = eh * 60 + em - (sh * 60 + sm);
        if (diff < 0) diff += 1440;
        if (diff > 0) duration = diff;
    }
    if (ints >= 3) return "fragmentado";
    if (duration < 20) return ints === 0 ? "superficial" : "fragmentado";
    if (ints === 0 && duration >= 25) return "profundo";
    return "fragmentado";
}

function getTopicsForSubject(subjectId) {
    return state.topics.filter((t) => t.subject_id === Number(subjectId));
}

function normalizeClientTagSlug(raw) {
    return String(raw || "")
        .trim()
        .replace(/^#+/, "")
        .normalize("NFKD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-+|-+$/g, "")
        .slice(0, 50);
}

function activeAnalyticsFilters() {
    return {
        tracking_mode: state.filters.tracking_mode,
        context: state.filters.context,
        subject_id: state.filters.subject_id,
        tag: state.filters.tag,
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
        const [subjects, topics, tags, analytics, sessions] = await Promise.all([
            api.listSubjects(),
            api.listTopics(),
            api.listTags(),
            api.getAnalyticsSummary(activeAnalyticsFilters()),
            api.listSessions(activeSessionFilters()),
        ]);
        state.subjects = subjects;
        state.topics = topics;
        state.tags = tags;
        state.analytics = analytics;
        state.sessions = sessions;

        populateGlobalSubjectFilter();
        populateGlobalTagFilter();
        renderHeaderAndKpis();
        renderDashboard();
        renderSessionsTable();
        renderCatalog();
    } catch (err) {
        showToast(err.message || "Error al cargar datos de Heurix.", "error");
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

function populateGlobalTagFilter() {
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

function syncModeFilterButtons() {
    document.querySelectorAll("#filter-mode-group [data-mode-filter]").forEach((btn) => {
        const active = btn.dataset.modeFilter === state.filters.tracking_mode;
        btn.className = active
            ? "px-2.5 py-1 rounded-md font-medium bg-indigo-600 text-white transition"
            : "px-2.5 py-1 rounded-md font-medium text-gray-600 hover:text-gray-900 transition";
    });
}

function renderHeaderAndKpis() {
    if (!state.analytics) return;
    const { kpis } = state.analytics;
    const av = kpis.avatar_progress;
    const wc = kpis.weekly_consistency;
    const isWorkView = state.filters.tracking_mode === "work";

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

    // 5 Tarjetas KPI adaptativas (Estudio vs Trabajo)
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

    const drEl = document.getElementById("kpi-delayed-retention");
    if (isWorkView) {
        document.getElementById("kpi-third-label").textContent = "Cambio de Energía";
        document.getElementById("kpi-third-tag").textContent = "ΔE medio";
        document.getElementById("kpi-third-sub").textContent = "final − inicial";
        const dE = kpis.avg_energy_delta;
        drEl.textContent =
            dE !== null && dE !== undefined ? `${dE > 0 ? `+${dE}` : dE}` : "—";
    } else {
        document.getElementById("kpi-third-label").textContent = "Retención Diferida";
        document.getElementById("kpi-third-tag").textContent = "≥ 24h";
        document.getElementById("kpi-third-sub").textContent = "evocación real";
        drEl.textContent =
            kpis.delayed_retention_rate_pct !== null ? `${kpis.delayed_retention_rate_pct}%` : "—";
    }

    document.getElementById("kpi-consistency-days").textContent =
        `${wc.active_days_this_week} / ${wc.weekly_days_goal}`;
    const cBadge = document.getElementById("kpi-consistency-badge");
    cBadge.textContent = wc.goal_met ? "Meta cumplida" : "En progreso";
    cBadge.className = `text-[10px] font-medium ${wc.goal_met ? "text-emerald-700" : "text-gray-400"}`;

    if (isWorkView) {
        document.getElementById("kpi-fifth-label").textContent = "Bloques Profundos";
        document.getElementById("kpi-mastery-xp").textContent =
            kpis.work_deep_block_rate_pct !== null && kpis.work_deep_block_rate_pct !== undefined
                ? `${kpis.work_deep_block_rate_pct}%`
                : "—";
        document.getElementById("kpi-fifth-sub").textContent = "sin interrupciones";
    } else {
        document.getElementById("kpi-fifth-label").textContent = "Maestría Acumulada";
        document.getElementById("kpi-mastery-xp").textContent = `${kpis.total_mastery_xp} XP`;
        document.getElementById("kpi-fifth-sub").textContent = "aprendizaje real";
    }
    document.getElementById("kpi-total-sessions").textContent = `${kpis.total_sessions} sesiones`;
}

function renderDashboard() {
    if (!state.analytics) return;
    const mode = state.filters.tracking_mode; // "" | "study" | "work"
    const isWorkOnly = mode === "work";
    const isStudyOnly = mode === "study";
    const hasWorkData =
        (state.analytics.work_fragmentation_impact || []).length > 0 ||
        (state.analytics.work_daily_saturation || []).length > 0;

    // Mostrar/ocultar bloques sin duplicar gráficas
    const showWorkRow = isWorkOnly || (!isStudyOnly && hasWorkData);
    document.getElementById("dashboard-work-row")?.classList.toggle("hidden", !showWorkRow);
    document.getElementById("dashboard-study-row")?.classList.toggle("hidden", isWorkOnly);
    document.getElementById("card-progress-layers")?.classList.toggle("hidden", isWorkOnly);
    document.getElementById("card-strategy-summary")?.classList.toggle("hidden", isWorkOnly);

    // En modo Trabajo, las 2 gráficas compartidas se expanden a 6+6 columnas
    const heatCard = document.getElementById("card-heatmap");
    const aiCard = document.getElementById("card-ai-agency");
    if (heatCard) {
        heatCard.className = `st-card ${isWorkOnly ? "lg:col-span-6" : "lg:col-span-4"} flex flex-col`;
    }
    if (aiCard) {
        aiCard.className = `st-card ${isWorkOnly ? "lg:col-span-6" : "lg:col-span-4"} flex flex-col`;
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

    // Gráficas compartidas (adaptadas al modo)
    renderHeatmap(state.analytics.heatmap_time_energy, mode);
    renderAiAgencyChart(
        state.aiChartView === "weekly"
            ? state.analytics.ai_agency_weekly
            : state.analytics.ai_agency_by_subject,
        mode,
    );

    // Gráficas nuevas de Trabajo
    if (showWorkRow) {
        renderWorkFragmentationChart(state.analytics.work_fragmentation_impact);
        renderWorkSaturationChart(state.analytics.work_daily_saturation);
    }

    // Gráficas exclusivas de Estudio
    if (!isWorkOnly) {
        renderOptimalReviewMap(state.analytics.optimal_review_map, (topicMeta) => {
            openPreSessionModal({
                subjectId: topicMeta.subject_id,
                topicId: topicMeta.topic_id,
            });
        });
        renderDumbbellChart(state.analytics.fluency_vs_retention_by_method);
        renderProgressLayersChart(state.analytics.progress_accumulation_weekly);
        renderStrategySummary(state.analytics.sequence_and_medium_summary);
    }

    renderChartInsights(state.analytics);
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

    // 4. Agencia IA -> adaptada a Estudio (Brain-First) vs Trabajo (Agencia verificada + Bugfix)
    const aiBar = document.getElementById("insight-ai");
    if (aiBar) {
        const weeks = analytics.ai_agency_weekly || [];
        if (weeks.length === 0) {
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
            const globalBf = analytics.kpis?.brain_first_rate_pct;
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

    // 6. Trabajo — Insight de Fragmentación
    const fragBar = document.getElementById("insight-work-fragmentation");
    if (fragBar) {
        const buckets = analytics.work_fragmentation_impact || [];
        const totalN = buckets.reduce((acc, b) => acc + b.session_count, 0);
        if (buckets.length === 0) {
            fragBar.classList.add("hidden");
        } else {
            const zero = buckets.find((b) => b.bucket_label === "0 int.");
            const high = buckets.find((b) => b.bucket_label === "3+ int.");
            const parts = [];
            if (zero) {
                parts.push(
                    `<span>Sin cortes: <strong class="font-mono-num text-emerald-700">${zero.fluida_pct}% fluida</strong></span>`,
                );
            }
            if (high) {
                const badPct = Math.round((high.pesada_pct + high.me_atore_pct) * 10) / 10;
                parts.push(
                    `<span>3+ int.: <strong class="font-mono-num text-rose-600">${badPct}% pesada/atorado</strong></span>`,
                );
            }
            parts.push(`<span class="font-mono-num text-gray-400">(n=${totalN}${totalN < 15 ? " · muestra inicial" : ""})</span>`);
            fragBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
            fragBar.classList.remove("hidden");
        }
    }

    // 7. Trabajo — Insight de Saturación Diaria (~4h)
    const satBar = document.getElementById("insight-work-saturation");
    if (satBar) {
        const days = (analytics.work_daily_saturation || []).filter(
            (d) => d.avg_energy_delta !== null && d.avg_energy_delta !== undefined,
        );
        if (days.length === 0) {
            satBar.classList.add("hidden");
        } else {
            const under4 = days.filter((d) => d.total_work_hours <= 4);
            const over4 = days.filter((d) => d.total_work_hours > 4);
            const avg = (arr) =>
                arr.length > 0
                    ? Math.round((arr.reduce((s, d) => s + d.avg_energy_delta, 0) / arr.length) * 100) / 100
                    : null;
            const dUnder = avg(under4);
            const dOver = avg(over4);
            const fmt = (v) => (v > 0 ? `+${v}` : String(v));
            const parts = [];
            if (dUnder !== null) {
                parts.push(
                    `<span>≤ 4h/día: <strong class="font-mono-num text-emerald-700">ΔE ${fmt(dUnder)}</strong> <span class="text-gray-400">(${under4.length}d)</span></span>`,
                );
            }
            if (dOver !== null) {
                parts.push(
                    `<span>&gt; 4h/día: <strong class="font-mono-num text-amber-700">ΔE ${fmt(dOver)}</strong> <span class="text-gray-400">(${over4.length}d)</span></span>`,
                );
            }
            satBar.innerHTML = parts.join('<span class="text-gray-500">·</span>');
            satBar.classList.remove("hidden");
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
            const isWork = s.subject_tracking_mode === "work";
            const layer = LAYER_LABELS[s.progress_layer] || { text: s.progress_layer, cls: "bg-gray-100 text-gray-700" };
            const acts = (s.activities || [])
                .map((a) => `<span class="px-1.5 py-0.5 rounded bg-gray-100 text-gray-700 text-[10px]">${ACTIVITY_LABELS[a] || a}</span>`)
                .join(" ");
            const tagPills = (s.tags || [])
                .map(
                    (t) =>
                        `<span class="font-mono-num px-1.5 py-0.2 rounded bg-indigo-50 text-indigo-700 border border-indigo-200 text-[9px]">#${escapeHtml(t.slug)}</span>`,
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
                s.timer_mode === "pomodoro_to_flow"
                    ? '<span class="ml-1 px-1 py-0.2 rounded bg-emerald-100 text-emerald-800 text-[10px] font-medium">Flow</span>'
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
                            ${isWork ? '<span class="text-[9px] font-medium px-1 py-0.2 rounded bg-sky-50 text-sky-700 border border-sky-200">Trabajo</span>' : ""}
                        </div>
                        <div class="text-[11px] text-gray-500 pl-3.5">${escapeHtml(s.topic_name || emptyTopicLabel)}</div>
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap">
                        <span class="font-mono-num font-semibold text-gray-900">${s.duration_minutes}m</span>${modeBadge}
                        <div class="text-[10px] text-gray-400 font-mono-num">${energyText} · ${s.interruptions_count} int</div>
                    </td>
                    <td class="py-2 px-3">
                        <div class="flex flex-wrap gap-1">${acts}</div>
                        ${tagPills ? `<div class="flex flex-wrap gap-1 mt-1">${tagPills}</div>` : ""}
                    </td>
                    <td class="py-2 px-3 whitespace-nowrap">
                        <span class="font-mono-num text-[10px] font-medium px-1.5 py-0.5 rounded border ${aiCls}">IA Nv.${s.ai_delegation_level}</span>
                        <div class="text-[10px] text-gray-500 mt-0.5">${escapeHtml(supportOrBlock)}</div>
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
                const isWork = getSubjectTrackingMode(subj) === "work";
                const subjTopics = getTopicsForSubject(subj.id);
                const bfText = subj.brain_first_rate_pct !== null ? `${subj.brain_first_rate_pct}% BF` : "— BF";
                const modePill = isWork
                    ? '<span class="text-[10px] font-medium px-1.5 py-0.5 rounded bg-sky-50 text-sky-700 border border-sky-200">Trabajo</span>'
                    : '<span class="text-[10px] font-medium px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">Estudio</span>';
                const emptyTopicsMsg = isWork
                    ? "Sin tareas ni hitos creados en este proyecto."
                    : "Sin temas creados en esta materia.";
                const addTopicLabel = isWork ? "+ Tarea / Hito" : "+ Tema";
                const hoursSummary = isWork
                    ? `<strong>${subj.consolidated_hours.toFixed(1)}h prof.</strong> / ${subj.total_hours.toFixed(1)}h · ${subj.session_count} ses.`
                    : `<strong>${subj.consolidated_hours.toFixed(1)}h</strong> / ${subj.total_hours.toFixed(1)}h · ${bfText} · ${subj.session_count} ses.`;

                const topicRows =
                    subjTopics.length === 0
                        ? `<div class="px-3.5 py-3 text-xs text-gray-400">${emptyTopicsMsg}</div>`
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
                                  const optBadge = !isWork && t.in_optimal_window
                                      ? '<span class="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">Ventana Óptima</span>'
                                      : "";
                                  const tierBadge = isWork
                                      ? '<span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">Hito</span>'
                                      : `<span class="tier-badge tier-${escapeHtml(t.mastery_tier)}">${escapeHtml(t.mastery_tier.replace("_", " "))}</span>`;
                                  const rText = t.retrievability_pct !== null ? `R ${t.retrievability_pct}%` : "Nuevo";
                                  const dsrMeta = isWork
                                      ? ""
                                      : `<span class="font-mono-num text-gray-500" title="Estabilidad S / Accesibilidad R / Maestría XP">S ${t.estimated_stability_days}d · ${rText} · ${t.mastery_xp} XP</span>`;
                                  const canMerge = subjTopics.length >= 2;

                                  return `
                                    <div class="px-3.5 py-2 flex flex-wrap items-center justify-between gap-2 border-t border-gray-100 hover:bg-gray-50/70">
                                        <div class="flex flex-wrap items-center gap-1.5 min-w-0">
                                            <span class="text-xs font-medium text-gray-900">${escapeHtml(t.name)}</span>
                                            ${tierBadge}
                                            ${optBadge}
                                            ${parentTag}
                                            ${aliasTag}
                                        </div>
                                        <div class="flex items-center gap-3 text-[11px]">
                                            ${dsrMeta}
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
                                ${modePill}
                                <span class="font-mono-num text-[11px] text-gray-500">Meta ${subj.weekly_goal_hours}h/sem</span>
                            </div>
                            <div class="flex flex-wrap items-center gap-3 text-xs">
                                <span class="font-mono-num text-[11px] text-gray-600">
                                    ${hoursSummary}
                                </span>
                                <div class="flex items-center gap-2">
                                    <button type="button" class="px-2 py-0.5 rounded bg-white border border-gray-200 text-[11px] font-medium text-gray-700 hover:bg-gray-50" data-add-topic-for="${subj.id}">${addTopicLabel}</button>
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
        return;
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
                `<button type="button" class="st-chip" data-activity="${item.value}">${escapeHtml(item.label)}</button>`,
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
                `<button type="button" class="st-chip justify-center" data-ai="${item.level}" title="${escapeHtml(item.title)}">${escapeHtml(item.text)}</button>`,
        )
        .join("");
}

function syncNotesResumeCue() {
    const isWork = state.sessionForm.tracking_mode === "work";
    const isStuck = state.sessionForm.perceived_effort === "me_atore";
    const notesLabel = document.getElementById("sess-notes-label");
    const notesInput = document.getElementById("sess-notes");
    if (notesLabel) {
        notesLabel.textContent =
            isWork && isStuck
                ? "Pista rápida para retomar (reduce residuo de atención)"
                : "Bitácora breve / Pista para retomar";
    }
    if (notesInput) {
        notesInput.placeholder =
            isWork && isStuck
                ? "¿Dónde te quedaste y cuál es el primer paso concreto al volver?"
                : "¿Qué salió bien o cuál es el siguiente paso concreto?";
    }
    if (isWork && isStuck) {
        const optDetails = document.getElementById("sess-optional-details");
        if (optDetails) optDetails.open = true;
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
    const aiWrap = document.getElementById("sess-ai-wrap");
    if (aiWrap) {
        aiWrap.className = isWork ? "sm:col-span-12" : "sm:col-span-7";
    }
    document.getElementById("sess-ai-label").textContent = isWork
        ? "Agencia y verificación con IA (0 → 3)"
        : "Uso de IA (Agencia 0 → 3)";

    const effortWrap = document.getElementById("sess-effort-wrap");
    if (effortWrap) {
        effortWrap.className = isWork ? "sm:col-span-7" : "sm:col-span-12";
    }
    document.getElementById("sess-post-energy-wrap")?.classList.toggle("hidden", !isWork);
    document.getElementById("prev-mastery-wrap")?.classList.toggle("hidden", isWork);

    const validSet = new Set(
        (isWork ? WORK_ACTIVITY_CATALOG : STUDY_ACTIVITY_CATALOG).map((i) => i.value),
    );
    const currentValid = (state.sessionForm.activities || []).filter((a) => validSet.has(a));
    if (!preserveSelection || currentValid.length === 0 || prevMode !== mode) {
        if (currentValid.length === 0) {
            state.sessionForm.activities = [isWork ? "programacion" : "recuperacion_activa"];
        } else {
            state.sessionForm.activities = currentValid.slice(0, 2);
        }
    }

    if (isWork && !state.sessionForm.workBlockTouched && !preserveSelection) {
        state.sessionForm.work_block_type = suggestClientWorkBlockType(
            document.getElementById("sess-interruptions")?.value,
            document.getElementById("sess-start")?.value,
            document.getElementById("sess-end")?.value,
        );
    }

    renderActivityChipsForMode(mode);
    renderAiButtonsForMode(mode);
    syncNotesResumeCue();
    syncSessionChipStyles();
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
    const isWork = state.sessionForm.tracking_mode === "work";

    // Actividades (1–2)
    document.querySelectorAll("#sess-activities-group [data-activity]").forEach((btn) => {
        btn.classList.toggle("is-selected", state.sessionForm.activities.includes(btn.dataset.activity));
    });
    const hint = document.getElementById("sess-activities-hint");
    if (hint) hint.textContent = `${state.sessionForm.activities.length} / 2`;

    // Tipo de bloque en Trabajo
    document.querySelectorAll("#sess-work-block-group [data-work-block]").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.dataset.workBlock === state.sessionForm.work_block_type);
    });
    const blockHint = document.getElementById("sess-work-block-hint");
    if (blockHint) {
        blockHint.textContent = state.sessionForm.workBlockTouched
            ? "Elegido manualmente"
            : "Sugerido según interrupciones";
    }

    // Soporte
    document.querySelectorAll("#sess-medium-group [data-medium]").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.dataset.medium === state.sessionForm.medium);
    });

    // IA 0-3 con codificación semántica adaptada al modo
    document.querySelectorAll("#sess-ai-group [data-ai]").forEach((btn) => {
        const level = Number(btn.dataset.ai);
        const active = level === state.sessionForm.ai_delegation_level;
        btn.classList.remove("is-selected", "is-selected-emerald", "is-selected-amber", "is-selected-rose");
        if (active) {
            if (isWork) {
                if (level <= 2) btn.classList.add("is-selected-emerald");
                else btn.classList.add("is-selected-rose");
            } else {
                if (level <= 1) btn.classList.add("is-selected-emerald");
                else if (level === 2) btn.classList.add("is-selected-amber");
                else btn.classList.add("is-selected-rose");
            }
        }
    });

    // Esfuerzo percibido
    document.querySelectorAll("#sess-effort-group [data-effort]").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.dataset.effort === state.sessionForm.perceived_effort);
    });

    // Energía final (opcional 1-5) + delta ΔE en vivo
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

function openSessionModal(prefill = {}) {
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

    document.getElementById("sess-date").value = prefill.session_date || todayLocalISO();
    document.getElementById("sess-start").value = startVal;
    document.getElementById("sess-end").value = endVal;
    document.getElementById("sess-energy").value = String(prefill.energy_level || 4);
    document.getElementById("sess-timer-mode").value = prefill.timer_mode || "pomodoro";
    document.getElementById("sess-breaks").value = String(prefill.breaks_taken ?? 0);
    document.getElementById("sess-interruptions").value = String(intsVal);
    document.getElementById("sess-recall").value = prefill.delayed_recall_check || "";
    document.getElementById("sess-notes").value = prefill.notes || "";

    const hasExplicitBlock = Boolean(prefill.work_block_type);
    state.sessionForm = {
        tracking_mode: mode,
        work_block_type:
            prefill.work_block_type || suggestClientWorkBlockType(intsVal, startVal, endVal),
        workBlockTouched: hasExplicitBlock,
        post_energy_level:
            prefill.post_energy_level !== undefined ? prefill.post_energy_level : null,
        activities:
            Array.isArray(prefill.activities) && prefill.activities.length > 0
                ? [...prefill.activities]
                : [mode === "work" ? "programacion" : "recuperacion_activa"],
        medium: prefill.medium || "paper_and_screen",
        ai_delegation_level: prefill.ai_delegation_level ?? 0,
        perceived_effort: prefill.perceived_effort || "retadora",
        applied_topic_ids: Array.isArray(prefill.applied_topic_ids)
            ? prefill.applied_topic_ids.map(Number)
            : [],
        tags: Array.isArray(prefill.tags)
            ? prefill.tags
                  .map((t) => normalizeClientTagSlug(typeof t === "string" ? t : t?.slug || t?.name))
                  .filter(Boolean)
            : [],
    };

    const tagInput = document.getElementById("sess-tag-input");
    if (tagInput) tagInput.value = "";
    renderSessionTagsUI();
    renderAppliedTopicChips(Number(document.getElementById("sess-topic").value) || null);
    applySessionModeUI(subj, { preserveSelection: true });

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

function renderSessionTagsUI() {
    const selectedEl = document.getElementById("sess-selected-tags");
    const suggestedEl = document.getElementById("sess-suggested-tags");
    const hintEl = document.getElementById("sess-tags-hint");
    const selected = state.sessionForm.tags || [];

    if (hintEl) {
        hintEl.textContent = `${selected.length} / 5 · sugerido ≤3`;
    }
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
        const topTags = state.tags.filter((t) => !selectedSet.has(t.slug)).slice(0, 6);
        suggestedEl.innerHTML = topTags
            .map(
                (t) =>
                    `<button type="button" class="st-chip text-[10px] font-mono-num py-0.5 px-2" data-quick-tag="${escapeHtml(t.slug)}">+ #${escapeHtml(t.slug)}</button>`,
            )
            .join("");
    }
}

function addSessionTagFromRaw(rawValue) {
    const slug = normalizeClientTagSlug(rawValue);
    if (!slug) return;
    if (state.sessionForm.tags.includes(slug)) return;
    if (state.sessionForm.tags.length >= 5) {
        showToast("Máximo 5 etiquetas por sesión.", "info");
        return;
    }
    state.sessionForm.tags.push(slug);
    renderSessionTagsUI();
}

function collectSessionFormPayload() {
    const subjectId = Number(document.getElementById("sess-subject").value);
    const subj = getSubjectById(subjectId);
    const isWork = getSubjectTrackingMode(subj) === "work";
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
        post_energy_level: isWork ? state.sessionForm.post_energy_level : null,
        work_block_type: isWork ? state.sessionForm.work_block_type : null,
        delayed_recall_check: isWork ? null : rawRecall || null,
        activities: [...state.sessionForm.activities],
        medium: isWork ? null : state.sessionForm.medium,
        ai_delegation_level: state.sessionForm.ai_delegation_level,
        perceived_effort: state.sessionForm.perceived_effort,
        applied_topic_ids: appliedIds,
        tags: [...(state.sessionForm.tags || [])],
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
            interruptions_count: payload.interruptions_count,
            work_block_type: payload.work_block_type,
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

function syncSubjectTrackingModeChips() {
    const isWork = state.subjectForm.tracking_mode === "work";
    document
        .querySelectorAll("#subj-tracking-mode-group [data-tracking-mode]")
        .forEach((btn) => {
            btn.classList.toggle("is-selected", btn.dataset.trackingMode === state.subjectForm.tracking_mode);
        });
    const nameInput = document.getElementById("subj-name");
    if (nameInput) {
        nameInput.placeholder = isWork ? "Ej. Heurix v1.1" : "Ej. Cálculo Integral";
    }
}

function openSubjectModal(subject = null) {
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

function openTopicModal({ topic = null, defaultSubjectId = null } = {}) {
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
    document.getElementById("filter-mode-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-mode-filter]");
        if (!btn) return;
        state.filters.tracking_mode = btn.dataset.modeFilter;
        syncModeFilterButtons();
        populateGlobalSubjectFilter();
        refreshFilteredViews();
    });
    document.getElementById("filter-context")?.addEventListener("change", (e) => {
        state.filters.context = e.target.value;
        populateGlobalSubjectFilter();
        refreshFilteredViews();
    });
    document.getElementById("filter-subject")?.addEventListener("change", (e) => {
        state.filters.subject_id = e.target.value;
        refreshFilteredViews();
    });
    document.getElementById("filter-tag")?.addEventListener("change", (e) => {
        state.filters.tag = e.target.value;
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
        state.filters = {
            tracking_mode: "",
            context: "",
            subject_id: "",
            tag: "",
            date_from: "",
            date_to: "",
        };
        syncModeFilterButtons();
        document.getElementById("filter-context").value = "";
        document.getElementById("filter-tag").value = "";
        document.getElementById("filter-date-from").value = "";
        document.getElementById("filter-date-to").value = "";
        populateGlobalSubjectFilter();
        refreshFilteredViews();
    });

    // Toggle Gráfica IA (Espacio vs Semanal)
    const btnAiSubj = document.getElementById("ai-view-subject");
    const btnAiWeek = document.getElementById("ai-view-weekly");
    const setAiView = (mode) => {
        state.aiChartView = mode;
        btnAiSubj.className = `px-2 py-0.5 rounded font-medium ${mode === "subject" ? "bg-white text-gray-900 shadow-2xs" : "text-gray-500 hover:text-gray-900"}`;
        btnAiWeek.className = `px-2 py-0.5 rounded font-medium ${mode === "weekly" ? "bg-white text-gray-900 shadow-2xs" : "text-gray-500 hover:text-gray-900"}`;
        if (state.analytics) {
            renderAiAgencyChart(
                mode === "weekly" ? state.analytics.ai_agency_weekly : state.analytics.ai_agency_by_subject,
                state.filters.tracking_mode,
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
        if (subj && subjectRequiresTopic(subj) && !topicId) {
            showToast(`Selecciona un tema para la materia de ${subj.context}.`, "error");
            return;
        }
        const topic = state.topics.find((t) => t.id === topicId);
        const focusLabel = topic ? `${subj.name} · ${topic.name}` : subj.name;
        const isWork = getSubjectTrackingMode(subj) === "work";
        timer.startWithContext({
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

    // Post-sesión eventos e interactividad de chips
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
        "sess-recall",
        "sess-interruptions",
    ].forEach((id) => {
        document.getElementById(id)?.addEventListener("change", () => {
            if (
                state.sessionForm.tracking_mode === "work" &&
                !state.sessionForm.workBlockTouched &&
                ["sess-start", "sess-end", "sess-interruptions"].includes(id)
            ) {
                state.sessionForm.work_block_type = suggestClientWorkBlockType(
                    document.getElementById("sess-interruptions")?.value,
                    document.getElementById("sess-start")?.value,
                    document.getElementById("sess-end")?.value,
                );
                syncSessionChipStyles();
            }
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

    // Etiquetas libres (#tags) en modal de sesión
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
                const xpMsg =
                    created.subject_tracking_mode === "work"
                        ? `Sesión de trabajo guardada (+${created.avatar_xp_earned} Avatar XP).`
                        : `Sesión guardada (+${created.avatar_xp_earned} Avatar XP · +${created.mastery_xp_earned} Maestría XP).`;
                showToast(xpMsg, "success");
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
            await loadAllData();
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
