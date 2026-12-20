/**
 * Motor Dual de Tiempo de Heurix:
 * - Pomodoro (25 min) con transición sin fricción a Flow (pomodoro_to_flow)
 * - Cronómetro Libre (free_stopwatch)
 * - Persistencia en localStorage (resistente a recargas F5)
 * - Título dinámico en pestaña del navegador y descarte rápido
 */

const POMODORO_SECONDS = 25 * 60;
const BREAK_SECONDS = 5 * 60;
const PAUSE_INTERRUPTION_THRESHOLD_SECONDS = 30;
const APP_BRAND_NAME = "Heurix";
const TIMER_STORAGE_KEY = "heurix_active_timer_v1";
const TIMER_SOUND_STORAGE_KEY = "heurix_timer_sound_enabled_v1";
const TIMER_NOTIFY_STORAGE_KEY = "heurix_timer_notify_enabled_v1";
const DEFAULT_DOC_TITLE = "Heurix — Espejo Analítico para Estudio y Trabajo Intelectual";
const MAX_RESTORE_GAP_SECONDS = 8 * 3600;

function pad2(num) {
    return String(num).padStart(2, "0");
}

function formatClock(totalSeconds) {
    const clamped = Math.max(0, Math.floor(totalSeconds));
    const hours = Math.floor(clamped / 3600);
    const mins = Math.floor((clamped % 3600) / 60);
    const secs = clamped % 60;
    if (hours > 0) {
        return `${pad2(hours)}:${pad2(mins)}:${pad2(secs)}`;
    }
    return `${pad2(mins)}:${pad2(secs)}`;
}

function formatTimeHHMM(dt) {
    return `${pad2(dt.getHours())}:${pad2(dt.getMinutes())}`;
}

function formatLocalDate(dt) {
    return `${dt.getFullYear()}-${pad2(dt.getMonth() + 1)}-${pad2(dt.getDate())}`;
}

export class DualStudyTimer {
    constructor({ onFinish, onRequestStart, onToast }) {
        this.onFinish = onFinish;
        this.onRequestStart = onRequestStart || null;
        this.onToast = onToast || (() => {});

        this.mode = "pomodoro"; // "pomodoro" | "pomodoro_to_flow" | "free_stopwatch"
        this.status = "idle"; // "idle" | "running" | "paused" | "break"
        this.intervalId = null;

        this.elapsedSeconds = 0;
        this.breakSeconds = 0;
        this.pausedSeconds = 0;
        this.currentBreakSeconds = 0;
        this.currentPauseSeconds = 0;
        this.pauseAutoInterrupted = false;
        this.breakNotified = false;
        this.lastTickMs = null;
        this.lastPersistMs = 0;
        this.pomodoroPromptShown = false;

        this.startedAt = null;
        this.breaksTaken = 0;
        this.interruptionsCount = 0;
        this.pauseEvents = [];
        this.activeEvent = null;
        this.preSessionContext = null;

        this.audioCtx = null;
        this.soundEnabled = this._loadBoolPref(TIMER_SOUND_STORAGE_KEY, true);
        this.notificationsEnabled =
            this._isNotificationApiAvailable() &&
            this._loadBoolPref(TIMER_NOTIFY_STORAGE_KEY, false) &&
            window.Notification.permission === "granted";

        this.el = {
            widget: document.getElementById("timer-widget"),
            modePomodoro: document.getElementById("timer-mode-pomodoro"),
            modeFree: document.getElementById("timer-mode-free"),
            display: document.getElementById("timer-display"),
            focusPill: document.getElementById("timer-focus-pill"),
            flowBadge: document.getElementById("timer-flow-badge"),
            soundBtn: document.getElementById("timer-sound-btn"),
            notifyBtn: document.getElementById("timer-notify-btn"),
            toggleBtn: document.getElementById("timer-toggle-btn"),
            breakBtn: document.getElementById("timer-break-btn"),
            interruptBtn: document.getElementById("timer-interrupt-btn"),
            interruptCount: document.getElementById("timer-interrupt-count"),
            finishBtn: document.getElementById("timer-finish-btn"),
            cancelBtn: document.getElementById("timer-cancel-btn"),
            flowBanner: document.getElementById("pomodoro-flow-banner"),
            btnTakeBreak: document.getElementById("btn-take-break"),
            btnContinueFlow: document.getElementById("btn-continue-flow"),
        };

        this._bindEvents();
        this._restoreState();
        this._render();
    }

