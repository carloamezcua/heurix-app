/**
 * Cliente HTTP centralizado para Heurix API.
 * Ningún otro módulo JS construye rutas /api/* directamente.
 */

function buildQueryString(params = {}) {
    const search = new URLSearchParams();
    for (const [key, value] of Object.entries(params)) {
        if (value !== undefined && value !== null && value !== "") {
            search.set(key, String(value));
        }
    }
    const qs = search.toString();
    return qs ? `?${qs}` : "";
}

function extractErrorMessage(payload, fallback) {
    if (!payload) return fallback;
    if (typeof payload.detail === "string") return payload.detail;
    if (Array.isArray(payload.detail) && payload.detail.length > 0) {
        return payload.detail
            .map((item) => {
                const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : "";
                return field ? `${field}: ${item.msg}` : item.msg;
            })
            .join(" · ");
    }
    return fallback;
}

async function request(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (options.body !== undefined && !headers["Content-Type"]) {
        headers["Content-Type"] = "application/json";
    }

    const response = await fetch(path, { ...options, headers });

    if (response.status === 204) {
        return null;
    }

    const contentType = response.headers.get("content-type") || "";
    const isJson = contentType.includes("application/json");
    const data = isJson ? await response.json() : await response.text();

    if (!response.ok) {
        const msg = extractErrorMessage(
            isJson ? data : null,
            `Error HTTP ${response.status}`,
        );
        const error = new Error(msg);
        error.status = response.status;
        error.payload = data;
        throw error;
    }

    return data;
}

export const api = {
    getHealth() {
        return request("/api/health");
    },

    // Materias
    listSubjects() {
        return request("/api/subjects");
    },
    getSubject(subjectId) {
        return request(`/api/subjects/${subjectId}`);
    },
    createSubject(payload) {
        return request("/api/subjects", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    updateSubject(subjectId, payload) {
        return request(`/api/subjects/${subjectId}`, {
            method: "PUT",
            body: JSON.stringify(payload),
        });
    },
    deleteSubject(subjectId) {
        return request(`/api/subjects/${subjectId}`, { method: "DELETE" });
    },

    // Temas
    listTopics(subjectId = null) {
        return request(`/api/topics${buildQueryString({ subject_id: subjectId })}`);
    },
    getTopic(topicId) {
        return request(`/api/topics/${topicId}`);
    },
    createTopic(payload) {
        return request("/api/topics", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    updateTopic(topicId, payload) {
        return request(`/api/topics/${topicId}`, {
            method: "PUT",
            body: JSON.stringify(payload),
        });
    },
    deleteTopic(topicId) {
        return request(`/api/topics/${topicId}`, { method: "DELETE" });
    },
    getTopicRecallStatus(topicId) {
        return request(`/api/topics/${topicId}/recall-status`);
    },
    mergeTopics(targetTopicId, sourceTopicId) {
        return request(`/api/topics/${targetTopicId}/merge`, {
            method: "POST",
            body: JSON.stringify({ source_topic_id: sourceTopicId }),
        });
    },

    // Sesiones
    listSessions(filters = {}) {
        return request(`/api/sessions${buildQueryString(filters)}`);
    },
    getSessionsSummary(filters = {}) {
        return request(`/api/sessions/summary${buildQueryString(filters)}`);
    },
    getLatestSessionNote(subjectId, topicId = null, { signal } = {}) {
        return request(
            `/api/sessions/latest-note${buildQueryString({
                subject_id: subjectId,
                topic_id: topicId,
            })}`,
            { signal },
        );
    },
    getSession(sessionId) {
        return request(`/api/sessions/${sessionId}`);
    },
    previewSession(payload, { signal } = {}) {
        return request("/api/sessions/preview", {
            method: "POST",
            body: JSON.stringify(payload),
            signal,
        });
    },
    createSession(payload) {
        return request("/api/sessions", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    updateSession(sessionId, payload) {
        return request(`/api/sessions/${sessionId}`, {
            method: "PUT",
            body: JSON.stringify(payload),
        });
    },
    deleteSession(sessionId) {
        return request(`/api/sessions/${sessionId}`, { method: "DELETE" });
    },
    getSessionsCsvUrl(filters = {}) {
        return `/api/sessions/export/csv${buildQueryString(filters)}`;
    },
    getFullBackupJsonUrl() {
        return "/api/sessions/export/backup";
    },

    // Etiquetas
    listTags() {
        return request("/api/tags");
    },
    createTag(payload) {
        return request("/api/tags", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    },
    updateTag(tagId, payload) {
        return request(`/api/tags/${tagId}`, {
            method: "PUT",
            body: JSON.stringify(payload),
        });
    },
    deleteTag(tagId) {
        return request(`/api/tags/${tagId}`, { method: "DELETE" });
    },

    // Analítica
    getAnalyticsSummary(filters = {}) {
        return request(`/api/analytics/summary${buildQueryString(filters)}`);
    },

    // Gamificación Ética y Perfil RPG (HU-010)
    getProfile() {
        return request("/api/profile");
    },
    updateProfile(payload) {
        return request("/api/profile", {
            method: "PUT",
            body: JSON.stringify(payload),
        });
    },
    listAchievements() {
        return request("/api/achievements");
    },
    listShop() {
        return request("/api/shop");
    },
    buyCosmetic(itemCode) {
        return request(`/api/shop/${encodeURIComponent(itemCode)}/buy`, {
            method: "POST",
        });
    },
    equipCosmetic(itemCode) {
        return request(`/api/inventory/${encodeURIComponent(itemCode)}/equip`, {
            method: "POST",
        });
    },
    listWalletLedger(limit = 30) {
        return request(`/api/wallet/ledger${buildQueryString({ limit })}`);
    },
};
