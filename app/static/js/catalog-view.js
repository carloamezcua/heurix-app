/**
 * Renderizado del Catálogo de Materias / Proyectos y Temas / Hitos (Jerarquía 3 niveles).
 */

import {
    CONTEXT_ORDER,
    escapeHtml,
    getSubjectTrackingMode,
    getTopicsForSubject,
    state,
} from "./state.js";

export function renderCatalog() {
    const container = document.getElementById("catalog-container");
    if (!container) return;

    if (state.subjects.length === 0) {
        container.innerHTML =
            '<div class="hx-card p-8 text-center space-y-2">' +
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
                const bfText =
                    subj.brain_first_rate_pct !== null ? `${subj.brain_first_rate_pct}% BF` : "— BF";
                const modePill = isWork
                    ? '<span class="hx-badge-work text-[10px] font-medium px-1.5 py-0.5 rounded">Trabajo</span>'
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
                                  const optBadge =
                                      !isWork && t.in_optimal_window
                                          ? '<span class="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">Ventana Óptima</span>'
                                          : "";
                                  const tierBadge = isWork
                                      ? '<span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">Hito</span>'
                                      : `<span class="tier-badge tier-${escapeHtml(t.mastery_tier)}">${escapeHtml(t.mastery_tier.replace("_", " "))}</span>`;
                                  const rText =
                                      t.retrievability_pct !== null ? `R ${t.retrievability_pct}%` : "Nuevo";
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
                    <div class="hx-card overflow-hidden">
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

export function renderTagsCatalog() {
    const container = document.getElementById("tags-catalog-container");
    if (!container) return;

    if (!state.tags || state.tags.length === 0) {
        container.innerHTML =
            '<p class="text-xs text-gray-400">Aún no tienes #etiquetas creadas. Úsalas para formato o contexto transversal (<code>#clase</code>, <code>#udemy</code>, <code>#reunion</code>, <code>#disperso</code>) sin contaminar tus temas.</p>';
        return;
    }

    const cards = state.tags
        .map((t) => {
            const countLabel = `${t.session_count} ${t.session_count === 1 ? "ses." : "ses."}`;
            return `
                <div class="px-3 py-2 rounded-lg bg-gray-50/70 border border-gray-200 flex items-center justify-between gap-2 hover:bg-gray-50 transition">
                    <button
                        type="button"
                        class="flex items-center gap-2 min-w-0 text-left group"
                        data-filter-by-tag="${escapeHtml(t.slug)}"
                        data-hx-tip="Ver sesiones filtradas por #${escapeHtml(t.slug)}"
                    >
                        <span class="w-2.5 h-2.5 rounded-full shrink-0" style="background:${escapeHtml(t.color || "#7aa2f7")}"></span>
                        <span class="font-mono-num text-xs font-semibold text-gray-900 group-hover:text-indigo-700 truncate">#${escapeHtml(t.slug)}</span>
                        <span class="font-mono-num text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 border border-gray-200 shrink-0">${countLabel}</span>
                    </button>
                    <div class="flex items-center gap-2 text-[11px] shrink-0">
                        <button type="button" class="text-indigo-600 hover:text-indigo-900 font-medium" data-edit-tag="${t.id}">Editar / Fusionar</button>
                        <button type="button" class="text-rose-600 hover:text-rose-900 font-medium" data-delete-tag="${t.id}">Eliminar</button>
                    </div>
                </div>
            `;
        })
        .join("");

    container.innerHTML = `<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">${cards}</div>`;
}
