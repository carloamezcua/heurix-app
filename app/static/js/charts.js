/**
 * Visualizaciones del Espejo Analítico Visual (Principios de Munzner) para Heurix,
 * alimentadas por tokens CSS (:root) para tema Tokyo Night y futuros temas dinámicos.
 */

const instances = {
    optimalReview: null,
    dumbbell: null,
    aiAgency: null,
    progressLayers: null,
    workFragmentation: null,
    workSaturation: null,
    cognitiveDebt: null,
    concentrationBands: null,
    breakPatterns: null,
    focusEfficiency: null,
};

const ACTIVITY_LABELS = {
    recuperacion_activa: "Recuperación activa",
    generativa_elaborativa: "Generativa / Feynman",
    ejemplos_resueltos: "Ejemplos resueltos",
    ejecucion_construccion: "Ejecución / Proy.",
    pasiva: "Pasiva (leer/ver)",
};

const TIME_SLOTS = ["Madrugada", "Mañana", "Tarde", "Noche"];

const FONT_FAMILY = '"Inter", system-ui, sans-serif';
const MONO_FAMILY = '"JetBrains Mono", monospace';

const TOKYO_FALLBACK = {
    grid: "rgba(65, 72, 104, 0.36)",
    tick: "#787c99",
    label: "#a9b1d6",
    tooltipBg: "#16161e",
    tooltipText: "#c0caf5",
    refLine: "#c0caf5",
    hollowFill: "#24283b",
    hollowStroke: "#a9b1d6",
    heatmapRgb: "122, 162, 247",
    accent: "#7aa2f7",
    teal: "#73daca",
    emerald: "#9ece6a",
    amber: "#e0af68",
    rose: "#f7768e",
};

function readCssToken(styles, varName, fallback) {
    const val = styles.getPropertyValue(varName).trim();
    return val || fallback;
}

function getThemeTokens() {
    const styles = window.getComputedStyle(document.documentElement);
    return {
        ...TOKYO_FALLBACK,
        grid: readCssToken(styles, "--grid-line", TOKYO_FALLBACK.grid),
        tick: readCssToken(styles, "--text-muted", TOKYO_FALLBACK.tick),
        label: readCssToken(styles, "--text-secondary", TOKYO_FALLBACK.label),
        tooltipBg: readCssToken(styles, "--tooltip-bg", TOKYO_FALLBACK.tooltipBg),
        tooltipText: readCssToken(styles, "--tooltip-text", TOKYO_FALLBACK.tooltipText),
        refLine: readCssToken(styles, "--text-primary", TOKYO_FALLBACK.refLine),
        hollowFill: readCssToken(styles, "--bg-surface", TOKYO_FALLBACK.hollowFill),
        hollowStroke: readCssToken(styles, "--text-secondary", TOKYO_FALLBACK.hollowStroke),
        heatmapRgb: readCssToken(styles, "--heatmap-rgb", TOKYO_FALLBACK.heatmapRgb),
        accent: readCssToken(styles, "--accent", TOKYO_FALLBACK.accent),
        teal: readCssToken(styles, "--teal", TOKYO_FALLBACK.teal),
        emerald: readCssToken(styles, "--emerald", TOKYO_FALLBACK.emerald),
        amber: readCssToken(styles, "--amber", TOKYO_FALLBACK.amber),
        rose: readCssToken(styles, "--rose", TOKYO_FALLBACK.rose),
    };
}

function destroyChart(key) {
    if (instances[key]) {
        instances[key].destroy();
        instances[key] = null;
    }
}

function toggleEmpty(emptyId, isEmpty) {
    const el = document.getElementById(emptyId);
    if (!el) return;
    el.classList.toggle("hidden", !isEmpty);
}

function setScrollableChartHeight(
    wrapperId,
    rowCount,
    { baseHeight = 195, rowHeight = 30, chromeHeight = 70 } = {},
) {
    const wrap = document.getElementById(wrapperId);
    if (!wrap) return;
    if (!rowCount || rowCount <= 0) {
        wrap.style.height = "100%";
        return;
    }
    const targetHeight = Math.max(baseHeight, rowCount * rowHeight + chromeHeight);
    wrap.style.height = `${targetHeight}px`;
}

function truncateLabel(text, maxLen = 22) {
    if (!text || text.length <= maxLen) return text || "";
    return `${text.slice(0, maxLen - 1).trimEnd()}…`;
}

// ---------------------------------------------------------------------------
// 1. Mapa de Calor Circadiano (Energía 1–5 × Franja Horaria)
// ---------------------------------------------------------------------------