    _bindEvents() {
        this.el.modePomodoro?.addEventListener("click", () => this.setMode("pomodoro"));
        this.el.modeFree?.addEventListener("click", () => this.setMode("free_stopwatch"));
        this.el.soundBtn?.addEventListener("click", () => this.toggleSound());
        this.el.notifyBtn?.addEventListener("click", () => this.toggleNotifications());
        this.el.toggleBtn?.addEventListener("click", () => this.toggleRun());
        this.el.breakBtn?.addEventListener("click", () => this.startBreak());
        this.el.interruptBtn?.addEventListener("click", () => this.recordInterruption());
        this.el.finishBtn?.addEventListener("click", () => this.finish());
        this.el.cancelBtn?.addEventListener("click", () => this.cancel());
        this.el.btnTakeBreak?.addEventListener("click", () => this.startBreak());
        this.el.btnContinueFlow?.addEventListener("click", () => this.continueInFlow());
        window.addEventListener("beforeunload", () => {
            if (this.status !== "idle") {
                this._syncElapsed();
                this._saveState();
            }
        });
    }

    _loadBoolPref(storageKey, defaultValue) {
        try {
            const raw = window.localStorage.getItem(storageKey);
            if (raw === null) return defaultValue;
            return raw === "true";
        } catch {
            return defaultValue;
        }
    }

    _saveBoolPref(storageKey, value) {
        try {
            window.localStorage.setItem(storageKey, value ? "true" : "false");
        } catch {
            // Ignorar si localStorage no está disponible
        }
    }

    _isNotificationApiAvailable() {
        return typeof window !== "undefined" && typeof window.Notification === "function";
    }

    _ensureAudioContext() {
        if (typeof window === "undefined") return null;
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (typeof AudioCtx !== "function") return null;
        try {
            if (!this.audioCtx || this.audioCtx.state === "closed") {
                this.audioCtx = new AudioCtx();
            }
            if (this.audioCtx.state === "suspended" && typeof this.audioCtx.resume === "function") {
                this.audioCtx.resume().catch(() => {});
            }
            return this.audioCtx;
        } catch {
            return null;
        }
    }

    _playSoftChime(kind = "pomodoro") {
        if (!this.soundEnabled) return;
        const ctx = this._ensureAudioContext();
        if (!ctx) return;

        try {
            const now = ctx.currentTime;
            const notes =
                kind === "break"
                    ? [
                          { freq: 587.33, offset: 0, duration: 0.32 },
                          { freq: 783.99, offset: 0.18, duration: 0.45 },
                      ]
                    : kind === "preview"
                        ? [{ freq: 659.25, offset: 0, duration: 0.22 }]
                        : [
                              { freq: 523.25, offset: 0, duration: 0.34 },
                              { freq: 659.25, offset: 0.18, duration: 0.48 },
                          ];

            for (const note of notes) {
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = "sine";
                osc.frequency.setValueAtTime(note.freq, now + note.offset);

                gain.gain.setValueAtTime(0.0001, now + note.offset);
                gain.gain.linearRampToValueAtTime(0.08, now + note.offset + 0.025);
                gain.gain.exponentialRampToValueAtTime(0.0001, now + note.offset + note.duration);

                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start(now + note.offset);
                osc.stop(now + note.offset + note.duration + 0.02);
            }
        } catch {
            // Degradación limpia si Web Audio está restringido o no disponible
        }
    }

