/**
 * Vistas dedicadas: Perfil RPG, Tienda/Inventario (Emblemas y Títulos)
 * y Ajustes (Temas UI 100 % libres, Modo Sobrio, Avisos, Respaldo y Guía rápida).
 */

import { api } from "./api.js";
import { renderHeaderGamification } from "./dashboard.js";
import { escapeHtml, showToast, state } from "./state.js";
import { applyTheme, getCommittedThemeCode } from "./theme.js";

const RARITY_STYLES = {
    comun: { label: "Común", cls: "bg-gray-100 text-gray-600 border-gray-200" },
    raro: { label: "Raro", cls: "bg-indigo-50 text-indigo-700 border-indigo-200" },
    epico: { label: "Épico", cls: "bg-amber-50 text-amber-800 border-amber-200" },
    legendario: { label: "Legendario", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
};

const BRANCH_META = {
    study: { label: "Estudio", cls: "bg-indigo-50 text-indigo-700 border-indigo-200" },
    work: { label: "Trabajo", cls: "hx-badge-work" },
    rare: { label: "Hito Raro", cls: "bg-amber-50 text-amber-800 border-amber-200" },
};

const LEDGER_SOURCE_LABELS = {
    session_daily: "Sesiones del día",
    achievement: "Logro desbloqueado",
    weekly_goal: "Meta semanal flexible",
    level_milestone: "Hito de nivel global",
    shop_purchase: "Compra en tienda",
    adjustment: "Ajuste manual",
};

const FALLBACK_THEMES = [
    {
        code: "tokyo_night",
        name: "Tokyo Night",
        description: "Paleta nocturna azul-índigo diseñada para sesiones largas con bajo deslumbramiento.",
        icon_emoji: "🌃",
        payload_json: { mode: "dark", swatches: ["#1a1b26", "#24283b", "#7aa2f7", "#9ece6a", "#e0af68"] },
    },
    {
        code: "nord_frost",
        name: "Nord Frost",
        description: "Azul ártico sobrio y frío con contraste relajado para lectura técnica sostenida.",
        icon_emoji: "❄️",
        payload_json: { mode: "dark", swatches: ["#2e3440", "#3b4252", "#88c0d0", "#a3be8c", "#ebcb8b"] },
    },
    {
        code: "gruvbox_amber",
        name: "Gruvbox Ámbar",
        description: "Oscuro cálido en tonos sepia y ámbar que reduce la luz azul en jornadas nocturnas.",
        icon_emoji: "🕯️",
        payload_json: { mode: "dark", swatches: ["#1d2021", "#282828", "#fabd2f", "#b8bb26", "#fe8019"] },
    },
    {
        code: "catppuccin_mocha",
        name: "Catppuccin Mocha",
        description: "Oscuro aterciopelado con acentos lavanda suaves y jerarquía visual serena.",
        icon_emoji: "☕",
        payload_json: { mode: "dark", swatches: ["#1e1e2e", "#313244", "#cba6f7", "#a6e3a1", "#f9e2af"] },
    },
    {
        code: "paper_daylight",
        name: "Papel Editorial",
        description: "Tema claro cálido tipo papel crema pensado para trabajar de día con luz natural.",
        icon_emoji: "📜",
        payload_json: { mode: "light", swatches: ["#f6f3ec", "#fffdf8", "#3b5bdb", "#2b8a3e", "#d97706"] },
    },
    {
        code: "obsidian_emerald",
        name: "Obsidiana Esmeralda",
        description: "Negro profundo de alto foco con acentos jade para sesiones largas de concentración.",
        icon_emoji: "💚",
        payload_json: { mode: "dark", swatches: ["#0d1110", "#151c19", "#34d399", "#10b981", "#fbbf24"] },
    },
];

function formatHoursFromMinutes(minutes) {
    return `${(Number(minutes || 0) / 60).toFixed(1)} h`;
}

function renderBranchCard(branch, accentClass, titleLabel, emoji) {
    const pct = Math.min(100, Math.max(0, Number(branch?.progress_pct || 0)));
    return `
        <div class="p-3 rounded-lg bg-gray-50 border border-gray-200 space-y-2">
            <div class="flex items-center justify-between gap-2">
                <div class="flex items-center gap-1.5">
                    <span class="text-sm leading-none">${emoji}</span>
                    <span class="text-xs font-semibold text-gray-900">${escapeHtml(titleLabel)}</span>
                </div>
                <span class="font-mono-num text-xs font-semibold px-2 py-0.5 rounded-md border ${accentClass}">
                    Nv. ${branch?.level ?? 1}
                </span>
            </div>
            <div class="h-1.5 w-full rounded-full bg-gray-200 overflow-hidden">
                <div class="h-full bg-indigo-600 rounded-full transition-all duration-300" style="width: ${pct}%"></div>
            </div>
            <div class="flex items-center justify-between text-[11px] text-gray-500 font-mono-num">
                <span>${branch?.total_xp ?? 0} XP (${Math.round(pct)}%)</span>
                <span>${formatHoursFromMinutes(branch?.total_minutes)} · ${branch?.session_count ?? 0} ses.</span>
            </div>
        </div>
    `;
}

function renderProfileIdentityAndRhythm() {
    const profile = state.profile;
    if (!profile) return;

    const emblemEl = document.getElementById("profile-emblem-large");
    const nameHeadingEl = document.getElementById("profile-display-name-heading");
    const titleBadgeEl = document.getElementById("profile-active-title-badge");
    const levelPillEl = document.getElementById("profile-global-level-pill");
    const xpMetaEl = document.getElementById("profile-global-xp-meta");
    const xpBarEl = document.getElementById("profile-global-xp-bar");
    const coinsEl = document.getElementById("profile-wallet-coins");
    const gemsEl = document.getElementById("profile-wallet-gems");
    const branchesEl = document.getElementById("profile-branches-grid");
    const equippedSummaryEl = document.getElementById("profile-equipped-summary");

    const gp = profile.global_progress;
    const emblemEmoji = profile.equipped_emblem?.icon_emoji || "🧠";
    const emblemName = profile.equipped_emblem?.name || "Mente Activa";
    const titleName = profile.equipped_title?.name || "Aprendiz Curioso";

    if (emblemEl) emblemEl.textContent = emblemEmoji;
    if (nameHeadingEl) nameHeadingEl.textContent = profile.display_name || "Explorador";
    if (titleBadgeEl) titleBadgeEl.textContent = titleName;
    if (levelPillEl) levelPillEl.textContent = `Nv. ${gp.level}`;
    if (xpMetaEl) {
        xpMetaEl.textContent = `${gp.xp_into_level} / ${gp.xp_for_next_level} XP (${Math.round(gp.progress_pct)}%) · Total ${gp.total_xp} XP`;
    }
    if (xpBarEl) xpBarEl.style.width = `${Math.min(100, gp.progress_pct)}%`;
    if (coinsEl) coinsEl.textContent = String(profile.coins_balance ?? 0);
    if (gemsEl) gemsEl.textContent = String(profile.gems_balance ?? 0);
    if (equippedSummaryEl) {
        equippedSummaryEl.textContent = `Emblema: ${emblemEmoji} ${emblemName} · Título: ${titleName}`;
    }

    if (branchesEl) {
        branchesEl.innerHTML = [
            renderBranchCard(
                profile.study_progress,
                "bg-indigo-50 text-indigo-700 border-indigo-200",
                "Rama Estudio",
                "📘",
            ),
            renderBranchCard(
                profile.work_progress,
                "hx-badge-work",
                "Rama Trabajo",
                "⚙️",
            ),
        ].join("");
    }

    const inputName = document.getElementById("profile-input-name");
    const selectGoal = document.getElementById("profile-select-weekly-goal");
    if (inputName && document.activeElement !== inputName) {
        inputName.value = profile.display_name || "Explorador";
    }
    if (selectGoal) selectGoal.value = String(profile.weekly_days_goal || 4);

    // Ritmo sostenible (semana actual, ventana 14d, heatmap 28d)
    const c = profile.consistency;
    const weekEl = document.getElementById("profile-rhythm-week");
    const rollEl = document.getElementById("profile-rhythm-14d");
    const weeksEl = document.getElementById("profile-rhythm-weeks");
    const heatmapEl = document.getElementById("profile-consistency-heatmap");

    if (weekEl) weekEl.textContent = `${c.active_days_this_week} / ${c.weekly_days_goal} d`;
    if (rollEl) rollEl.textContent = `${c.rolling_14d_active_days} / ${c.rolling_14d_total_days} d`;
    if (weeksEl) weeksEl.textContent = String(c.qualifying_iso_weeks_count);

    if (heatmapEl) {
        heatmapEl.innerHTML = (c.heatmap_28d || [])
            .map((cell) => {
                const dayNum = String(cell.day).slice(8, 10);
                const titleText = `${cell.day}: ${cell.minutes} min (${cell.sessions_count} ses.)`;
                return `<div class="hx-cal-cell hx-cal-l${cell.intensity} font-mono-num" data-hx-tip="${escapeHtml(titleText)}">${dayNum}</div>`;
            })
            .join("");
    }
}

function renderAchievementsSection() {
    const grid = document.getElementById("achievements-grid");
    const counter = document.getElementById("achievements-counter-badge");
    if (!grid) return;

    const all = state.achievements || [];
    const unlockedCount = all.filter((a) => a.unlocked).length;
    if (counter) counter.textContent = `${unlockedCount} / ${all.length} desbloqueados`;

    document.querySelectorAll("#achievements-branch-filters [data-ach-branch]").forEach((btn) => {
        const active = btn.dataset.achBranch === state.profileUi.achievementBranch;
        btn.className = active
            ? "px-2.5 py-1 rounded-md text-xs font-medium bg-indigo-600 text-white transition"
            : "px-2.5 py-1 rounded-md text-xs font-medium text-gray-600 hover:text-gray-900 transition";
    });

    const filtered =
        state.profileUi.achievementBranch === "all"
            ? all
            : all.filter((a) => a.branch === state.profileUi.achievementBranch);

    if (filtered.length === 0) {
        grid.innerHTML =
            '<div class="col-span-full py-6 text-center text-xs text-gray-400">Sin logros en esta categoría.</div>';
        return;
    }

    grid.innerHTML = filtered
        .map((ach) => {
            const branchInfo = BRANCH_META[ach.branch] || BRANCH_META.study;
            const pct = Math.min(100, Math.max(0, Number(ach.progress_pct || 0)));
            const cardBorder = ach.unlocked ? "border-emerald-300" : "border-gray-200";
            const statusPill = ach.unlocked
                ? '<span class="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">Desbloqueado</span>'
                : `<span class="text-[10px] font-mono-num px-2 py-0.5 rounded-full bg-gray-100 text-gray-500 border border-gray-200">${Math.round(pct)}%</span>`;

            return `
                <article class="p-3 rounded-lg bg-gray-50 border ${cardBorder} flex flex-col justify-between gap-2.5">
                    <div class="space-y-1.5">
                        <div class="flex items-start justify-between gap-2">
                            <div class="flex items-center gap-2 min-w-0">
                                <span class="text-lg leading-none shrink-0">${escapeHtml(ach.icon_emoji)}</span>
                                <div class="min-w-0">
                                    <h4 class="text-xs font-semibold text-gray-900 truncate">${escapeHtml(ach.name)}</h4>
                                    <span class="inline-block mt-0.5 text-[10px] font-medium px-1.5 py-0.5 rounded border ${branchInfo.cls}">${branchInfo.label}</span>
                                </div>
                            </div>
                            ${statusPill}
                        </div>
                        <p class="text-[11px] text-gray-600 leading-relaxed">${escapeHtml(ach.description)}</p>
                    </div>
                    <div class="space-y-1.5">
                        <div class="h-1.5 w-full rounded-full bg-gray-200 overflow-hidden">
                            <div class="h-full ${ach.unlocked ? "bg-emerald-500" : "bg-indigo-600"} rounded-full transition-all duration-300" style="width: ${pct}%"></div>
                        </div>
                        <div class="flex flex-wrap items-center justify-between gap-1 text-[11px]">
                            <span class="font-mono-num text-gray-500">${ach.current_value} / ${ach.target_value} ${escapeHtml(ach.unit_label)}</span>
                            <span class="font-mono-num text-gray-700 font-medium">
                                ${ach.reward_gems > 0 ? `+${ach.reward_gems} 💎` : ""}${ach.reward_title_name ? " · Título" : ""}
                            </span>
                        </div>
                    </div>
                </article>
            `;
        })
        .join("");
}

function renderShopAndInventorySection() {
    const grid = document.getElementById("shop-grid");
    const coinsEl = document.getElementById("shop-wallet-coins");
    const gemsEl = document.getElementById("shop-wallet-gems");
    if (!grid) return;

    const shop = state.shop;
    if (!shop) {
        grid.innerHTML =
            '<div class="col-span-full py-6 text-center text-xs text-gray-400">Cargando catálogo...</div>';
        return;
    }

    if (coinsEl) coinsEl.textContent = String(shop.coins_balance ?? 0);
    if (gemsEl) gemsEl.textContent = String(shop.gems_balance ?? 0);

    if (state.profileUi.shopCategory !== "emoji_badge" && state.profileUi.shopCategory !== "title") {
        state.profileUi.shopCategory = "emoji_badge";
    }

    document.querySelectorAll("#shop-category-tabs [data-shop-cat]").forEach((btn) => {
        const active = btn.dataset.shopCat === state.profileUi.shopCategory;
        btn.className = active
            ? "px-2.5 py-1 rounded-md text-xs font-medium bg-indigo-600 text-white transition"
            : "px-2.5 py-1 rounded-md text-xs font-medium text-gray-600 hover:text-gray-900 transition";
    });

    const ownedToggle = document.getElementById("shop-owned-only");
    if (ownedToggle) ownedToggle.checked = Boolean(state.profileUi.shopOwnedOnly);

    const items = (shop.items || []).filter((item) => {
        if (item.category !== state.profileUi.shopCategory) return false;
        if (state.profileUi.shopOwnedOnly && !item.owned) return false;
        return true;
    });

    if (items.length === 0) {
        grid.innerHTML =
            '<div class="col-span-full py-6 text-center text-xs text-gray-400">No hay elementos que coincidan con este filtro.</div>';
        return;
    }

    grid.innerHTML = items
        .map((item) => {
            const rarity = RARITY_STYLES[item.rarity] || RARITY_STYLES.comun;

            let primaryAction = "";
            if (item.equipped) {
                primaryAction =
                    '<span class="px-2.5 py-1 rounded-md text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">Equipado</span>';
            } else if (item.owned) {
                primaryAction = `<button type="button" data-equip-item="${escapeHtml(item.code)}" class="px-2.5 py-1 rounded-md text-[11px] font-medium bg-indigo-600 text-white hover:bg-indigo-700 transition">Equipar</button>`;
            } else if (item.unlock_source === "achievement") {
                primaryAction =
                    '<span class="px-2 py-1 rounded-md text-[11px] font-medium bg-gray-100 text-gray-500 border border-gray-200">Exclusivo por logro</span>';
            } else {
                const icon = item.currency_code === "gems" ? "💎" : "🪙";
                const disabledCls = item.can_afford
                    ? "bg-indigo-600 text-white hover:bg-indigo-700"
                    : "bg-gray-100 text-gray-400 border border-gray-200 cursor-not-allowed";
                primaryAction = `<button type="button" data-buy-item="${escapeHtml(item.code)}" ${item.can_afford ? "" : "disabled"} class="px-2.5 py-1 rounded-md text-[11px] font-medium transition ${disabledCls}">Comprar · ${item.price} ${icon}</button>`;
            }

            return `
                <article class="p-3 rounded-lg bg-gray-50 border ${item.equipped ? "border-emerald-300" : "border-gray-200"} flex flex-col justify-between gap-2.5">
                    <div class="space-y-1.5">
                        <div class="flex items-start justify-between gap-2">
                            <div class="flex items-center gap-2 min-w-0">
                                <span class="text-lg leading-none shrink-0">${escapeHtml(item.icon_emoji || "✨")}</span>
                                <h4 class="text-xs font-semibold text-gray-900 truncate">${escapeHtml(item.name)}</h4>
                            </div>
                            <span class="text-[10px] font-medium px-1.5 py-0.5 rounded border shrink-0 ${rarity.cls}">${rarity.label}</span>
                        </div>
                        <p class="text-[11px] text-gray-600 leading-relaxed">${escapeHtml(item.description)}</p>
                    </div>
                    <div class="flex items-center justify-end gap-1.5 pt-1 border-t border-gray-200">
                        ${primaryAction}
                    </div>
                </article>
            `;
        })
        .join("");
}

function renderWalletLedgerSection() {
    const tbody = document.getElementById("wallet-ledger-body");
    if (!tbody) return;
    const rows = state.walletLedger || [];
    if (rows.length === 0) {
        tbody.innerHTML =
            '<tr><td colspan="4" class="py-4 text-center text-xs text-gray-400">Sin movimientos registrados todavía.</td></tr>';
        return;
    }

    tbody.innerHTML = rows
        .map((row) => {
            const icon = row.currency_code === "gems" ? "💎" : "🪙";
            const sign = row.delta > 0 ? "+" : "";
            const deltaCls = row.delta > 0 ? "text-emerald-700" : "text-rose-600";
            const label = LEDGER_SOURCE_LABELS[row.source_type] || row.source_type;
            return `
                <tr>
                    <td class="py-1.5 px-2.5 text-gray-700">${escapeHtml(label)}</td>
                    <td class="py-1.5 px-2.5 font-mono-num text-gray-500">${escapeHtml(row.reference_key)}</td>
                    <td class="py-1.5 px-2.5 font-mono-num font-semibold text-right ${deltaCls}">${sign}${row.delta} ${icon}</td>
                    <td class="py-1.5 px-2.5 font-mono-num text-right text-gray-600">${row.balance_after} ${icon}</td>
                </tr>
            `;
        })
        .join("");
}

function renderSettingsThemesGrid() {
    const grid = document.getElementById("settings-themes-grid");
    if (!grid) return;

    const catalogThemes = (state.shop?.items || []).filter((item) => item.category === "ui_theme");
    const themes = catalogThemes.length > 0 ? catalogThemes : FALLBACK_THEMES;
    const activeCode = state.profile?.active_ui_theme_code || getCommittedThemeCode();

    grid.innerHTML = themes
        .map((theme) => {
            const isActive = theme.code === activeCode;
            const modeLabel = theme.payload_json?.mode === "light" ? "Claro" : "Oscuro";
            const swatches = Array.isArray(theme.payload_json?.swatches)
                ? theme.payload_json.swatches
                : [];
            const swatchRow = swatches
                .map(
                    (hex) =>
                        `<span class="hx-swatch-dot" style="background-color: ${escapeHtml(hex)}" title="${escapeHtml(hex)}"></span>`,
                )
                .join("");
            const statusTag = isActive
                ? '<span class="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">Activo</span>'
                : `<span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 border border-gray-200">${modeLabel}</span>`;

            return `
                <button
                    type="button"
                    class="hx-theme-card ${isActive ? "is-active" : ""}"
                    data-select-theme="${escapeHtml(theme.code)}"
                    aria-pressed="${String(isActive)}"
                >
                    <div class="w-full flex items-start justify-between gap-2">
                        <div class="flex items-center gap-2 min-w-0">
                            <span class="text-base leading-none shrink-0">${escapeHtml(theme.icon_emoji || "🎨")}</span>
                            <span class="text-xs font-semibold text-gray-900 truncate">${escapeHtml(theme.name)}</span>
                        </div>
                        ${statusTag}
                    </div>
                    <p class="text-[11px] text-gray-500 leading-snug">${escapeHtml(theme.description || "")}</p>
                    <div class="flex items-center gap-1.5 pt-0.5">${swatchRow}</div>
                </button>
            `;
        })
        .join("");
}

export function renderProfileView() {
    renderProfileIdentityAndRhythm();
    renderAchievementsSection();
}

export function renderShopView() {
    renderShopAndInventorySection();
    renderWalletLedgerSection();
}

function syncMinimalModeToggles(isMinimal) {
    const checked = Boolean(isMinimal);
    const settingsToggle = document.getElementById("settings-minimal-mode");
    const sidebarToggle = document.getElementById("sidebar-minimal-mode");
    if (settingsToggle) settingsToggle.checked = checked;
    if (sidebarToggle) sidebarToggle.checked = checked;
}

export function renderSettingsView(timer = null) {
    renderSettingsThemesGrid();

    syncMinimalModeToggles(state.profile?.minimal_mode);

    const soundToggle = document.getElementById("settings-timer-sound");
    const notifyToggle = document.getElementById("settings-timer-notify");
    const notifyStatus = document.getElementById("settings-timer-notify-status");

    if (soundToggle && timer) {
        soundToggle.checked = Boolean(timer.soundEnabled);
    }
    if (notifyToggle && timer) {
        notifyToggle.checked = Boolean(timer.notificationsEnabled);
    }
    if (notifyStatus) {
        if (typeof window === "undefined" || typeof window.Notification !== "function") {
            notifyStatus.textContent = "No soportado";
        } else if (window.Notification.permission === "denied") {
            notifyStatus.textContent = "Bloqueado en navegador";
        } else if (timer?.notificationsEnabled) {
            notifyStatus.textContent = "Activas";
        } else {
            notifyStatus.textContent = "Desactivadas";
        }
    }

    const statSubj = document.getElementById("settings-stat-subjects");
    const statTopics = document.getElementById("settings-stat-topics");
    const statSessions = document.getElementById("settings-stat-sessions");
    const statTags = document.getElementById("settings-stat-tags");
    const statHours = document.getElementById("settings-stat-hours");

    if (statSubj) statSubj.textContent = String((state.subjects || []).length);
    if (statTopics) statTopics.textContent = String((state.topics || []).length);
    if (statTags) statTags.textContent = String((state.tags || []).length);
    const totalSessions =
        state.profile?.global_progress?.session_count ??
        state.analytics?.kpis?.total_sessions ??
        (state.sessions || []).length;
    const totalMinutes = state.profile?.global_progress?.total_minutes ?? 0;
    if (statSessions) statSessions.textContent = String(totalSessions);
    if (statHours) statHours.textContent = `${(totalMinutes / 60).toFixed(1)} h`;
}

export function bindGamificationEvents({ onReloadAll, getTimer, onMinimalModeChanged }) {
    document.getElementById("form-profile-prefs")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const displayName = document.getElementById("profile-input-name")?.value.trim();
        const weeklyDaysGoal = Number(document.getElementById("profile-select-weekly-goal")?.value || 4);
        try {
            state.profile = await api.updateProfile({
                display_name: displayName || "Explorador",
                weekly_days_goal: weeklyDaysGoal,
            });
            renderHeaderGamification();
            showToast("Preferencias de perfil guardadas.", "success");
            await onReloadAll();
        } catch (err) {
            showToast(err.message || "No se pudo actualizar el perfil.", "error");
        }
    });

    const handleMinimalModeToggle = async (e) => {
        const minimalMode = Boolean(e.target.checked);
        syncMinimalModeToggles(minimalMode);
        try {
            state.profile = await api.updateProfile({ minimal_mode: minimalMode });
            syncMinimalModeToggles(state.profile?.minimal_mode);
            renderHeaderGamification();
            onMinimalModeChanged?.(minimalMode);
            showToast(
                minimalMode
                    ? "Modo Sobrio activado (Estudios 100 % analítico; tu progreso sigue guardándose)."
                    : "Modo Sobrio desactivado.",
                "info",
            );
        } catch (err) {
            syncMinimalModeToggles(!minimalMode);
            showToast(err.message || "No se pudo cambiar Modo Sobrio.", "error");
        }
    };
    document.getElementById("settings-minimal-mode")?.addEventListener("change", handleMinimalModeToggle);
    document.getElementById("sidebar-minimal-mode")?.addEventListener("change", handleMinimalModeToggle);

    document.getElementById("settings-themes-grid")?.addEventListener("click", async (e) => {
        const card = e.target.closest("[data-select-theme]");
        if (!card) return;
        const code = card.dataset.selectTheme;
        if (!code) return;
        applyTheme(code, { persistCache: true, commit: true });
        try {
            state.profile = await api.equipCosmetic(code);
            state.shop = await api.listShop();
            renderSettingsThemesGrid();
            showToast("Tema visual aplicado.", "success");
        } catch (err) {
            showToast(err.message || "No se pudo guardar el tema.", "error");
        }
    });

    document.getElementById("settings-timer-sound")?.addEventListener("change", () => {
        const timer = getTimer?.();
        if (!timer) return;
        timer.toggleSound();
        renderSettingsView(timer);
    });

    document.getElementById("btn-settings-test-sound")?.addEventListener("click", () => {
        const timer = getTimer?.();
        timer?.testSound();
    });

    document.getElementById("settings-timer-notify")?.addEventListener("change", async () => {
        const timer = getTimer?.();
        if (!timer) return;
        await timer.toggleNotifications();
        renderSettingsView(timer);
    });

    document.getElementById("btn-settings-backup-json")?.addEventListener("click", () => {
        window.location.href = api.getFullBackupJsonUrl();
    });

    document.getElementById("btn-settings-export-csv")?.addEventListener("click", () => {
        window.location.href = api.getSessionsCsvUrl({});
    });

    document.getElementById("achievements-branch-filters")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-ach-branch]");
        if (!btn) return;
        state.profileUi.achievementBranch = btn.dataset.achBranch;
        renderAchievementsSection();
    });

    document.getElementById("shop-category-tabs")?.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-shop-cat]");
        if (!btn) return;
        state.profileUi.shopCategory = btn.dataset.shopCat;
        renderShopAndInventorySection();
    });

    document.getElementById("shop-owned-only")?.addEventListener("change", (e) => {
        state.profileUi.shopOwnedOnly = Boolean(e.target.checked);
        renderShopAndInventorySection();
    });

    document.getElementById("shop-grid")?.addEventListener("click", async (e) => {
        const buyBtn = e.target.closest("[data-buy-item]");
        if (buyBtn) {
            const code = buyBtn.dataset.buyItem;
            try {
                state.shop = await api.buyCosmetic(code);
                const [profile, ledger] = await Promise.all([
                    api.getProfile(),
                    api.listWalletLedger(),
                ]);
                state.profile = profile;
                state.walletLedger = ledger;
                renderHeaderGamification();
                renderProfileView();
                renderShopView();
                showToast("Cosmético desbloqueado y añadido a tu inventario.", "success");
            } catch (err) {
                showToast(err.message || "No se pudo completar la compra.", "error");
            }
            return;
        }

        const equipBtn = e.target.closest("[data-equip-item]");
        if (equipBtn) {
            const code = equipBtn.dataset.equipItem;
            try {
                state.profile = await api.equipCosmetic(code);
                state.shop = await api.listShop();
                renderHeaderGamification();
                renderProfileView();
                renderShopView();
                showToast("Cosmético equipado.", "success");
            } catch (err) {
                showToast(err.message || "No se pudo equipar el cosmético.", "error");
            }
        }
    });
}
