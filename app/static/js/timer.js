/**
 * Motor Dual de Tiempo de StudyTracker:
 * - Pomodoro (25 min) con transición sin fricción a Flow (pomodoro_to_flow)
 * - Cronómetro Libre (free_stopwatch)
 * - Contador discreto de interrupciones y pausas/descansos sin fugas de setInterval
 */

const POMODORO_SECONDS = 25 * 60;
const BREAK_SECONDS = 5 * 60;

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
        this.lastTickMs = null;
        this.breakRemainingSeconds = 0;
        this.pomodoroPromptShown = false;

        this.startedAt = null;
        this.breaksTaken = 0;
        this.interruptionsCount = 0;
        this.preSessionContext = null;

        this.el = {
            widget: document.getElementById("timer-widget"),
            modePomodoro: document.getElementById("timer-mode-pomodoro"),
            modeFree: document.getElementById("timer-mode-free"),
            display: document.getElementById("timer-display"),
            focusPill: document.getElementById("timer-focus-pill"),
            flowBadge: document.getElementById("timer-flow-badge"),
            toggleBtn: document.getElementById("timer-toggle-btn"),
            interruptBtn: document.getElementById("timer-interrupt-btn"),
            interruptCount: document.getElementById("timer-interrupt-count"),
            finishBtn: document.getElementById("timer-finish-btn"),
            flowBanner: document.getElementById("pomodoro-flow-banner"),
            btnTakeBreak: document.getElementById("btn-take-break"),
            btnContinueFlow: document.getElementById("btn-continue-flow"),
        };

        this._bindEvents();
        this._render();
    }

    _bindEvents() {
        this.el.modePomodoro?.addEventListener("click", () => this.setMode("pomodoro"));
        this.el.modeFree?.addEventListener("click", () => this.setMode("free_stopwatch"));
        this.el.toggleBtn?.addEventListener("click", () => this.toggleRun());
        this.el.interruptBtn?.addEventListener("click", () => this.recordInterruption());
        this.el.finishBtn?.addEventListener("click", () => this.finish());
        this.el.btnTakeBreak?.addEventListener("click", () => this.startBreak());
        this.el.btnContinueFlow?.addEventListener("click", () => this.continueInFlow());
    }

    setMode(newMode) {
        if (this.status !== "idle") {
            this.onToast("Finaliza o reinicia la sesión activa antes de cambiar de modo.", "info");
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
        this.breaksTaken = 0;
        this.interruptionsCount = 0;
        this.pomodoroPromptShown = false;
        if (this.mode === "pomodoro_to_flow") {
            this.mode = "pomodoro";
        }
        this.status = "running";
        this.lastTickMs = Date.now();
        this._startInterval();
        this._render();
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
            this._clearInterval();
            this.status = "paused";
            this._render();
            return;
        }

        if (this.status === "paused" || this.status === "break") {
            this.status = "running";
            this.lastTickMs = Date.now();
            this._startInterval();
            this._render();
        }
    }

    recordInterruption() {
        if (this.status === "idle") return;
        this.interruptionsCount += 1;
        this._render();
        this.onToast(`Interrupción registrada (${this.interruptionsCount})`, "info");
    }

    startBreak() {
        this._syncElapsed();
        this._clearInterval();
        this.breaksTaken += 1;
        this.breakRemainingSeconds = BREAK_SECONDS;
        this.status = "break";
        this.lastTickMs = Date.now();
        this.el.flowBanner?.classList.add("hidden");
        this._startInterval();
        this._render();
        this.onToast("Descanso de 5 min iniciado. Tu tiempo de pausa no infla el estudio.", "info");
    }

    continueInFlow() {
        this.mode = "pomodoro_to_flow";
        this.el.flowBanner?.classList.add("hidden");
        if (this.status !== "running") {
            this.status = "running";
            this.lastTickMs = Date.now();
            this._startInterval();
        }
        this._render();
        this.onToast("Modo Pomodoro → Flow activado. ¡Sigue concentrado!", "success");
    }

    finish() {
        this._syncElapsed();
        this._clearInterval();

        const startDt = this.startedAt || new Date(Date.now() - 25 * 60 * 1000);
        const netMinutes = Math.max(1, Math.round(this.elapsedSeconds / 60));
        const endDt = new Date(startDt.getTime() + netMinutes * 60 * 1000);

        const summary = {
            sessionDate: formatLocalDate(startDt),
            startTime: formatTimeHHMM(startDt),
            endTime: formatTimeHHMM(endDt),
            timerMode: this.mode,
            breaksTaken: this.breaksTaken,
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
        this.lastTickMs = null;
        this.breakRemainingSeconds = 0;
        this.pomodoroPromptShown = false;
        this.startedAt = null;
        this.breaksTaken = 0;
        this.interruptionsCount = 0;
        this.preSessionContext = null;
        if (this.mode === "pomodoro_to_flow") {
            this.mode = "pomodoro";
        }
        this.el.flowBanner?.classList.add("hidden");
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
            this.breakRemainingSeconds = Math.max(0, this.breakRemainingSeconds - deltaSec);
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
        }

        if (this.status === "break" && this.breakRemainingSeconds <= 0) {
            this._clearInterval();
            this.status = "paused";
            this.onToast("Descanso de 5 min completado. Pulsa Reanudar cuando estés listo.", "success");
        }

        this._render();
    }

    _render() {
        const isIdle = this.status === "idle";
        const isFlow = this.mode === "pomodoro_to_flow";

        // Display principal
        if (this.status === "break") {
            this.el.display.textContent = `☕ ${formatClock(this.breakRemainingSeconds)}`;
        } else if (this.mode === "pomodoro" && this.elapsedSeconds < POMODORO_SECONDS) {
            this.el.display.textContent = formatClock(POMODORO_SECONDS - this.elapsedSeconds);
        } else {
            this.el.display.textContent = formatClock(this.elapsedSeconds);
        }

        // Botones de modo
        const pomActive = this.mode === "pomodoro" || this.mode === "pomodoro_to_flow";
        this.el.modePomodoro?.classList.toggle("bg-indigo-600", pomActive);
        this.el.modePomodoro?.classList.toggle("text-white", pomActive);
        this.el.modePomodoro?.classList.toggle("text-gray-600", !pomActive);

        this.el.modeFree?.classList.toggle("bg-indigo-600", !pomActive);
        this.el.modeFree?.classList.toggle("text-white", !pomActive);
        this.el.modeFree?.classList.toggle("text-gray-600", pomActive);

        // Estilo Flow y foco activo
        this.el.widget?.classList.toggle("timer-flow-active", isFlow && this.status === "running");
        this.el.flowBadge?.classList.toggle("hidden", !isFlow);
        if (this.el.focusPill) {
            const label = !isIdle && this.preSessionContext?.focusLabel ? this.preSessionContext.focusLabel : "";
            this.el.focusPill.textContent = label;
            this.el.focusPill.classList.toggle("hidden", !label);
            this.el.focusPill.title = label;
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
        this.el.interruptBtn?.classList.toggle("hidden", isIdle);
        this.el.finishBtn?.classList.toggle("hidden", isIdle);
        if (this.el.interruptCount) {
            this.el.interruptCount.textContent = String(this.interruptionsCount);
        }
    }
}