    _sendBrowserNotification(title, body) {
        if (!this.notificationsEnabled || !this._isNotificationApiAvailable()) return;
        if (window.Notification.permission !== "granted") return;
        try {
            new window.Notification(title, {
                body,
                icon: "/static/img/heurix-icon.png",
                silent: true,
            });
        } catch {
            // Degradación limpia si Notification falla en el entorno actual
        }
    }

    _notifyMilestone(kind, title, body) {
        this._playSoftChime(kind);
        this._sendBrowserNotification(title, body);
    }

    _notifyPrefsChanged() {
        window.dispatchEvent(new CustomEvent("heurix:timer-prefs-changed"));
    }

    testSound() {
        if (!this.soundEnabled) {
            this.onToast("Activa el aviso sonoro para probar el tono.", "info");
            return;
        }
        this._playSoftChime("preview");
    }

    toggleSound() {
        this.soundEnabled = !this.soundEnabled;
        this._saveBoolPref(TIMER_SOUND_STORAGE_KEY, this.soundEnabled);
        this._render();
        this._notifyPrefsChanged();
        if (this.soundEnabled) {
            this._playSoftChime("preview");
            this.onToast("Aviso sonoro offline activado.", "info");
        } else {
            this.onToast("Aviso sonoro silenciado.", "info");
        }
    }

    async toggleNotifications() {
        if (!this._isNotificationApiAvailable()) {
            this.notificationsEnabled = false;
            this._saveBoolPref(TIMER_NOTIFY_STORAGE_KEY, false);
            this._render();
            this.onToast("Este navegador no soporta notificaciones de escritorio.", "info");
            return;
        }

        if (this.notificationsEnabled) {
            this.notificationsEnabled = false;
            this._saveBoolPref(TIMER_NOTIFY_STORAGE_KEY, false);
            this._render();
            this.onToast("Notificaciones del navegador desactivadas.", "info");
            return;
        }

        try {
            let permission = window.Notification.permission;
            if (permission === "default" && typeof window.Notification.requestPermission === "function") {
                permission = await window.Notification.requestPermission();
            }
            if (permission === "granted") {
                this.notificationsEnabled = true;
                this._saveBoolPref(TIMER_NOTIFY_STORAGE_KEY, true);
                this.onToast("Notificaciones del navegador activadas.", "success");
            } else if (permission === "denied") {
                this.notificationsEnabled = false;
                this._saveBoolPref(TIMER_NOTIFY_STORAGE_KEY, false);
                this.onToast("Permiso de notificaciones bloqueado en el navegador.", "info");
            } else {
                this.notificationsEnabled = false;
                this._saveBoolPref(TIMER_NOTIFY_STORAGE_KEY, false);
                this.onToast("Notificaciones no habilitadas.", "info");
            }
        } catch {
            this.notificationsEnabled = false;
            this._saveBoolPref(TIMER_NOTIFY_STORAGE_KEY, false);
        }
        this._render();
        this._notifyPrefsChanged();
    }

    _saveState() {
        try {
            if (this.status === "idle") {
                window.localStorage.removeItem(TIMER_STORAGE_KEY);
                return;
            }
            const snapshot = {
                mode: this.mode,
                status: this.status,
                elapsedSeconds: this.elapsedSeconds,
                breakSeconds: this.breakSeconds,
                pausedSeconds: this.pausedSeconds,
                currentBreakSeconds: this.currentBreakSeconds,
                currentPauseSeconds: this.currentPauseSeconds,
                pauseAutoInterrupted: this.pauseAutoInterrupted,
                breakNotified: this.breakNotified,
                pomodoroPromptShown: this.pomodoroPromptShown,
                startedAtIso: this.startedAt ? this.startedAt.toISOString() : null,
                lastTickMs: Date.now(),
                breaksTaken: this.breaksTaken,
                interruptionsCount: this.interruptionsCount,
                pauseEvents: this.pauseEvents,
                activeEvent: this.activeEvent,
                preSessionContext: this.preSessionContext,
            };
            window.localStorage.setItem(TIMER_STORAGE_KEY, JSON.stringify(snapshot));
            this.lastPersistMs = Date.now();
        } catch {
            // Ignorar si localStorage no está disponible
        }
    }