export function renderHeatmap(cells = [], trackingMode = "") {
    const container = document.getElementById("chart-heatmap-container");
    if (!container) return;

    if (!cells || cells.length === 0) {
        container.innerHTML =
            '<div class="py-12 text-center text-xs text-gray-400">Registra sesiones para revelar tu mapa circadiano de energía y foco.</div>';
        return;
    }

    const isWork = trackingMode === "work";
    const t = getThemeTokens();
    const cellMap = new Map();
    let maxAvg = 1;
    for (const c of cells) {
        cellMap.set(`${c.energy_level}|${c.time_slot}`, c);
        if (c.avg_duration_minutes > maxAvg) maxAvg = c.avg_duration_minutes;
    }

    const html = ['<div class="heatmap-grid">'];
    html.push('<div class="heatmap-header">Energía</div>');
    for (const slot of TIME_SLOTS) {
        html.push(`<div class="heatmap-header">${slot}</div>`);
    }

    for (let energy = 5; energy >= 1; energy -= 1) {
        html.push(`<div class="heatmap-row-label font-mono-num">E${energy}</div>`);
        for (const slot of TIME_SLOTS) {
            const data = cellMap.get(`${energy}|${slot}`);
            if (!data) {
                html.push(
                    `<div class="heatmap-cell heatmap-cell-empty text-[10px] font-mono-num" title="Energía ${energy} · ${slot}: sin sesiones">—</div>`,
                );
                continue;
            }
            const intensity = Math.max(0.18, Math.min(0.92, data.avg_duration_minutes / maxAvg));
            const bg = `rgba(${t.heatmapRgb}, ${intensity.toFixed(2)})`;

            const mainColor = intensity > 0.58 ? "#0f111a" : "#e5e9f0";
            const subColor = intensity > 0.58 ? "rgba(15,17,26,0.75)" : "rgba(229,233,240,0.72)";

            const deltaLine =
                data.avg_energy_delta !== null && data.avg_energy_delta !== undefined
                    ? `\nCambio energía (ΔE): ${data.avg_energy_delta > 0 ? `+${data.avg_energy_delta}` : data.avg_energy_delta}`
                    : "";
            const rateLabel = isWork ? "Bloques profundos" : "Tasa de Flow";
            const shortRateTag = isWork ? "Prof" : "Fl";
            const tooltip = `Energía ${energy} · ${slot}\nSesiones: ${data.session_count}\nDuración media: ${data.avg_duration_minutes} min\n${rateLabel}: ${data.flow_rate_pct}%${deltaLine}`;

            html.push(
                `<div class="heatmap-cell" style="background:${bg}" title="${tooltip}">` +
                    `<span class="font-mono-num text-[11px] font-semibold" style="color:${mainColor}">${Math.round(data.avg_duration_minutes)}m</span>` +
                    `<span class="font-mono-num text-[9px]" style="color:${subColor}">${Math.round(data.flow_rate_pct)}% ${shortRateTag}</span>` +
                "</div>",
            );
        }
    }

    html.push("</div>");
    container.innerHTML = html.join("");
}

// ---------------------------------------------------------------------------
// 2. Mapa de Ventana Óptima de Repaso (Strip / Dot Plot horizontal)
// ---------------------------------------------------------------------------

const optimalWindowBandPlugin = {
    id: "optimalWindowBand",
    beforeDatasetsDraw(chart) {
        const { ctx, chartArea, scales } = chart;
        if (!chartArea || !scales.x) return;
        const t = getThemeTokens();
        const x90 = scales.x.getPixelForValue(90);
        const x65 = scales.x.getPixelForValue(65);
        const left = Math.min(x90, x65);
        const width = Math.abs(x65 - x90);

        ctx.save();
        ctx.fillStyle = "rgba(158, 206, 106, 0.12)";
        ctx.fillRect(left, chartArea.top, width, chartArea.height);

        ctx.strokeStyle = "rgba(158, 206, 106, 0.55)";
        ctx.setLineDash([4, 3]);
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(x90, chartArea.top);
        ctx.lineTo(x90, chartArea.bottom);
        ctx.moveTo(x65, chartArea.top);
        ctx.lineTo(x65, chartArea.bottom);
        ctx.stroke();

        ctx.setLineDash([]);
        ctx.fillStyle = t.emerald;
        ctx.font = `600 10px ${FONT_FAMILY}`;
        ctx.textAlign = "center";
        ctx.fillText("Ventana Óptima", left + width / 2, chartArea.top + 11);
        ctx.restore();
    },
};

