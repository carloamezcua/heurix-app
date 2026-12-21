/**
 * Punto de entrada y orquestador ligero del frontend modular de Heurix.
 */

import { api } from "./api.js";
import { renderCatalog, renderTagsCatalog } from "./catalog-view.js";
import {
    renderAiAgencyChart,
    renderBreakPatternsChart,
    renderFocusEfficiencyChart,
} from "./charts.js";
import {
    applyPeriodFilterPreset,
    inferPeriodFromDates,
    populateGlobalSubjectFilter,
    populateGlobalTagFilter,
    renderDashboard,
    renderHeaderAndKpis,
    syncModeFilterButtons,
    syncPeriodFilterButtons,
    syncTagFilterModeButton,
} from "./dashboard.js";
import {
    bindGamificationEvents,
    renderProfileView,
    renderSettingsView,
    renderShopView,
} from "./gamification.js";
import {
    bindModalEvents,
    openMergeModal,
    openPreSessionModal,
    openSessionModal,
    openSubjectModal,
    openTagModal,
    openTopicModal,
} from "./modals.js";
import { renderSessionsSummary, renderSessionsTable } from "./sessions-view.js";
import {
    activeAnalyticsFilters,
    activeSessionFilters,
    getSubjectById,
    initInstantTooltips,
    showToast,
    state,
} from "./state.js";
import { applyTheme, initCachedTheme, isPreviewingTheme } from "./theme.js";
import { DualStudyTimer } from "./timer.js";

let timer = null;
let searchDebounceId = null;

function handleQuickReviewTopic(topicMeta) {
    openPreSessionModal({
        subjectId: topicMeta.subject_id,
        topicId: topicMeta.topic_id,
    });
}

async function loadAllData() {
    try {
        const [
            subjects,
            topics,
            tags,
            analytics,
            sessions,
            sessionsSummary,
            profile,
            achievements,
            shop,
            walletLedger,
        ] = await Promise.all([
            api.listSubjects(),
            api.listTopics(),
            api.listTags(),
            api.getAnalyticsSummary(activeAnalyticsFilters()),
            api.listSessions(activeSessionFilters()),
            api.getSessionsSummary(activeSessionFilters()),
            api.getProfile(),
            api.listAchievements(),
            api.listShop(),
            api.listWalletLedger(),
        ]);
        state.subjects = subjects;
        state.topics = topics;
        state.tags = tags;
        state.analytics = analytics;
        state.sessions = sessions;
        state.sessionsSummary = sessionsSummary;
        state.profile = profile;
        state.achievements = achievements;
        state.shop = shop;
        state.walletLedger = walletLedger;

        if (!isPreviewingTheme() && profile?.active_ui_theme_code) {
            applyTheme(profile.active_ui_theme_code, { persistCache: true, commit: true });
        }

        populateGlobalSubjectFilter();
        populateGlobalTagFilter();
        syncTagFilterModeButton();
        renderHeaderAndKpis();
        renderDashboard(handleQuickReviewTopic);
        renderSessionsSummary();
        renderSessionsTable();
        renderCatalog();
        renderTagsCatalog();
        renderProfileView();
        renderShopView();
        renderSettingsView(timer);
        if (profile?.minimal_mode && (state.activeSection === "profile" || state.activeSection === "shop")) {
            switchSection("workspace");
        }
    } catch (err) {
        showToast(err.message || "Error al cargar datos de Heurix.", "error");
    }
}

function openSidebar() {
    const sidebar = document.getElementById("hx-sidebar");
    const backdrop = document.getElementById("hx-sidebar-backdrop");
    const toggleBtn = document.getElementById("btn-sidebar-open");
    sidebar?.classList.remove("is-closed");
    backdrop?.classList.remove("hidden");
    toggleBtn?.setAttribute("aria-expanded", "true");
}

function closeSidebar() {
    const sidebar = document.getElementById("hx-sidebar");
    const backdrop = document.getElementById("hx-sidebar-backdrop");
    const toggleBtn = document.getElementById("btn-sidebar-open");
    sidebar?.classList.add("is-closed");
    backdrop?.classList.add("hidden");
    toggleBtn?.setAttribute("aria-expanded", "false");
}