    _restoreState() {
        try {
            const raw = window.localStorage.getItem(TIMER_STORAGE_KEY);
            if (!raw) return;
            const snap = JSON.parse(raw);
            if (!snap || snap.status === "idle") return;

            this.mode = snap.mode || "pomodoro";
            this.status = snap.status;
            this.elapsedSeconds = Math.max(0, Number(snap.elapsedSeconds) || 0);
            if (snap.breakSeconds !== undefined) {
                this.breakSeconds = Math.max(0, Number(snap.breakSeconds) || 0);
                this.currentBreakSeconds = Math.max(0, Number(snap.currentBreakSeconds) || 0);
            } else if (this.status === "break" && snap.breakRemainingSeconds !== undefined) {
                const legacyElapsed = Math.max(
                    0,
                    BREAK_SECONDS - Math.max(0, Number(snap.breakRemainingSeconds) || 0),
                );
                this.breakSeconds = legacyElapsed;
                this.currentBreakSeconds = legacyElapsed;
            } else {
                this.breakSeconds = 0;
                this.currentBreakSeconds = 0;
            }
            this.pausedSeconds = Math.max(0, Number(snap.pausedSeconds) || 0);
            this.currentPauseSeconds = Math.max(0, Number(snap.currentPauseSeconds) || 0);
            this.pauseAutoInterrupted = Boolean(snap.pauseAutoInterrupted);
            this.breakNotified = Boolean(snap.breakNotified);
            this.pomodoroPromptShown = Boolean(snap.pomodoroPromptShown);
            this.startedAt = snap.startedAtIso ? new Date(snap.startedAtIso) : new Date();
            this.breaksTaken = Math.max(0, Number(snap.breaksTaken) || 0);
            this.interruptionsCount = Math.max(0, Number(snap.interruptionsCount) || 0);
            this.pauseEvents = Array.isArray(snap.pauseEvents)
                ? snap.pauseEvents
                      .filter(
                          (ev) =>
                              ev &&
                              typeof ev === "object" &&
                              ["break", "pause", "interruption"].includes(ev.type),
                      )
                      .map((ev) => ({
                          type: ev.type,
                          at_net_min: Math.max(0, Math.floor(Number(ev.at_net_min) || 0)),
                          duration_sec: Math.max(0, Math.round(Number(ev.duration_sec) || 0)),
                      }))
                : [];
            if (
                snap.activeEvent &&
                typeof snap.activeEvent === "object" &&
                ["break", "pause"].includes(snap.activeEvent.type)
            ) {
                this.activeEvent = {
                    type: snap.activeEvent.type,
                    at_net_min: Math.max(0, Math.floor(Number(snap.activeEvent.at_net_min) || 0)),
                };
            } else if (this.status === "break" || this.status === "paused") {
                this.activeEvent = {
                    type: this.status === "break" ? "break" : "pause",
                    at_net_min: this._currentNetMinute(),
                };
            } else {
                this.activeEvent = null;
            }
            this.preSessionContext = snap.preSessionContext || null;

            const savedAt = Number(snap.lastTickMs) || Date.now();
            const gapSec = Math.min(MAX_RESTORE_GAP_SECONDS, Math.max(0, (Date.now() - savedAt) / 1000));

            if (this.status === "running") {
                this.elapsedSeconds += gapSec;
                this.lastTickMs = Date.now();
                if (this.mode === "pomodoro" && this.elapsedSeconds >= POMODORO_SECONDS) {
                    this.pomodoroPromptShown = true;
                    this.el.flowBanner?.classList.remove("hidden");
                }
                this._startInterval();
            } else if (this.status === "paused") {
                this.pausedSeconds += gapSec;
                this.currentPauseSeconds += gapSec;
                this._checkPauseInterruptionThreshold(false);
                this.lastTickMs = Date.now();
                this._startInterval();
            } else if (this.status === "break") {
                this.breakSeconds += gapSec;
                this.currentBreakSeconds += gapSec;
                if (!this.breakNotified && this.currentBreakSeconds >= BREAK_SECONDS) {
                    this.breakNotified = true;
                }
                this.lastTickMs = Date.now();
                this._startInterval();
            }
            this._saveState();
        } catch {
            // Ignorar estado corrupto
        }
    }

