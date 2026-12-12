/**
 * Gestor ligero de temas dinámicos de Heurix (HU-010).
 * Aplica tokens CSS vía `html[data-theme]` con caché anti-parpadeo en localStorage
 * y soporte de vista previa temporal reversible para la Tienda.
 */

export const THEME_STORAGE_KEY = "heurix_ui_theme_v1";
export const DEFAULT_THEME_CODE = "tokyo_night";

export const THEME_META_COLORS = {
    tokyo_night: "#1a1b26",
    nord_frost: "#2e3440",
    gruvbox_amber: "#1d2021",
    catppuccin_mocha: "#1e1e2e",
    paper_daylight: "#f6f3ec",
    obsidian_emerald: "#0d1110",
};

let committedThemeCode = DEFAULT_THEME_CODE;
let previewThemeCode = null;

function normalizeThemeCode(code) {
    if (typeof code === "string" && Object.hasOwn(THEME_META_COLORS, code)) {
        return code;
    }
    return DEFAULT_THEME_CODE;
}

function applyDomTheme(code) {
    const safeCode = normalizeThemeCode(code);
    const root = document.documentElement;
    if (safeCode === DEFAULT_THEME_CODE) {
        root.removeAttribute("data-theme");
    } else {
        root.dataset.theme = safeCode;
    }
    const metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) {
        metaTheme.setAttribute("content", THEME_META_COLORS[safeCode]);
    }
    return safeCode;
}

function notifyThemeChanged(themeCode, isPreview) {
    window.dispatchEvent(
        new CustomEvent("heurix:theme-changed", {
            detail: { themeCode, isPreview },
        }),
    );
}

export function initCachedTheme() {
    try {
        const cached = window.localStorage.getItem(THEME_STORAGE_KEY);
        const safeCode = normalizeThemeCode(cached);
        committedThemeCode = safeCode;
        previewThemeCode = null;
        applyDomTheme(safeCode);
        return safeCode;
    } catch {
        return DEFAULT_THEME_CODE;
    }
}

export function applyTheme(code, { persistCache = true, commit = true } = {}) {
    const safeCode = applyDomTheme(code);
    if (commit) {
        committedThemeCode = safeCode;
        previewThemeCode = null;
    }
    if (persistCache) {
        try {
            window.localStorage.setItem(THEME_STORAGE_KEY, safeCode);
        } catch {
            // Ignorar cuotas de almacenamiento restringidas
        }
    }
    notifyThemeChanged(safeCode, !commit);
    return safeCode;
}

export function previewTheme(code) {
    const safeCode = applyDomTheme(code);
    previewThemeCode = safeCode;
    notifyThemeChanged(safeCode, true);
    return safeCode;
}

export function restoreActiveTheme() {
    previewThemeCode = null;
    const safeCode = applyDomTheme(committedThemeCode);
    notifyThemeChanged(safeCode, false);
    return safeCode;
}

export function isPreviewingTheme() {
    return previewThemeCode !== null && previewThemeCode !== committedThemeCode;
}

export function getPreviewThemeCode() {
    return previewThemeCode;
}

export function getCommittedThemeCode() {
    return committedThemeCode;
}