export function renderOptimalReviewMap(items = [], onSelectTopic = null) {
    destroyChart("optimalReview");
    const canvas = document.getElementById("chart-optimal-review");
    const badge = document.getElementById("badge-optimal-count");

    const optimalCount = items.filter((i) => i.in_optimal_window).length;
    if (badge) {
        badge.textContent = `${optimalCount} en ventana`;
    }

    const valid = items.filter((i) => i.retrievability_pct !== null);
    toggleEmpty("empty-optimal-review", valid.length === 0);
    if (!canvas || valid.length === 0) return;

    const t = getThemeTokens();
    const subjectNames = [...new Set(valid.map((i) => i.subject_name))];
    const groupedOffsets = new Map();
    const points = valid.map((item) => {
        const rowIndex = subjectNames.indexOf(item.subject_name);
        const countSoFar = groupedOffsets.get(rowIndex) || 0;
        groupedOffsets.set(rowIndex, countSoFar + 1);
        const jitter = ((countSoFar % 3) - 1) * 0.14;
        return {
            x: item.retrievability_pct,
            y: rowIndex + jitter,
            meta: item,
        };
    });

    instances.optimalReview = new Chart(canvas, {
        type: "scatter",
        data: {
            datasets: [
                {
                    label: "Temas",
                    data: points,
                    backgroundColor: points.map((p) => p.meta.subject_color || t.accent),
                    borderColor: points.map((p) =>
                        p.meta.in_optimal_window ? t.emerald : t.hollowFill,
                    ),
                    borderWidth: points.map((p) => (p.meta.in_optimal_window ? 2.2 : 1.5)),
                    pointRadius: points.map((p) => (p.meta.in_optimal_window ? 6.5 : 5)),
                    pointHoverRadius: 8.5,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 220 },
            onHover(event, elements) {
                const target = event?.native?.target;
                if (target) {
                    target.style.cursor = elements.length > 0 && onSelectTopic ? "pointer" : "default";
                }
            },
            onClick(_event, elements) {
                if (!onSelectTopic || elements.length === 0) return;
                const point = points[elements[0].index];
                if (point?.meta) {
                    onSelectTopic(point.meta);
                }
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: t.tooltipBg,
                    titleColor: t.tooltipText,
                    bodyColor: t.tooltipText,
                    borderColor: t.grid,
                    borderWidth: 1,
                    titleFont: { family: FONT_FAMILY, size: 11, weight: "600" },
                    bodyFont: { family: MONO_FAMILY, size: 11 },
                    callbacks: {
                        title(ctx) {
                            const m = ctx[0].raw.meta;
                            return `${m.topic_name} (${m.subject_name})`;
                        },
                        label(ctx) {
                            const m = ctx.raw.meta;
                            return [
                                `Accesibilidad R: ${m.retrievability_pct}%`,
                                `Estabilidad S: ${m.stability_days} d · Δt: ${m.days_since_last_touch} d`,
                                `Insignia: ${m.mastery_tier}${m.in_optimal_window ? " · EN VENTANA" : ""}`,
                                "→ Clic para iniciar repaso de este tema",
                            ];
                        },
                    },
                },
            },
            scales: {
                x: {
                    reverse: true,
                    min: 0,
                    max: 100,
                    title: {
                        display: true,
                        text: "Accesibilidad R (%) — 100% recién visto → 0% olvido",
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    ticks: {
                        stepSize: 20,
                        callback: (val) => `${val}%`,
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
                y: {
                    min: -0.5,
                    max: Math.max(0.5, subjectNames.length - 0.5),
                    ticks: {
                        stepSize: 1,
                        callback(val) {
                            const idx = Math.round(val);
                            return Math.abs(val - idx) < 0.01 ? truncateLabel(subjectNames[idx] || "", 24) : "";
                        },
                        font: { family: FONT_FAMILY, size: 10, weight: "500" },
                        color: t.label,
                    },
                    grid: { color: t.grid },
                },
            },
        },
        plugins: [optimalWindowBandPlugin],
    });
}

// ---------------------------------------------------------------------------
// 3. Comparador "Sensación Inmediata vs. Retención Real" (Dumbbell Plot)
// ---------------------------------------------------------------------------

const dumbbellConnectorPlugin = {
    id: "dumbbellConnector",
    beforeDatasetsDraw(chart) {
        const { ctx, chartArea, scales } = chart;
        if (!chartArea || !scales.x || !scales.y) return;
        const t = getThemeTokens();

        const x60 = scales.x.getPixelForValue(60);
        const x75 = scales.x.getPixelForValue(75);
        ctx.save();
        ctx.fillStyle = `rgba(${t.heatmapRgb}, 0.10)`;
        ctx.fillRect(x60, chartArea.top, x75 - x60, chartArea.height);
        ctx.fillStyle = t.accent;
        ctx.font = `500 9px ${FONT_FAMILY}`;
        ctx.textAlign = "center";
        ctx.fillText("60–75%", (x60 + x75) / 2, chartArea.top + 10);

        const pairs = chart.config.options._dumbbellPairs || [];
        ctx.lineWidth = 2.5;
        for (const pair of pairs) {
            if (pair.fluency === null || pair.retention === null) continue;
            const yPx = scales.y.getPixelForValue(pair.yIndex);
            const xA = scales.x.getPixelForValue(pair.fluency);
            const xB = scales.x.getPixelForValue(pair.retention);
            const illusionGap = pair.fluency - pair.retention > 15;

            ctx.strokeStyle = illusionGap ? t.rose : t.emerald;
            ctx.globalAlpha = 0.72;
            ctx.beginPath();
            ctx.moveTo(xA, yPx);
            ctx.lineTo(xB, yPx);
            ctx.stroke();
        }
        ctx.restore();
    },
};

export function renderDumbbellChart(items = []) {
    destroyChart("dumbbell");
    const canvas = document.getElementById("chart-dumbbell");
    toggleEmpty("empty-dumbbell", !items || items.length === 0);
    if (!canvas || !items || items.length === 0) return;

    const t = getThemeTokens();
    const labels = items.map(
        (item) => `${ACTIVITY_LABELS[item.activity] || item.activity} (n=${item.n_sessions})`,
    );

    const fluencyPoints = [];
    const retentionPoints = [];
    const pairs = [];

    items.forEach((item, idx) => {
        if (item.fluency_rate_pct !== null) {
            fluencyPoints.push({ x: item.fluency_rate_pct, y: idx, meta: item });
        }
        if (item.delayed_retention_rate_pct !== null) {
            retentionPoints.push({ x: item.delayed_retention_rate_pct, y: idx, meta: item });
        }
        pairs.push({
            yIndex: idx,
            fluency: item.fluency_rate_pct,
            retention: item.delayed_retention_rate_pct,
        });
    });

    instances.dumbbell = new Chart(canvas, {
        type: "scatter",
        data: {
            datasets: [
                {
                    label: "○ Fluida hoy (t0)",
                    data: fluencyPoints,
                    backgroundColor: t.hollowFill,
                    borderColor: t.hollowStroke,
                    borderWidth: 2,
                    pointRadius: 5.5,
                    pointHoverRadius: 7,
                },
                {
                    label: "● Retención real (≥24h)",
                    data: retentionPoints,
                    backgroundColor: t.emerald,
                    borderColor: t.hollowFill,
                    borderWidth: 1.5,
                    pointRadius: 6,
                    pointHoverRadius: 7.5,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 220 },
            _dumbbellPairs: pairs,
            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        boxWidth: 9,
                        padding: 10,
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.label,
                    },
                },
                tooltip: {
                    backgroundColor: t.tooltipBg,
                    titleColor: t.tooltipText,
                    bodyColor: t.tooltipText,
                    borderColor: t.grid,
                    borderWidth: 1,
                    titleFont: { family: FONT_FAMILY, size: 11, weight: "600" },
                    bodyFont: { family: MONO_FAMILY, size: 11 },
                    callbacks: {
                        title(ctx) {
                            const m = ctx[0].raw.meta;
                            return ACTIVITY_LABELS[m.activity] || m.activity;
                        },
                        label(ctx) {
                            const m = ctx.raw.meta;
                            const retText =
                                m.delayed_retention_rate_pct !== null
                                    ? `${m.delayed_retention_rate_pct}% (n=${m.n_revisits} revisitas)`
                                    : "Sin revisitas ≥ 24h";
                            return [
                                `Fluida hoy: ${m.fluency_rate_pct}% (n=${m.n_sessions})`,
                                `Retención real: ${retText}`,
                            ];
                        },
                    },
                },
            },
            scales: {
                x: {
                    min: 0,
                    max: 100,
                    ticks: {
                        stepSize: 25,
                        callback: (v) => `${v}%`,
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
                y: {
                    min: -0.5,
                    max: Math.max(0.5, labels.length - 0.5),
                    ticks: {
                        stepSize: 1,
                        callback(val) {
                            const idx = Math.round(val);
                            return Math.abs(val - idx) < 0.01 ? labels[idx] || "" : "";
                        },
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.label,
                    },
                    grid: { color: t.grid },
                },
            },
        },
        plugins: [dumbbellConnectorPlugin],
    });
}

// ---------------------------------------------------------------------------
// 4. Radiografía de Agencia e IA (100% Stacked Bar + línea 60% Brain-First)
// ---------------------------------------------------------------------------

const brainFirstLinePlugin = {
    id: "brainFirstLine",
    afterDatasetsDraw(chart) {
        const { ctx, chartArea, scales } = chart;
        if (!chartArea || !scales.x) return;
        const t = getThemeTokens();
        const x60 = scales.x.getPixelForValue(60);

        ctx.save();
        ctx.strokeStyle = t.refLine;
        ctx.lineWidth = 1.4;
        ctx.setLineDash([4, 3]);
        ctx.beginPath();
        ctx.moveTo(x60, chartArea.top);
        ctx.lineTo(x60, chartArea.bottom);
        ctx.stroke();

        // Etiqueta "60%" dibujada fuera del área de barras dentro de una píldora legible
        ctx.setLineDash([]);
        ctx.font = `600 9px ${MONO_FAMILY}`;
        const labelText = "60%";
        const textWidth = ctx.measureText(labelText).width;
        const padX = 5;
        const pillW = textWidth + padX * 2;
        const pillH = 15;
        const pillX = x60 - pillW / 2;
        const pillY = Math.max(2, chartArea.top - pillH - 4);

        ctx.fillStyle = t.tooltipBg;
        ctx.strokeStyle = t.grid;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect(pillX, pillY, pillW, pillH, 4);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = t.refLine;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(labelText, x60, pillY + pillH / 2 + 0.5);
        ctx.restore();
    },
};

export function renderAiAgencyChart(rows = [], trackingMode = "", isWeekly = false) {
    destroyChart("aiAgency");
    const canvas = document.getElementById("chart-ai-agency");
    const visible = isWeekly ? (rows || []).slice(-12) : rows || [];
    toggleEmpty("empty-ai-agency", visible.length === 0);
    setScrollableChartHeight("wrap-ai-agency", visible.length, {
        baseHeight: 195,
        rowHeight: 30,
        chromeHeight: 74,
    });
    if (!canvas || visible.length === 0) return;

    const isWork = trackingMode === "work";
    const t = getThemeTokens();
    const fullLabels = visible.map((r) => `${r.label} (n=${r.session_count})`);
    const shortLabels = visible.map((r) => truncateLabel(r.label, 20));

    instances.aiAgency = new Chart(canvas, {
        type: "bar",
        data: {
            labels: shortLabels,
            datasets: [
                {
                    label: "Nv. 0 Sin IA",
                    data: visible.map((r) => r.level_0_pct),
                    backgroundColor: t.teal,
                    borderRadius: 2,
                    maxBarThickness: 24,
                },
                {
                    label: isWork ? "Nv. 1 Puntual" : "Nv. 1 Pistas",
                    data: visible.map((r) => r.level_1_pct),
                    backgroundColor: t.emerald,
                    borderRadius: 2,
                    maxBarThickness: 24,
                },
                {
                    label: isWork ? "Nv. 2 Verificado" : "Nv. 2 Guía",
                    data: visible.map((r) => r.level_2_pct),
                    backgroundColor: isWork ? t.accent : t.amber,
                    borderRadius: 2,
                    maxBarThickness: 24,
                },
                {
                    label: isWork ? "Nv. 3 Opaca" : "Nv. 3 Directa",
                    data: visible.map((r) => r.level_3_pct),
                    backgroundColor: t.rose,
                    borderRadius: 2,
                    maxBarThickness: 24,
                },
            ],
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 220 },
            layout: { padding: { top: 22 } },
            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        boxWidth: 9,
                        padding: 8,
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.label,
                    },
                },
                tooltip: {
                    backgroundColor: t.tooltipBg,
                    titleColor: t.tooltipText,
                    bodyColor: t.tooltipText,
                    borderColor: t.grid,
                    borderWidth: 1,
                    bodyFont: { family: MONO_FAMILY, size: 11 },
                    callbacks: {
                        title: (ctx) => fullLabels[ctx[0].dataIndex] || ctx[0].label,
                        label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.x}%`,
                    },
                },
            },
            scales: {
                x: {
                    stacked: true,
                    min: 0,
                    max: 100,
                    ticks: {
                        stepSize: 20,
                        callback: (v) => `${v}%`,
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
                y: {
                    stacked: true,
                    ticks: {
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.label,
                    },
                    grid: { display: false },
                },
            },
        },
        plugins: isWork ? [] : [brainFirstLinePlugin],
    });
}

// ---------------------------------------------------------------------------
// 5. Volumen Bruto vs. Consolidado (Barras semanales apiladas en 3 capas)
// ---------------------------------------------------------------------------

export function renderProgressLayersChart(weeks = []) {
    destroyChart("progressLayers");
    const canvas = document.getElementById("chart-progress-layers");
    const visible = (weeks || []).slice(-12);
    toggleEmpty("empty-progress-layers", visible.length === 0);
    if (!canvas || visible.length === 0) return;

    const t = getThemeTokens();

    instances.progressLayers = new Chart(canvas, {
        type: "bar",
        data: {
            labels: visible.map((w) => w.iso_week),
            datasets: [
                {
                    label: "Consolidado / Gen.",
                    data: visible.map((w) => w.consolidado_generativo_hours),
                    backgroundColor: t.emerald,
                    borderRadius: 3,
                    maxBarThickness: 32,
                },
                {
                    label: "Construcción / Guía",
                    data: visible.map((w) => w.construccion_andamiaje_hours),
                    backgroundColor: t.amber,
                    borderRadius: 3,
                    maxBarThickness: 32,
                },
                {
                    label: "Pasivo / Nv. 3",
                    data: visible.map((w) => w.pasivo_delegado_hours),
                    backgroundColor: t.rose,
                    borderRadius: 3,
                    maxBarThickness: 32,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 220 },
            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        boxWidth: 9,
                        padding: 8,
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.label,
                    },
                },
                tooltip: {
                    backgroundColor: t.tooltipBg,
                    titleColor: t.tooltipText,
                    bodyColor: t.tooltipText,
                    borderColor: t.grid,
                    borderWidth: 1,
                    bodyFont: { family: MONO_FAMILY, size: 11 },
                    callbacks: {
                        label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y} h`,
                    },
                },
            },
            scales: {
                x: {
                    stacked: true,
                    ticks: {
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { display: false },
                },
                y: {
                    stacked: true,
                    beginAtZero: true,
                    ticks: {
                        callback: (v) => `${v}h`,
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
            },
        },
    });
}

// ---------------------------------------------------------------------------
// 6. Trabajo — Impacto de la Fragmentación (Barras apiladas al 100%)
// ---------------------------------------------------------------------------

export function renderWorkFragmentationChart(buckets = []) {
    destroyChart("workFragmentation");
    const canvas = document.getElementById("chart-work-fragmentation");
    toggleEmpty("empty-work-fragmentation", !buckets || buckets.length === 0);
    if (!canvas || !buckets || buckets.length === 0) return;

    const t = getThemeTokens();
    const labels = buckets.map((b) => `${b.bucket_label} (n=${b.session_count})`);

    instances.workFragmentation = new Chart(canvas, {
        type: "bar",
        data: {
            labels,
            datasets: [
                {
                    label: "Fluida",
                    data: buckets.map((b) => b.fluida_pct),
                    backgroundColor: t.emerald,
                    borderRadius: 2,
                },
                {
                    label: "Retadora",
                    data: buckets.map((b) => b.retadora_pct),
                    backgroundColor: t.accent,
                    borderRadius: 2,
                },
                {
                    label: "Pesada",
                    data: buckets.map((b) => b.pesada_pct),
                    backgroundColor: t.amber,
                    borderRadius: 2,
                },
                {
                    label: "Me atoré",
                    data: buckets.map((b) => b.me_atore_pct),
                    backgroundColor: t.rose,
                    borderRadius: 2,
                },
            ],
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 220 },
            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        boxWidth: 9,
                        padding: 8,
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.label,
                    },
                },
                tooltip: {
                    backgroundColor: t.tooltipBg,
                    titleColor: t.tooltipText,
                    bodyColor: t.tooltipText,
                    borderColor: t.grid,
                    borderWidth: 1,
                    bodyFont: { family: MONO_FAMILY, size: 11 },
                    callbacks: {
                        afterTitle: (ctx) => {
                            const b = buckets[ctx[0].dataIndex];
                            if (!b || b.avg_energy_delta === null || b.avg_energy_delta === undefined) {
                                return "";
                            }
                            const sign = b.avg_energy_delta > 0 ? `+${b.avg_energy_delta}` : b.avg_energy_delta;
                            return `ΔE promedio: ${sign}`;
                        },
                        label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.x}%`,
                    },
                },
            },
            scales: {
                x: {
                    stacked: true,
                    min: 0,
                    max: 100,
                    ticks: {
                        stepSize: 20,
                        callback: (v) => `${v}%`,
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
                y: {
                    stacked: true,
                    ticks: {
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.label,
                    },
                    grid: { display: false },
                },
            },
        },
    });
}

// ---------------------------------------------------------------------------
// 7. Trabajo — Curva de Saturación y Drenaje Diario (ref. 4h y 6h)
// ---------------------------------------------------------------------------

const workSaturationLinesPlugin = {
    id: "workSaturationLines",
    beforeDatasetsDraw(chart) {
        const { ctx, chartArea, scales } = chart;
        if (!chartArea || !scales.x || !scales.y) return;
        const t = getThemeTokens();
        ctx.save();

        // Banda de alerta > 6h (saturación neurometabólica lPFC — Wiehler et al., 2022)
        const x4 = scales.x.getPixelForValue(4);
        const x6 = scales.x.getPixelForValue(6);
        if (x6 < chartArea.right) {
            ctx.fillStyle = "rgba(247, 118, 142, 0.08)";
            ctx.fillRect(Math.max(x6, chartArea.left), chartArea.top, chartArea.right - Math.max(x6, chartArea.left), chartArea.height);
        }

        // Línea horizontal en ΔE = 0 (energía estable)
        const y0 = scales.y.getPixelForValue(0);
        if (y0 >= chartArea.top && y0 <= chartArea.bottom) {
            ctx.strokeStyle = "rgba(169, 177, 214, 0.35)";
            ctx.lineWidth = 1;
            ctx.setLineDash([3, 3]);
            ctx.beginPath();
            ctx.moveTo(chartArea.left, y0);
            ctx.lineTo(chartArea.right, y0);
            ctx.stroke();
        }

        // Línea vertical en 4h (tope óptimo sostenible)
        if (x4 >= chartArea.left && x4 <= chartArea.right) {
            ctx.strokeStyle = t.emerald;
            ctx.lineWidth = 1.3;
            ctx.setLineDash([4, 3]);
            ctx.beginPath();
            ctx.moveTo(x4, chartArea.top);
            ctx.lineTo(x4, chartArea.bottom);
            ctx.stroke();
            ctx.setLineDash([]);
            ctx.fillStyle = t.emerald;
            ctx.font = `600 9px ${MONO_FAMILY}`;
            ctx.textAlign = "left";
            ctx.fillText("4h tope", x4 + 3, chartArea.top - 5);
        }

        // Línea vertical en 6h (zona de saturación)
        if (x6 >= chartArea.left && x6 <= chartArea.right) {
            ctx.strokeStyle = t.rose;
            ctx.lineWidth = 1.2;
            ctx.setLineDash([4, 3]);
            ctx.beginPath();
            ctx.moveTo(x6, chartArea.top);
            ctx.lineTo(x6, chartArea.bottom);
            ctx.stroke();
            ctx.setLineDash([]);
            ctx.fillStyle = t.rose;
            ctx.font = `600 9px ${MONO_FAMILY}`;
            ctx.textAlign = "left";
            ctx.fillText("6h sat.", x6 + 3, chartArea.top - 5);
        }

        ctx.restore();
    },
};

export function renderWorkSaturationChart(days = [], trackingMode = "") {
    destroyChart("workSaturation");
    const canvas = document.getElementById("chart-work-saturation");
    const valid = (days || []).filter(
        (d) => d.avg_energy_delta !== null && d.avg_energy_delta !== undefined,
    );
    toggleEmpty("empty-work-saturation", valid.length === 0);
    if (!canvas || valid.length === 0) return;

    const t = getThemeTokens();
    const maxHours = Math.max(6.5, ...valid.map((d) => d.total_work_hours + 0.5));
    const xAxisTitle =
        trackingMode === "work"
            ? "Horas acumuladas de trabajo en el día"
            : trackingMode === "study"
                ? "Horas acumuladas de estudio en el día"
                : "Horas acumuladas en el día";

    const points = valid.map((d) => ({
        x: d.total_work_hours,
        y: d.avg_energy_delta,
        meta: d,
    }));

    const pointColors = valid.map((d) => {
        if (d.drain_or_stuck_rate_pct >= 50 || d.avg_energy_delta <= -1.5) return t.rose;
        if (d.drain_or_stuck_rate_pct > 0 || d.avg_energy_delta < 0) return t.amber;
        return t.emerald;
    });

    instances.workSaturation = new Chart(canvas, {
        type: "scatter",
        data: {
            datasets: [
                {
                    label: "Jornadas",
                    data: points,
                    backgroundColor: pointColors,
                    borderColor: "#16161e",
                    borderWidth: 1.2,
                    pointRadius: valid.map((d) => Math.min(9, 4.5 + d.session_count * 1.1)),
                    pointHoverRadius: 9,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 220 },
            layout: { padding: { top: 18 } },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: t.tooltipBg,
                    titleColor: t.tooltipText,
                    bodyColor: t.tooltipText,
                    borderColor: t.grid,
                    borderWidth: 1,
                    bodyFont: { family: MONO_FAMILY, size: 11 },
                    callbacks: {
                        title: (ctx) => {
                            const m = ctx[0].raw.meta;
                            return `${m.session_date} (${m.session_count} ses.)`;
                        },
                        label: (ctx) => {
                            const m = ctx.raw.meta;
                            const sign = m.avg_energy_delta > 0 ? `+${m.avg_energy_delta}` : m.avg_energy_delta;
                            return [
                                `Total del día: ${m.total_work_hours}h (${m.deep_hours}h prof./cons.)`,
                                `ΔE diario promedio: ${sign}`,
                                `Pesada / Me atoré: ${m.drain_or_stuck_rate_pct}%`,
                            ];
                        },
                    },
                },
            },
            scales: {
                x: {
                    min: 0,
                    max: Math.ceil(maxHours),
                    title: {
                        display: true,
                        text: xAxisTitle,
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    ticks: {
                        stepSize: 1,
                        callback: (v) => `${v}h`,
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
                y: {
                    min: -3,
                    max: 2,
                    title: {
                        display: true,
                        text: "ΔE promedio (final − inicial)",
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    ticks: {
                        stepSize: 1,
                        callback: (v) => (v > 0 ? `+${v}` : String(v)),
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
            },
        },
        plugins: [workSaturationLinesPlugin],
    });
}

// ---------------------------------------------------------------------------
// 8. Estudio — Deuda Cognitiva y Brecha de Procesamiento por Rol de IA (HU-008)
// ---------------------------------------------------------------------------

const AI_DESIGN_SHORT_LABELS = {
    sin_ia: "Sin IA",
    tutor_andamiaje: "Tutor / Andamiaje",
    co_disenador: "Co-diseñador",
    evaluador_socratico: "Socrático",
    generacion_automatica: "Generación auto.",
};

export function renderCognitiveDebtChart(summary = null) {
    destroyChart("cognitiveDebt");
    const canvas = document.getElementById("chart-cognitive-debt");
    const rows = summary?.by_ai_design_mode || [];
    toggleEmpty("empty-cognitive-debt", rows.length === 0);
    if (!canvas || rows.length === 0) return;

    const t = getThemeTokens();
    const labels = rows.map(
        (r) => `${AI_DESIGN_SHORT_LABELS[r.ai_design_mode] || r.ai_design_mode} (n=${r.n_sessions})`,
    );

    instances.cognitiveDebt = new Chart(canvas, {
        type: "bar",
        data: {
            labels,
            datasets: [
                {
                    label: "Extracción esforzada",
                    data: rows.map((r) => r.extraccion_pct),
                    backgroundColor: t.emerald,
                    borderRadius: 2,
                },
                {
                    label: "Reconocimiento fluido",
                    data: rows.map((r) => r.reconocimiento_pct),
                    backgroundColor: t.amber,
                    borderRadius: 2,
                },
                {
                    label: "Copia pasiva",
                    data: rows.map((r) => r.copia_pasiva_pct),
                    backgroundColor: t.rose,
                    borderRadius: 2,
                },
            ],
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 220 },
            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        boxWidth: 10,
                        boxHeight: 10,
                        padding: 10,
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.label,
                    },
                },
                tooltip: {
                    backgroundColor: t.tooltipBg,
                    titleColor: t.tooltipText,
                    bodyColor: t.tooltipText,
                    borderColor: t.grid,
                    borderWidth: 1,
                    bodyFont: { family: MONO_FAMILY, size: 11 },
                    callbacks: {
                        afterBody(items) {
                            const row = rows[items[0].dataIndex];
                            const lines = [
                                `Deuda media: ${row.avg_debt_score}/100`,
                                `Brecha intención→proc.: ${row.intention_gap_rate_pct}%`,
                            ];
                            if (row.delayed_retention_rate_pct !== null) {
                                lines.push(`Retención ≥24h: ${row.delayed_retention_rate_pct}%`);
                            }
                            return lines;
                        },
                    },
                },
            },
            scales: {
                x: {
                    stacked: true,
                    min: 0,
                    max: 100,
                    ticks: {
                        callback: (v) => `${v}%`,
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
                y: {
                    stacked: true,
                    ticks: {
                        font: { family: FONT_FAMILY, size: 10, weight: "500" },
                        color: t.label,
                    },
                    grid: { display: false },
                },
            },
        },
    });
}

// ---------------------------------------------------------------------------
// 9. HU-016 — Franja de Concentración Extrema (1.ª distracción vs. 1.er descanso)
// ---------------------------------------------------------------------------

export function renderConcentrationBandsChart(bands = []) {
    destroyChart("concentrationBands");
    const canvas = document.getElementById("chart-concentration-bands");
    const hasValues =
        Array.isArray(bands) &&
        bands.length > 0 &&
        bands.some((b) => b.first_distraction_count > 0 || b.first_break_count > 0);
    toggleEmpty("empty-concentration-bands", !hasValues);
    if (!canvas || !hasValues) return;

    const t = getThemeTokens();
    instances.concentrationBands = new Chart(canvas, {
        type: "bar",
        data: {
            labels: bands.map((b) => b.band_label),
            datasets: [
                {
                    label: "1.ª distracción / pausa",
                    data: bands.map((b) => b.first_distraction_count),
                    backgroundColor: t.rose,
                    borderRadius: 3,
                },
                {
                    label: "1.er descanso planeado",
                    data: bands.map((b) => b.first_break_count),
                    backgroundColor: t.teal,
                    borderRadius: 3,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 220 },
            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        boxWidth: 9,
                        padding: 8,
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.label,
                    },
                },
                tooltip: {
                    backgroundColor: t.tooltipBg,
                    titleColor: t.tooltipText,
                    bodyColor: t.tooltipText,
                    borderColor: t.grid,
                    borderWidth: 1,
                    bodyFont: { family: MONO_FAMILY, size: 11 },
                    callbacks: {
                        label: (ctx) => {
                            const b = bands[ctx.dataIndex];
                            if (!b) return `${ctx.dataset.label}: ${ctx.parsed.y}`;
                            const pct =
                                ctx.datasetIndex === 0
                                    ? b.first_distraction_pct
                                    : b.first_break_pct;
                            return `${ctx.dataset.label}: ${ctx.parsed.y} ses. (${pct}%)`;
                        },
                    },
                },
            },
            scales: {
                x: {
                    ticks: {
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { display: false },
                },
                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0,
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
            },
        },
    });
}

// ---------------------------------------------------------------------------
// 10. HU-016 — Descansos vs. Corrido y Cortes (toggle ΔE | Fluidez)
// ---------------------------------------------------------------------------

const zeroVerticalLinePlugin = {
    id: "zeroVerticalLine",
    beforeDatasetsDraw(chart) {
        const { ctx, chartArea, scales } = chart;
        if (!chartArea || !scales.x) return;
        const t = getThemeTokens();
        const x0 = scales.x.getPixelForValue(0);
        if (x0 < chartArea.left || x0 > chartArea.right) return;
        ctx.save();
        ctx.strokeStyle = t.refLine;
        ctx.lineWidth = 1.1;
        ctx.setLineDash([3, 3]);
        ctx.beginPath();
        ctx.moveTo(x0, chartArea.top);
        ctx.lineTo(x0, chartArea.bottom);
        ctx.stroke();
        ctx.restore();
    },
};

export function renderBreakPatternsChart(rows = [], viewMode = "energy") {
    destroyChart("breakPatterns");
    const canvas = document.getElementById("chart-break-patterns");
    const emptyEl = document.getElementById("empty-break-patterns");

    const isEnergy = viewMode !== "fluency";
    const activeRows = isEnergy
        ? (rows || []).filter(
              (r) => r.avg_energy_delta !== null && r.avg_energy_delta !== undefined,
          )
        : rows || [];

    if (emptyEl) {
        emptyEl.textContent =
            isEnergy && (rows || []).length > 0 && activeRows.length === 0
                ? "Sin energía final (ΔE) en este filtro. Cambia a 'Fluidez' o captura energía post-sesión."
                : "Sin datos de energía o descansos suficientes en este filtro.";
    }
    toggleEmpty("empty-break-patterns", activeRows.length === 0);
    if (!canvas || activeRows.length === 0) return;

    const t = getThemeTokens();
    const labels = activeRows.map((r) => `${r.label} (n=${r.session_count})`);
    const values = activeRows.map((r) => (isEnergy ? r.avg_energy_delta : r.fluida_pct));
    const colors = activeRows.map((r) => {
        if (isEnergy) {
            if (r.avg_energy_delta >= 0) return t.emerald;
            if (r.avg_energy_delta > -1) return t.amber;
            return t.rose;
        }
        if (r.fluida_pct >= 60) return t.emerald;
        if (r.fluida_pct >= 35) return t.accent;
        return t.amber;
    });

    const maxAbsDelta = isEnergy
        ? Math.max(2.0, ...activeRows.map((r) => Math.abs(r.avg_energy_delta) + 0.3))
        : 100;
    const xBound = isEnergy ? Math.ceil(maxAbsDelta * 2) / 2 : 100;

    instances.breakPatterns = new Chart(canvas, {
        type: "bar",
        data: {
            labels,
            datasets: [
                {
                    label: isEnergy ? "ΔE promedio" : "% Fluida",
                    data: values,
                    backgroundColor: colors,
                    borderRadius: 3,
                },
            ],
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 220 },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: t.tooltipBg,
                    titleColor: t.tooltipText,
                    bodyColor: t.tooltipText,
                    borderColor: t.grid,
                    borderWidth: 1,
                    bodyFont: { family: MONO_FAMILY, size: 11 },
                    callbacks: {
                        label: (ctx) => {
                            const r = activeRows[ctx.dataIndex];
                            if (!r) return "";
                            const lines = [];
                            if (r.avg_energy_delta !== null && r.avg_energy_delta !== undefined) {
                                const sign = r.avg_energy_delta > 0 ? `+${r.avg_energy_delta}` : r.avg_energy_delta;
                                lines.push(`ΔE medio: ${sign}`);
                            }
                            lines.push(`Fluidez: ${r.fluida_pct}%`);
                            lines.push(`Foco neto medio: ${r.avg_net_minutes}m`);
                            if (r.avg_focus_efficiency_pct !== null && r.avg_focus_efficiency_pct !== undefined) {
                                lines.push(`Ratio de foco: ${r.avg_focus_efficiency_pct}%`);
                            }
                            lines.push(`Sesiones: n=${r.session_count}`);
                            return lines;
                        },
                    },
                },
            },
            scales: {
                x: {
                    min: isEnergy ? -xBound : 0,
                    max: isEnergy ? xBound : 100,
                    ticks: {
                        stepSize: isEnergy ? 1 : 25,
                        callback: (v) => (isEnergy ? (v > 0 ? `+${v}` : String(v)) : `${v}%`),
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
                y: {
                    ticks: {
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.label,
                    },
                    grid: { display: false },
                },
            },
        },
        plugins: isEnergy ? [zeroVerticalLinePlugin] : [],
    });
}

// ---------------------------------------------------------------------------
// 11. HU-016 — Eficiencia Real de Foco (Franja | Espacio)
// ---------------------------------------------------------------------------

export function renderFocusEfficiencyChart(rows = []) {
    destroyChart("focusEfficiency");
    const canvas = document.getElementById("chart-focus-efficiency");
    const visible = rows || [];
    toggleEmpty("empty-focus-efficiency", visible.length === 0);
    setScrollableChartHeight("wrap-focus-efficiency", visible.length, {
        baseHeight: 195,
        rowHeight: 28,
        chromeHeight: 42,
    });
    if (!canvas || visible.length === 0) return;

    const t = getThemeTokens();
    const fullLabels = visible.map((r) => `${r.label} (n=${r.session_count})`);
    const shortLabels = visible.map((r) => truncateLabel(r.label, 18));

    instances.focusEfficiency = new Chart(canvas, {
        type: "bar",
        data: {
            labels: shortLabels,
            datasets: [
                {
                    label: "Ratio de foco",
                    data: visible.map((r) => r.avg_focus_efficiency_pct),
                    backgroundColor: visible.map((r) => {
                        if (r.avg_focus_efficiency_pct >= 85) return t.emerald;
                        if (r.avg_focus_efficiency_pct >= 70) return t.accent;
                        return t.amber;
                    }),
                    borderRadius: 3,
                    maxBarThickness: 22,
                },
            ],
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 220 },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: t.tooltipBg,
                    titleColor: t.tooltipText,
                    bodyColor: t.tooltipText,
                    borderColor: t.grid,
                    borderWidth: 1,
                    bodyFont: { family: MONO_FAMILY, size: 11 },
                    callbacks: {
                        title: (ctx) => fullLabels[ctx[0].dataIndex] || ctx[0].label,
                        label: (ctx) => {
                            const r = visible[ctx.dataIndex];
                            if (!r) return `${ctx.parsed.x}%`;
                            return [
                                `Ratio de foco: ${r.avg_focus_efficiency_pct}%`,
                                `Foco neto medio: ${r.avg_net_minutes}m`,
                                `Descanso medio: ${r.avg_break_minutes}m`,
                                `Pausa media: ${r.avg_paused_minutes}m`,
                            ];
                        },
                    },
                },
            },
            scales: {
                x: {
                    min: 0,
                    max: 100,
                    ticks: {
                        stepSize: 25,
                        callback: (v) => `${v}%`,
                        font: { family: MONO_FAMILY, size: 10 },
                        color: t.tick,
                    },
                    grid: { color: t.grid },
                },
                y: {
                    ticks: {
                        font: { family: FONT_FAMILY, size: 10 },
                        color: t.label,
                    },
                    grid: { display: false },
                },
            },
        },
    });
}