    setMode(newMode) {
        if (this.status !== "idle") {
            this.onToast("Finaliza o descarta la sesión activa antes de cambiar de modo.", "info");
            return;
        }
        this.mode = newMode === "free_stopwatch" ? "free_stopwatch" : "pomodoro";
        this._render();
    }

    startWithContext(preSessionContext = null) {
        this._clearInterval();
        this.preSessionContext = preSessionContext;
        this.startedAt = new Date();
        this.elapsedSeconds = 0;
        this.breakSeconds = 0;
        this.pausedSeconds = 0;
        this.currentBreakSeconds = 0;
        this.currentPauseSeconds = 0;
        this.pauseAutoInterrupted = false;
        this.breakNotified = false;
        this.breaksTaken = 0;
        this.interruptionsCount = 0;
        this.pauseEvents = [];
        this.activeEvent = null;
        this.pomodoroPromptShown = false;
        if (this.mode === "pomodoro_to_flow") {
            this.mode = "pomodoro";
        }
        this.status = "running";
        this.lastTickMs = Date.now();
        if (this.soundEnabled) {
            this._ensureAudioContext();
        }
        this._startInterval();
        this._saveState();
        this._render();
    }

    _currentNetMinute() {
        return Math.max(0, Math.floor(this.elapsedSeconds / 60));
    }

    _openActiveEvent(type) {
        this.activeEvent = {
            type,
            at_net_min: this._currentNetMinute(),
        };
    }

    _closeActiveEvent() {
        if (!this.activeEvent) return;
        const durationSec = Math.round(
            this.activeEvent.type === "break" ? this.currentBreakSeconds : this.currentPauseSeconds,
        );
        if (durationSec > 0) {
            this.pauseEvents.push({
                type: this.activeEvent.type,
                at_net_min: this.activeEvent.at_net_min,
                duration_sec: durationSec,
            });
        }
        this.activeEvent = null;
    }

    _checkPauseInterruptionThreshold(notify = true) {
        if (
            this.status === "paused" &&
            !this.pauseAutoInterrupted &&
            this.currentPauseSeconds >= PAUSE_INTERRUPTION_THRESHOLD_SECONDS
        ) {
            this.pauseAutoInterrupted = true;
            this.interruptionsCount += 1;
            this._saveState();
            if (notify) {
                this.onToast(
                    `Pausa ≥ 30 s registrada como interrupción (${this.interruptionsCount}).`,
                    "info",
                );
            }
        }
    }

    toggleRun() {
        if (this.status === "idle") {
            if (this.onRequestStart) {
                this.onRequestStart();
                return;
            }
            this.startWithContext(this.preSessionContext);
            return;
        }

        if (this.status === "running") {
            this._syncElapsed();
            this.status = "paused";
            this.currentPauseSeconds = 0;
            this.pauseAutoInterrupted = false;
            this._openActiveEvent("pause");
            this.lastTickMs = Date.now();
            this._startInterval();
            this._saveState();
            this._render();
            return;
        }

        if (this.status === "paused" || this.status === "break") {
            this._syncElapsed();
            this._checkPauseInterruptionThreshold(false);
            this._closeActiveEvent();
            this.currentPauseSeconds = 0;
            this.pauseAutoInterrupted = false;
            this.currentBreakSeconds = 0;
            this.breakNotified = false;
            this.status = "running";
            this.lastTickMs = Date.now();
            this._startInterval();
            this._saveState();
            this._render();
        }
    }

