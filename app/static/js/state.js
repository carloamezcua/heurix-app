/**
 * Estado global compartido, catálogos de etiquetas visuales y utilidades DOM de Heurix.
 */

export const CONTEXTS_REQUIRING_TOPIC = new Set(["Escuela", "Certificación"]);
export const CONTEXT_ORDER = [
    "Escuela",
    "Certificación",
    "Proyecto Personal",
    "Trabajo",
    "Interés Libre",
];

export const STUDY_ACTIVITY_CATALOG = [
    {
        value: "recuperacion_activa",
        label: "Recuperación activa",
        tip: "Recordar sin apuntes: flashcards, tests o resolver ejercicios de memoria.",
    },
    {
        value: "generativa_elaborativa",
        label: "Generativa / Feynman",
        tip: "Explicar el tema con tus palabras, hacer mapas propios o enseñarlo.",
    },
    {
        value: "ejemplos_resueltos",
        label: "Ejemplos resueltos",
        tip: "Analizar soluciones paso a paso para entender el método antes de practicar.",
    },
    {
        value: "ejecucion_construccion",
        label: "Ejecución / Construcción",
        tip: "Aplicar lo aprendido construyendo práctica, código o proyectos guiados.",
    },
    {
        value: "pasiva",
        label: "Pasiva (leer / ver / clase)",
        tip: "Escuchar clase, leer o ver videos sin reconstruir aún (útil con #clase o #udemy).",
    },
];

export const WORK_ACTIVITY_CATALOG = [
    {
        value: "diseno_planeacion",
        label: "Diseño / Planeación",
        tip: "Definir arquitectura, diagramas, alcance, backlog o desglosar tareas.",
    },
    {
        value: "programacion",
        label: "Programación",
        tip: "Escribir o refactorizar código, implementar features o scripts.",
    },
    {
        value: "depuracion_bugfix",
        label: "Depuración / Bugfix",
        tip: "Investigar fallos, leer logs/errores y corregir bugs.",
    },
    {
        value: "pruebas_revision",
        label: "Pruebas / Revisión",
        tip: "Escribir/correr tests, revisar PRs o validar entregables.",
    },
    {
        value: "investigacion",
        label: "Investigación",
        tip: "Leer repos, README, arquitectura o docs externas para entender cómo funciona algo.",
    },
    {
        value: "documentacion",
        label: "Documentación",
        tip: "Escribir documentación propia: README, guías, ADRs o notas técnicas.",
    },
    {
        value: "gestion_otros",
        label: "Gestión / Otros",
        tip: "Coordinación, seguimiento, correo, setup menor o tareas operativas.",
    },
];

export const BASE_TAG_SUGGESTIONS = {
    study: ["clase", "udemy", "lectura", "examen", "disperso"],
    work: ["reunion", "onboarding", "arquitectura", "codigoamano", "disperso"],
};

