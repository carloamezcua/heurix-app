/**
 * Las 5 Visualizaciones del Espejo Analítico Visual (Principios de Munzner),
 * adaptables en vivo a los temas Tokyo Night, Obsidian y Claro Editorial.
 */

const instances = {
    optimalReview: null,
    dumbbell: null,
    aiAgency: null,
    progressLayers: null,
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

const TOKYO = {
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

function getThemeTokens() {
    return { isDark: true, ...TOKYO };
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

function truncateLabel(text, maxLen = 22) {
    if (!text || text.length <= maxLen) return text || "";
    return `${text.slice(0, maxLen - 1).trimEnd()}…`;
}

// ---------------------------------------------------------------------------
// 1. Mapa de Calor Circadiano (Energía 1–5 × Franja Horaria)
// ---------------------------------------------------------------------------

export function renderHeatmap(cells = []) {
    const container = document.getElementById("chart-heatmap-container");
    if (!container) return;

    if (!cells || cells.length === 0) {
        container.innerHTML =
            '<div class="py-12 text-center text-xs text-gray-400">Registra sesiones para revelar tu mapa circadiano de energía y Flow.</div>';
        return;
    }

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

            let mainColor;
            let subColor;
            if (t.isDark) {
                mainColor = intensity > 0.58 ? "#0f111a" : "#e5e9f0";
                subColor = intensity > 0.58 ? "rgba(15,17,26,0.75)" : "rgba(229,233,240,0.72)";
            } else {
                mainColor = intensity < 0.52 ? "#1e1b4b" : "#ffffff";
                subColor = intensity < 0.52 ? "rgba(49,46,129,0.78)" : "rgba(224,231,255,0.9)";
            }

            const tooltip = `Energía ${energy} · ${slot}\nSesiones: ${data.session_count}\nDuración media: ${data.avg_duration_minutes} min\nTasa de Flow: ${data.flow_rate_pct}%`;

            html.push(
                `<div class="heatmap-cell" style="background:${bg}" title="${tooltip}">` +
                    `<span class="font-mono-num text-[11px] font-semibold" style="color:${mainColor}">${Math.round(data.avg_duration_minutes)}m</span>` +
                    `<span class="font-mono-num text-[9px]" style="color:${subColor}">${Math.round(data.flow_rate_pct)}% Fl</span>` +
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
        ctx.fillStyle = t.isDark ? "rgba(158, 206, 106, 0.12)" : "rgba(16, 185, 129, 0.11)";
        ctx.fillRect(left, chartArea.top, width, chartArea.height);

        ctx.strokeStyle = t.isDark ? "rgba(158, 206, 106, 0.55)" : "rgba(16, 185, 129, 0.55)";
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
        ctx.fillStyle = `rgba(${t.heatmapRgb}, ${t.isDark ? "0.10" : "0.06"})`;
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

        ctx.setLineDash([]);
        ctx.fillStyle = t.refLine;
        ctx.font = `600 9px ${MONO_FAMILY}`;
        ctx.textAlign = "left";
        ctx.fillText("60%", x60 + 3, chartArea.top + 9);
        ctx.restore();
    },
};

export function renderAiAgencyChart(rows = []) {
    destroyChart("aiAgency");
    const canvas = document.getElementById("chart-ai-agency");
    toggleEmpty("empty-ai-agency", !rows || rows.length === 0);
    if (!canvas || !rows || rows.length === 0) return;

    const t = getThemeTokens();
    const fullLabels = rows.map((r) => r.label);
    const shortLabels = fullLabels.map((l) => truncateLabel(l, 20));

    instances.aiAgency = new Chart(canvas, {
        type: "bar",
        data: {
            labels: shortLabels,
            datasets: [
                {
                    label: "Nv. 0 Sin IA",
                    data: rows.map((r) => r.level_0_pct),
                    backgroundColor: t.isDark ? "#73daca" : "#059669",
                    borderRadius: 2,
                },
                {
                    label: "Nv. 1 Pistas",
                    data: rows.map((r) => r.level_1_pct),
                    backgroundColor: t.emerald,
                    borderRadius: 2,
                },
                {
                    label: "Nv. 2 Guía",
                    data: rows.map((r) => r.level_2_pct),
                    backgroundColor: t.amber,
                    borderRadius: 2,
                },
                {
                    label: "Nv. 3 Directa",
                    data: rows.map((r) => r.level_3_pct),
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
        plugins: [brainFirstLinePlugin],
    });
}

// ---------------------------------------------------------------------------
// 5. Volumen Bruto vs. Consolidado (Barras semanales apiladas en 3 capas)
// ---------------------------------------------------------------------------

export function renderProgressLayersChart(weeks = []) {
    destroyChart("progressLayers");
    const canvas = document.getElementById("chart-progress-layers");
    toggleEmpty("empty-progress-layers", !weeks || weeks.length === 0);
    if (!canvas || !weeks || weeks.length === 0) return;

    const t = getThemeTokens();

    instances.progressLayers = new Chart(canvas, {
        type: "bar",
        data: {
            labels: weeks.map((w) => w.iso_week),
            datasets: [
                {
                    label: "Consolidado / Gen.",
                    data: weeks.map((w) => w.consolidado_generativo_hours),
                    backgroundColor: t.emerald,
                    borderRadius: 3,
                },
                {
                    label: "Construcción / Guía",
                    data: weeks.map((w) => w.construccion_andamiaje_hours),
                    backgroundColor: t.amber,
                    borderRadius: 3,
                },
                {
                    label: "Pasivo / Nv. 3",
                    data: weeks.map((w) => w.pasivo_delegado_hours),
                    backgroundColor: t.rose,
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