    recordInterruption() {
        if (this.status === "idle") return;
        this._syncElapsed();
        this.interruptionsCount += 1;
        this.pauseEvents.push({
            type: "interruption",
            at_net_min: this._currentNetMinute(),
            duration_sec: 0,
        });
        this._saveState();
        this._render();
        this.onToast(`Interrupción registrada (${this.interruptionsCount})`, "info");
    }

    startBreak() {
        if (this.status === "idle" || this.status === "break") return;
        this._syncElapsed();
        this._checkPauseInterruptionThreshold(false);
        this._closeActiveEvent();
        this.currentPauseSeconds = 0;
        this.pauseAutoInterrupted = false;
        this.breaksTaken += 1;
        this.currentBreakSeconds = 0;
        this.breakNotified = false;
        this._openActiveEvent("break");
        this.status = "break";
        this.lastTickMs = Date.now();
        if (this.soundEnabled) {
            this._ensureAudioContext();
        }
        this.el.flowBanner?.classList.add("hidden");
        this._startInterval();
        this._saveState();
        this._render();
        this.onToast("Descanso iniciado (meta 5 min). Tu pausa intencional no infla el foco.", "info");
    }

    continueInFlow() {
        this._syncElapsed();
        this._checkPauseInterruptionThreshold(false);
        this._closeActiveEvent();
        this.currentPauseSeconds = 0;
        this.pauseAutoInterrupted = false;
        this.currentBreakSeconds = 0;
        this.breakNotified = false;
        this.mode = "pomodoro_to_flow";
        this.el.flowBanner?.classList.add("hidden");
        if (this.status !== "running") {
            this.status = "running";
            this.lastTickMs = Date.now();
            this._startInterval();
        }
        this._saveState();
        this._render();
        this.onToast("Modo Pomodoro → Flow activado. ¡Sigue concentrado!", "success");
    }

    cancel() {
        if (this.status === "idle") return;
        this._syncElapsed();
        if (
            this.elapsedSeconds >= 60 &&
            !window.confirm("¿Descartar el temporizador activo sin guardar esta sesión?")
        ) {
            return;
        }
        this.reset();
        this.onToast("Temporizador descartado.", "info");
    }

    finish() {
        this._syncElapsed();
        this._checkPauseInterruptionThreshold(false);
        this._closeActiveEvent();
        this._clearInterval();

        const finishedAt = new Date();
        const startDt = this.startedAt || new Date(finishedAt.getTime() - 25 * 60 * 1000);
        const netMinutes = Math.max(1, Math.round(this.elapsedSeconds / 60));
        const endDt = new Date(startDt.getTime() + netMinutes * 60 * 1000);
        const breakMinutes = Math.round(this.breakSeconds / 60);
        const pausedMinutes = Math.round(this.pausedSeconds / 60);

        const summary = {
            sessionDate: formatLocalDate(startDt),
            startTime: formatTimeHHMM(startDt),
            endTime: formatTimeHHMM(endDt),
            actualEndTime: formatTimeHHMM(finishedAt),
            timerMode: this.mode,
            breaksTaken: this.breaksTaken,
            breakMinutes,
            pausedMinutes,
            pauseEvents: this.pauseEvents.map((ev) => ({ ...ev })),
            interruptionsCount: this.interruptionsCount,
            preSession: this.preSessionContext,
        };

        this.reset();
        this.onFinish(summary);
    }