function switchSection(sectionName) {
    const isMinimal = Boolean(state.profile?.minimal_mode);
    const allowed = new Set(["workspace", "profile", "shop", "settings"]);
    let target = allowed.has(sectionName) ? sectionName : "workspace";
    if (isMinimal && (target === "profile" || target === "shop")) {
        target = "workspace";
    }

    state.activeSection = target;
    document.getElementById("section-workspace")?.classList.toggle("hidden", target !== "workspace");
    document.getElementById("section-profile")?.classList.toggle("hidden", target !== "profile");
    document.getElementById("section-shop")?.classList.toggle("hidden", target !== "shop");
    document.getElementById("section-settings")?.classList.toggle("hidden", target !== "settings");

    document.querySelectorAll("#hx-sidebar [data-section]").forEach((btn) => {
        const active = btn.dataset.section === target;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-current", active ? "page" : "false");
    });

    closeSidebar();

    if (target === "workspace") {
        if (state.activeTab === "dashboard") {
            renderDashboard(handleQuickReviewTopic);
        }
    } else if (target === "profile") {
        renderProfileView();
    } else if (target === "shop") {
        renderShopView();
    } else if (target === "settings") {
        renderSettingsView(timer);
    }
}

async function refreshFilteredViews() {
    try {
        const [analytics, sessions, sessionsSummary] = await Promise.all([
            api.getAnalyticsSummary(activeAnalyticsFilters()),
            api.listSessions(activeSessionFilters()),
            api.getSessionsSummary(activeSessionFilters()),
        ]);
        state.analytics = analytics;
        state.sessions = sessions;
        state.sessionsSummary = sessionsSummary;
        renderHeaderAndKpis();
        renderDashboard(handleQuickReviewTopic);
        renderSessionsSummary();
        renderSessionsTable();
    } catch (err) {
        showToast(err.message || "Error al aplicar filtros.", "error");
    }
}

function switchTab(tabName) {
    const safeTab = ["dashboard", "sessions", "catalog"].includes(tabName) ? tabName : "dashboard";
    state.activeTab = safeTab;
    document.querySelectorAll("[data-tab]").forEach((btn) => {
        const active = btn.dataset.tab === safeTab;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-selected", String(active));
    });

    document.getElementById("view-dashboard")?.classList.toggle("hidden", safeTab !== "dashboard");
    document.getElementById("view-sessions")?.classList.toggle("hidden", safeTab !== "sessions");
    document.getElementById("view-catalog")?.classList.toggle("hidden", safeTab !== "catalog");

    if (safeTab === "dashboard" && state.activeSection === "workspace") {
        renderDashboard(handleQuickReviewTopic);
    }
}