export const ACTIVITY_LABELS = {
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

export const WORK_BLOCK_LABELS = {
    profundo: "Bloque profundo",
    fragmentado: "Bloque fragmentado",
    superficial: "Bloque superficial",
};

export const AI_LEVEL_CONFIG = {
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

export const LAYER_LABELS = {
    consolidado_generativo: { text: "Consolidado", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
    construccion_andamiaje: { text: "Andamiaje", cls: "bg-amber-50 text-amber-800 border-amber-200" },
    pasivo_delegado: { text: "Pasivo / Nv.3", cls: "bg-rose-50 text-rose-700 border-rose-200" },
    trabajo_profundo: { text: "Trabajo profundo", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
    trabajo_fragmentado: { text: "Fragmentado", cls: "bg-amber-50 text-amber-800 border-amber-200" },
};

export const SEQUENCE_LABELS = {
    blocked: "Bloqueado",
    interleaved_related: "Entrelazado (temas)",
    interleaved_cross_subject: "Inter-materia",
};

export const MEDIUM_LABELS = {
    paper_and_screen: "Papel + pantalla",
    screen_only: "Solo pantalla",
};

export const AI_DESIGN_MODE_LABELS = {
    sin_ia: "Sin IA",
    tutor_andamiaje: "Tutor / Andamiaje",
    co_disenador: "Co-diseñador",
    evaluador_socratico: "Evaluador socrático",
    generacion_automatica: "Generación automática",
};

export const PROCESSING_MODALITY_LABELS = {
    extraccion_esforzada: "Extracción esforzada",
    reconocimiento_fluido: "Reconocimiento fluido",
    copia_pasiva: "Copia pasiva",
};

export const state = {
    activeSection: "workspace", // "workspace" | "profile" | "shop" | "settings"
    activeTab: "dashboard",
    aiChartView: "subject", // "subject" | "weekly"
    focusEffChartView: "slot", // "slot" | "subject"
    breakPatternChartView: "energy", // "energy" | "fluency"
    subjects: [],
    topics: [],
    sessions: [],
    sessionsSummary: null,
    tags: [],
    analytics: null,
    profile: null,
    achievements: [],
    shop: null,
    walletLedger: [],
    profileUi: {
        achievementBranch: "all", // "all" | "study" | "work" | "rare"
        shopCategory: "emoji_badge", // "emoji_badge" | "title"
        shopOwnedOnly: false,
    },
    filters: {
        tracking_mode: "",
        context: "",
        subject_id: "",
        tag: "",
        tag_mode: "include", // "include" | "exclude"
        period: "all", // "7" | "30" | "90" | "all" | "custom"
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
        actual_end_time: null,
        pause_events: null,
        initialTiming: null,
        activities: ["recuperacion_activa"],
        medium: "paper_and_screen",
        ai_delegation_level: 0,
        ai_design_mode: null,
        processing_modality: null,
        perceived_effort: "retadora",
        applied_topic_ids: [],
        tags: [],
    },
};

export function escapeHtml(value) {
    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
}

export function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = `hx-toast ${type === "error" ? "is-error" : type === "success" ? "is-success" : ""}`;
    toast.textContent = message;
    container.appendChild(toast);
    window.setTimeout(() => {
        toast.remove();
    }, 3400);
}

export function openModal(id) {
    document.getElementById(id)?.classList.remove("hidden");
}

export function closeModal(id) {
    document.getElementById(id)?.classList.add("hidden");
}

export function todayLocalISO() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
}

export function dateOffsetLocalISO(daysAgo) {
    const dt = new Date();
    dt.setDate(dt.getDate() - Number(daysAgo || 0));
    const y = dt.getFullYear();
    const m = String(dt.getMonth() + 1).padStart(2, "0");
    const d = String(dt.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
}

export function formatRelativeDateLabel(isoDateStr) {
    if (!isoDateStr || typeof isoDateStr !== "string") return "";
    const parts = isoDateStr.split("-").map(Number);
    if (parts.length !== 3 || parts.some((n) => !Number.isFinite(n))) {
        return isoDateStr;
    }
    const [year, month, day] = parts;
    const now = new Date();
    const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const targetStart = new Date(year, month - 1, day);
    const diffDays = Math.round((todayStart.getTime() - targetStart.getTime()) / 86400000);
    if (diffDays === 0) return "hoy";
    if (diffDays === 1) return "ayer";
    if (diffDays > 1) return `hace ${diffDays} d`;
    return isoDateStr;
}

export function timeNowMinus(minutesAgo) {
    const dt = new Date(Date.now() - minutesAgo * 60 * 1000);
    return `${String(dt.getHours()).padStart(2, "0")}:${String(dt.getMinutes()).padStart(2, "0")}`;
}

export function formatMinutesCompact(totalMinutes) {
    const mins = Math.max(0, Math.round(Number(totalMinutes) || 0));
    const hours = Math.floor(mins / 60);
    const rem = mins % 60;
    if (hours === 0) return `${rem}m`;
    if (rem === 0) return `${hours}h`;
    return `${hours}h ${rem}m`;
}

export function getSubjectById(subjectId) {
    return state.subjects.find((s) => s.id === Number(subjectId)) || null;
}

export function getSubjectTrackingMode(subject) {
    return subject?.tracking_mode === "work" ? "work" : "study";
}

export function subjectRequiresTopic(subject) {
    return Boolean(
        subject &&
        getSubjectTrackingMode(subject) === "study" &&
        CONTEXTS_REQUIRING_TOPIC.has(subject.context),
    );
}

export function getTopicsForSubject(subjectId) {
    return state.topics.filter((t) => t.subject_id === Number(subjectId));
}

export function normalizeTagInputPreview(raw) {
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

export function activeAnalyticsFilters() {
    const hasTag = Boolean(state.filters.tag);
    const isExclude = hasTag && state.filters.tag_mode === "exclude";
    return {
        tracking_mode: state.filters.tracking_mode,
        context: state.filters.context,
        subject_id: state.filters.subject_id,
        tag: isExclude ? "" : state.filters.tag,
        exclude_tag: isExclude ? state.filters.tag : "",
        date_from: state.filters.date_from,
        date_to: state.filters.date_to,
    };
}

export function activeSessionFilters() {
    return {
        ...activeAnalyticsFilters(),
        ...state.sessionFilters,
    };
}

export function initInstantTooltips() {
    const tipEl = document.getElementById("hx-floating-tooltip");
    if (!tipEl) return;

    let activeTarget = null;

    const hideTip = () => {
        activeTarget = null;
        tipEl.classList.add("hidden");
    };

    const showTipFor = (target) => {
        const text = target?.getAttribute("data-hx-tip");
        if (!text) {
            hideTip();
            return;
        }
        activeTarget = target;
        tipEl.textContent = text;
        tipEl.classList.remove("hidden");

        const rect = target.getBoundingClientRect();
        const tipRect = tipEl.getBoundingClientRect();
        const margin = 8;

        let top = rect.top - tipRect.height - 8;
        if (top < margin) {
            top = rect.bottom + 8;
        }
        if (top + tipRect.height > window.innerHeight - margin) {
            top = Math.max(margin, window.innerHeight - tipRect.height - margin);
        }

        let left = rect.left + (rect.width - tipRect.width) / 2;
        left = Math.max(margin, Math.min(left, window.innerWidth - tipRect.width - margin));

        tipEl.style.top = `${Math.round(top)}px`;
        tipEl.style.left = `${Math.round(left)}px`;
    };

    document.addEventListener("mouseover", (e) => {
        const target = e.target.closest?.("[data-hx-tip]");
        if (target) {
            if (target !== activeTarget) showTipFor(target);
        } else if (activeTarget) {
            hideTip();
        }
    });

    document.addEventListener("mouseout", (e) => {
        if (!activeTarget) return;
        const related = e.relatedTarget?.closest?.("[data-hx-tip]");
        if (related !== activeTarget) {
            hideTip();
        }
    });

    document.addEventListener("focusin", (e) => {
        const target = e.target.closest?.("[data-hx-tip]");
        if (target) showTipFor(target);
    });

    document.addEventListener("focusout", () => {
        if (activeTarget) hideTip();
    });

    document.addEventListener("scroll", hideTip, true);
    document.addEventListener("mousedown", hideTip);
    window.addEventListener("resize", hideTip);
}