    reset() {
        this._clearInterval();
        this.status = "idle";
        this.elapsedSeconds = 0;
        this.breakSeconds = 0;
        this.pausedSeconds = 0;
        this.currentBreakSeconds = 0;
        this.currentPauseSeconds = 0;
        this.pauseAutoInterrupted = false;
        this.breakNotified = false;
        this.lastTickMs = null;
        this.pomodoroPromptShown = false;
        this.startedAt = null;
        this.breaksTaken = 0;
        this.interruptionsCount = 0;
        this.pauseEvents = [];
        this.activeEvent = null;
        this.preSessionContext = null;
        if (this.mode === "pomodoro_to_flow") {
            this.mode = "pomodoro";
        }
        this.el.flowBanner?.classList.add("hidden");
        this._saveState();
        this._render();
    }

    _startInterval() {
        this._clearInterval();
        this.intervalId = window.setInterval(() => this._tick(), 500);
    }

    _clearInterval() {
        if (this.intervalId !== null) {
            window.clearInterval(this.intervalId);
            this.intervalId = null;
        }
    }

    _syncElapsed() {
        if (this.lastTickMs === null) return;
        const now = Date.now();
        const deltaSec = Math.max(0, (now - this.lastTickMs) / 1000);
        this.lastTickMs = now;

        if (this.status === "running") {
            this.elapsedSeconds += deltaSec;
        } else if (this.status === "break") {
            this.breakSeconds += deltaSec;
            this.currentBreakSeconds += deltaSec;
        } else if (this.status === "paused") {
            this.pausedSeconds += deltaSec;
            this.currentPauseSeconds += deltaSec;
        }
    }

    _tick() {
        this._syncElapsed();

        if (
            this.status === "running" &&
            this.mode === "pomodoro" &&
            !this.pomodoroPromptShown &&
            this.elapsedSeconds >= POMODORO_SECONDS
        ) {
            this.pomodoroPromptShown = true;
            this.el.flowBanner?.classList.remove("hidden");
            this._saveState();
            this._notifyMilestone(
                "pomodoro",
                "Heurix · Bloque Pomodoro completado (25:00)",
                "Toma un descanso de 5 min o continúa en Flow.",
            );
        }

        if (this.status === "paused") {
            this._checkPauseInterruptionThreshold(true);
        }

        if (this.status === "break" && !this.breakNotified && this.currentBreakSeconds >= BREAK_SECONDS) {
            this.breakNotified = true;
            this._saveState();
            this.onToast("Descanso de 5 min completado. Pulsa Reanudar cuando estés listo.", "success");
            this._notifyMilestone(
                "break",
                "Heurix · Descanso de 5 min completado",
                "Pulsa Reanudar cuando estés listo para volver al foco.",
            );
        }

        if (Date.now() - this.lastPersistMs >= 5000) {
            this._saveState();
        }

        this._render();
    }