function bindGlobalEvents() {
    document.getElementById("btn-sidebar-open")?.addEventListener("click", openSidebar);
    document.getElementById("btn-sidebar-close")?.addEventListener("click", closeSidebar);
    document.getElementById("hx-sidebar-backdrop")?.addEventListener("click", closeSidebar);
    document.getElementById("btn-brand-home")?.addEventListener("click", () => {
        switchSection("workspace");
        switchTab("dashboard");
    });
    document.querySelectorAll("#hx-sidebar [data-section]").forEach((btn) => {
        btn.addEventListener("click", () => switchSection(btn.dataset.section));
    });
    document.querySelectorAll("[data-section-jump]").forEach((btn) => {
        btn.addEventListener("click", () => switchSection(btn.dataset.sectionJump));
    });
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            const sidebar = document.getElementById("hx-sidebar");
            if (sidebar && !sidebar.classList.contains("is-closed")) {
                closeSidebar();
            }
        }
    });

    document.querySelectorAll("[data-tab]").forEach((btn) => {
        btn.addEventListener("click", () => {
            if (state.activeSection !== "workspace") {
                switchSection("workspace");
            }
            switchTab(btn.dataset.tab);
        });
    });

    window.addEventListener("heurix:theme-changed", () => {
        if (state.analytics && state.activeSection === "workspace" && state.activeTab === "dashboard") {
            renderDashboard(handleQuickReviewTopic);
        }
    });
    window.addEventListener("heurix:timer-prefs-changed", () => {
        if (state.activeSection === "settings") {
            renderSettingsView(timer);
        }
    });

    document.querySelectorAll("[data-toggle-guide]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const target = document.getElementById(btn.dataset.toggleGuide);
            if (!target) return;
            const isNowHidden = target.classList.toggle("hidden");
            btn.classList.toggle("is-open", !isNowHidden);
        });
    });

    document.getElementById("insight-optimal")?.addEventListener("click", (e) => {
        const pill = e.target.closest("[data-quick-study-topic]");
        if (!pill) return;
        openPreSessionModal({
            subjectId: Number(pill.dataset.quickStudySubject),
            topicId: Number(pill.dataset.quickStudyTopic),
        });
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
    document.getElementById("filter-period-group")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-period-filter]");
        if (!btn) return;
        applyPeriodFilterPreset(btn.dataset.periodFilter);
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
    document.getElementById("btn-filter-tag-mode")?.addEventListener("click", () => {
        state.filters.tag_mode = state.filters.tag_mode === "exclude" ? "include" : "exclude";
        syncTagFilterModeButton();
        if (state.filters.tag) {
            refreshFilteredViews();
        }
    });
    document.getElementById("filter-tag")?.addEventListener("change", (e) => {
        state.filters.tag = e.target.value;
        refreshFilteredViews();
    });
    document.getElementById("filter-date-from")?.addEventListener("change", (e) => {
        state.filters.date_from = e.target.value;
        inferPeriodFromDates();
        refreshFilteredViews();
    });
    document.getElementById("filter-date-to")?.addEventListener("change", (e) => {
        state.filters.date_to = e.target.value;
        inferPeriodFromDates();
        refreshFilteredViews();
    });
    document.getElementById("btn-clear-filters")?.addEventListener("click", () => {
        state.filters = {
            tracking_mode: "",
            context: "",
            subject_id: "",
            tag: "",
            tag_mode: "include",
            period: "all",
            date_from: "",
            date_to: "",
        };
        syncModeFilterButtons();
        syncPeriodFilterButtons();
        syncTagFilterModeButton();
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
                mode === "weekly"
                    ? state.analytics.ai_agency_weekly
                    : state.analytics.ai_agency_by_subject,
                state.filters.tracking_mode,
                mode === "weekly",
            );
        }
    };
    btnAiSubj?.addEventListener("click", () => setAiView("subject"));
    btnAiWeek?.addEventListener("click", () => setAiView("weekly"));

    // Toggle HU-016 Descansos (ΔE vs Fluidez)
    const btnPatEnergy = document.getElementById("break-pattern-view-energy");
    const btnPatFluency = document.getElementById("break-pattern-view-fluency");
    const setBreakPatternView = (mode) => {
        state.breakPatternChartView = mode;
        btnPatEnergy.className = `px-2 py-0.5 rounded font-medium ${mode === "energy" ? "bg-white text-gray-900 shadow-2xs" : "text-gray-500 hover:text-gray-900"}`;
        btnPatFluency.className = `px-2 py-0.5 rounded font-medium ${mode === "fluency" ? "bg-white text-gray-900 shadow-2xs" : "text-gray-500 hover:text-gray-900"}`;
        if (state.analytics?.focus_analytics?.unlocked) {
            renderBreakPatternsChart(
                state.analytics.focus_analytics.break_pattern_comparison,
                mode,
            );
        }
    };
    btnPatEnergy?.addEventListener("click", () => setBreakPatternView("energy"));
    btnPatFluency?.addEventListener("click", () => setBreakPatternView("fluency"));

    // Toggle HU-016 Eficiencia Real de Foco (Franja vs Espacio)
    const btnEffSlot = document.getElementById("focus-eff-view-slot");
    const btnEffSubj = document.getElementById("focus-eff-view-subject");
    const setFocusEffView = (mode) => {
        state.focusEffChartView = mode;
        btnEffSlot.className = `px-2 py-0.5 rounded font-medium ${mode === "slot" ? "bg-white text-gray-900 shadow-2xs" : "text-gray-500 hover:text-gray-900"}`;
        btnEffSubj.className = `px-2 py-0.5 rounded font-medium ${mode === "subject" ? "bg-white text-gray-900 shadow-2xs" : "text-gray-500 hover:text-gray-900"}`;
        if (state.analytics?.focus_analytics?.unlocked) {
            renderFocusEfficiencyChart(
                mode === "subject"
                    ? state.analytics.focus_analytics.efficiency_by_subject
                    : state.analytics.focus_analytics.efficiency_by_time_slot,
            );
        }
    };
    btnEffSlot?.addEventListener("click", () => setFocusEffView("slot"));
    btnEffSubj?.addEventListener("click", () => setFocusEffView("subject"));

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
        window.location.href = api.getSessionsCsvUrl(activeSessionFilters());
    });
    document.getElementById("btn-export-backup-json")?.addEventListener("click", () => {
        window.location.href = api.getFullBackupJsonUrl();
    });

    // Botones principales de creación
    document.getElementById("btn-open-session-flow")?.addEventListener("click", () => openSessionModal());
    document.getElementById("btn-new-subject")?.addEventListener("click", () => openSubjectModal());
    document.getElementById("btn-new-topic")?.addEventListener("click", () => openTopicModal());

    // Acciones en tabla de sesiones
    document.getElementById("sessions-table-body")?.addEventListener("click", async (e) => {
        const editBtn = e.target.closest("[data-edit-session]");
        if (editBtn) {
            const sess = state.sessions.find((s) => s.id === Number(editBtn.dataset.editSession));
            if (sess) {
                openSessionModal({
                    ...sess,
                    start_time: sess.start_time.slice(0, 5),
                    end_time: sess.end_time.slice(0, 5),
                    actual_end_time: sess.actual_end_time ? sess.actual_end_time.slice(0, 5) : null,
                    applied_topic_ids: (sess.applied_topics || []).map((t) => t.id),
                });
            }
            return;
        }
        const delBtn = e.target.closest("[data-delete-session]");
        if (delBtn) {
            if (!window.confirm("¿Eliminar esta sesión?")) return;
            try {
                await api.deleteSession(Number(delBtn.dataset.deleteSession));
                showToast("Sesión eliminada y métricas recalculadas.", "success");
                await loadAllData();
            } catch (err) {
                showToast(err.message || "Error al eliminar sesión.", "error");
            }
        }
    });

    // Acciones en Catálogo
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
                showToast("Espacio eliminado.", "success");
                await loadAllData();
            } catch (err) {
                showToast(err.message || "Error al eliminar espacio.", "error");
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

    // Gestión de #Etiquetas en Espacios y Temas (HU-025)
    document.getElementById("form-create-tag")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const nameEl = document.getElementById("new-tag-name");
        const colorEl = document.getElementById("new-tag-color");
        const name = nameEl?.value.trim() || "";
        if (!name) return;
        try {
            const created = await api.createTag({
                name,
                color: colorEl?.value || "#7aa2f7",
            });
            if (nameEl) nameEl.value = "";
            showToast(`Etiqueta #${created.slug} creada.`, "success");
            await loadAllData();
        } catch (err) {
            showToast(err.message || "No se pudo crear la etiqueta.", "error");
        }
    });

    document.getElementById("tags-catalog-container")?.addEventListener("click", async (e) => {
        const filterBtn = e.target.closest("[data-filter-by-tag]");
        if (filterBtn) {
            const slug = filterBtn.dataset.filterByTag;
            state.filters.tag = slug;
            state.filters.tag_mode = "include";
            const tagSelect = document.getElementById("filter-tag");
            if (tagSelect) tagSelect.value = slug;
            syncTagFilterModeButton();
            switchSection("workspace");
            switchTab("sessions");
            await refreshFilteredViews();
            return;
        }
        const editBtn = e.target.closest("[data-edit-tag]");
        if (editBtn) {
            const tag = state.tags.find((t) => t.id === Number(editBtn.dataset.editTag));
            if (tag) openTagModal(tag);
            return;
        }
        const delBtn = e.target.closest("[data-delete-tag]");
        if (delBtn) {
            const tag = state.tags.find((t) => t.id === Number(delBtn.dataset.deleteTag));
            if (!tag) return;
            const confirmMsg =
                tag.session_count > 0
                    ? `¿Eliminar #${tag.slug}? Está en ${tag.session_count} ${tag.session_count === 1 ? "sesión" : "sesiones"} (tus sesiones se conservan intactas).`
                    : `¿Eliminar la etiqueta #${tag.slug}?`;
            if (!window.confirm(confirmMsg)) return;
            try {
                await api.deleteTag(tag.id);
                if (state.filters.tag === tag.slug) {
                    state.filters.tag = "";
                }
                showToast(`Etiqueta #${tag.slug} eliminada.`, "success");
                await loadAllData();
            } catch (err) {
                showToast(err.message || "Error al eliminar etiqueta.", "error");
            }
        }
    });
}

async function init() {
    initCachedTheme();
    initInstantTooltips();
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
                actual_end_time: summary.actualEndTime,
                timer_mode: summary.timerMode,
                breaks_taken: summary.breaksTaken,
                break_minutes: summary.breakMinutes,
                paused_minutes: summary.pausedMinutes,
                pause_events: summary.pauseEvents,
                interruptions_count: summary.interruptionsCount,
            });
        },
    });

    bindGlobalEvents();
    bindGamificationEvents({
        onReloadAll: loadAllData,
        getTimer: () => timer,
        onMinimalModeChanged(minimalMode) {
            if (minimalMode && (state.activeSection === "profile" || state.activeSection === "shop")) {
                switchSection("workspace");
            }
        },
    });
    bindModalEvents({
        getTimer: () => timer,
        onDataMutated: loadAllData,
    });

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