    _render() {
        const isIdle = this.status === "idle";
        const isFlow = this.mode === "pomodoro_to_flow";

        // Display principal
        let clockText;
        if (this.status === "break") {
            if (this.currentBreakSeconds < BREAK_SECONDS) {
                clockText = `☕ ${formatClock(BREAK_SECONDS - this.currentBreakSeconds)}`;
            } else {
                clockText = `☕ +${formatClock(this.currentBreakSeconds - BREAK_SECONDS)}`;
            }
        } else if (this.status === "paused") {
            clockText = `⏸ ${formatClock(this.currentPauseSeconds)}`;
        } else if (this.mode === "pomodoro" && this.elapsedSeconds < POMODORO_SECONDS) {
            clockText = formatClock(POMODORO_SECONDS - this.elapsedSeconds);
        } else {
            clockText = formatClock(this.elapsedSeconds);
        }
        this.el.display.textContent = clockText;
        this.el.display.title =
            this.status === "paused" || this.status === "break"
                ? `Foco neto acumulado: ${formatClock(this.elapsedSeconds)}`
                : "";

        // Título dinámico de pestaña del navegador
        if (isIdle) {
            document.title = DEFAULT_DOC_TITLE;
        } else if (this.status === "break") {
            document.title = `${clockText} · Descanso — ${APP_BRAND_NAME}`;
        } else if (this.status === "paused") {
            document.title = `${clockText} · Pausa — ${APP_BRAND_NAME}`;
        } else if (isFlow) {
            document.title = `FLOW ${clockText} · ${APP_BRAND_NAME}`;
        } else {
            document.title = `${clockText} · ${APP_BRAND_NAME}`;
        }

        // Botones de modo
        const pomActive = this.mode === "pomodoro" || this.mode === "pomodoro_to_flow";
        this.el.modePomodoro?.classList.toggle("bg-indigo-600", pomActive);
        this.el.modePomodoro?.classList.toggle("text-white", pomActive);
        this.el.modePomodoro?.classList.toggle("text-gray-600", !pomActive);

        this.el.modeFree?.classList.toggle("bg-indigo-600", !pomActive);
        this.el.modeFree?.classList.toggle("text-white", !pomActive);
        this.el.modeFree?.classList.toggle("text-gray-600", pomActive);

        // Estilo Flow / Descanso / Pausa y foco activo
        this.el.widget?.classList.toggle("timer-flow-active", isFlow && this.status === "running");
        this.el.widget?.classList.toggle("timer-break-active", this.status === "break");
        this.el.widget?.classList.toggle("timer-paused-active", this.status === "paused");
        this.el.flowBadge?.classList.toggle("hidden", !isFlow);
        if (this.el.focusPill) {
            const label = !isIdle && this.preSessionContext?.focusLabel ? this.preSessionContext.focusLabel : "";
            this.el.focusPill.textContent = label;
            this.el.focusPill.classList.toggle("hidden", !label);
            this.el.focusPill.title = label;
        }

        // Controles de aviso sonoro offline y notificación opcional (HU-020)
        if (this.el.soundBtn) {
            this.el.soundBtn.textContent = this.soundEnabled ? "🔔" : "🔕";
            this.el.soundBtn.setAttribute("aria-pressed", String(this.soundEnabled));
            this.el.soundBtn.title = this.soundEnabled
                ? "Aviso sonoro offline activado (clic para silenciar)"
                : "Aviso sonoro silenciado (clic para activar)";
        }
        if (this.el.notifyBtn) {
            const supported = this._isNotificationApiAvailable();
            this.el.notifyBtn.classList.toggle("hidden", !supported);
            if (supported) {
                const active = this.notificationsEnabled && window.Notification.permission === "granted";
                this.el.notifyBtn.setAttribute("aria-pressed", String(active));
                this.el.notifyBtn.className = active
                    ? "hidden sm:inline-flex items-center px-1.5 py-1 rounded-md text-[11px] font-medium bg-indigo-50 text-indigo-700 border border-indigo-200 transition"
                    : "hidden sm:inline-flex items-center px-1.5 py-1 rounded-md text-[11px] font-medium text-gray-500 hover:text-gray-900 hover:bg-white border border-transparent hover:border-gray-200 transition";
                this.el.notifyBtn.title = active
                    ? "Notificaciones del navegador activadas (clic para desactivar)"
                    : "Activar notificaciones del navegador al completar 25:00 o 5:00";
            }
        }

        // Botón toggle
        if (this.status === "running") {
            this.el.toggleBtn.textContent = "Pausar";
        } else if (this.status === "paused" || this.status === "break") {
            this.el.toggleBtn.textContent = "Reanudar";
        } else {
            this.el.toggleBtn.textContent = "Iniciar";
        }

        // Controles activos
        this.el.breakBtn?.classList.toggle("hidden", isIdle);
        this.el.breakBtn?.classList.toggle("is-active", this.status === "break");
        if (this.el.breakBtn) {
            this.el.breakBtn.disabled = this.status === "break";
        }
        this.el.interruptBtn?.classList.toggle("hidden", isIdle);
        this.el.finishBtn?.classList.toggle("hidden", isIdle);
        this.el.cancelBtn?.classList.toggle("hidden", isIdle);
        if (this.el.interruptCount) {
            this.el.interruptCount.textContent = String(this.interruptionsCount);
        }
    }
}
