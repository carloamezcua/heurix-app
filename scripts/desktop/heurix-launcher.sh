#!/usr/bin/env bash
# Lanzador de escritorio bajo demanda para Heurix (HU-012).
# Verifica si la instancia objetivo responde en /api/health; si está detenida,
# levanta los contenedores con `docker compose up -d`, espera a que la API
# esté lista y abre Heurix en el navegador (Firefox por defecto).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"

HEURIX_DIR="${HEURIX_DIR:-$DEFAULT_DIR}"
HEURIX_BROWSER="${HEURIX_BROWSER:-firefox}"
HEURIX_DOCKER_CONTEXT="${HEURIX_DOCKER_CONTEXT:-default}"
HEURIX_TIMEOUT_SEC="${HEURIX_TIMEOUT_SEC:-45}"
ICON_PATH="${HEURIX_ICON:-$HOME/.local/share/icons/hicolor/512x512/apps/heurix.png}"
LOG_FILE="${HEURIX_LOG_FILE:-/tmp/heurix-launcher.log}"
LOCK_FILE="${HEURIX_LOCK_FILE:-/tmp/heurix-launcher.lock}"
ACTION="start"

usage() {
    cat <<'EOF'
Uso: heurix-launcher.sh [opciones]

Opciones:
  --dir <ruta>             Carpeta del entorno Heurix (con docker-compose.yml)
  --browser <cmd>          Navegador a abrir (por defecto: firefox; respaldo: xdg-open)
  --docker-context <ctx>   Contexto Docker a usar (por defecto: default)
  --stop                   Detiene los contenedores de Heurix para liberar RAM
  -h, --help               Muestra esta ayuda
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dir)
            HEURIX_DIR="$2"
            shift 2
            ;;
        --browser)
            HEURIX_BROWSER="$2"
            shift 2
            ;;
        --docker-context)
            HEURIX_DOCKER_CONTEXT="$2"
            shift 2
            ;;
        --stop)
            ACTION="stop"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Opción desconocida: $1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

notify() {
    local urgency="$1"
    local title="$2"
    local body="$3"
    if command -v notify-send >/dev/null 2>&1; then
        local icon_args=()
        if [[ -f "$ICON_PATH" ]]; then
            icon_args=(-i "$ICON_PATH")
        fi
        notify-send -a "Heurix" -u "$urgency" "${icon_args[@]}" "$title" "$body" || true
    fi
}

read_app_port() {
    local env_file="$HEURIX_DIR/.env"
    local port="8080"
    if [[ -f "$env_file" ]]; then
        local raw
        raw="$(grep -E '^[[:space:]]*APP_PORT=' "$env_file" | tail -n 1 | cut -d'=' -f2- | tr -d '[:space:]"'\''' || true)"
        if [[ "$raw" =~ ^[0-9]+$ ]]; then
            port="$raw"
        fi
    fi
    printf '%s' "$port"
}

open_browser() {
    local url="$1"
    if command -v "$HEURIX_BROWSER" >/dev/null 2>&1; then
        if [[ "$HEURIX_BROWSER" == "firefox" ]]; then
            nohup firefox --new-tab "$url" >/dev/null 2>&1 &
        else
            nohup "$HEURIX_BROWSER" "$url" >/dev/null 2>&1 &
        fi
    elif command -v xdg-open >/dev/null 2>&1; then
        nohup xdg-open "$url" >/dev/null 2>&1 &
    else
        notify "critical" "Heurix" "No se encontró navegador para abrir $url"
        exit 1
    fi
}

is_healthy() {
    local health_url="$1"
    curl -fsS --max-time 2 "$health_url" >/dev/null 2>&1
}

docker_cmd() {
    docker --context "$HEURIX_DOCKER_CONTEXT" "$@"
}

if [[ ! -f "$HEURIX_DIR/docker-compose.yml" ]]; then
    notify "critical" "Heurix" "No se encontró docker-compose.yml en $HEURIX_DIR"
    exit 1
fi

APP_PORT="$(read_app_port)"
HEURIX_URL="${HEURIX_URL:-http://localhost:${APP_PORT}}"
HEURIX_HEALTH_URL="${HEURIX_URL}/api/health"

if [[ "$ACTION" == "stop" ]]; then
    if ! docker_cmd info >/dev/null 2>&1; then
        notify "normal" "Heurix" "Docker (${HEURIX_DOCKER_CONTEXT}) no está en ejecución; no hay contenedores activos."
        exit 0
    fi
    if (cd "$HEURIX_DIR" && docker_cmd compose stop >>"$LOG_FILE" 2>&1); then
        notify "normal" "Heurix detenido" "Contenedores apagados para liberar RAM."
        exit 0
    else
        notify "critical" "Heurix" "No se pudieron detener los contenedores. Revisa $LOG_FILE"
        exit 1
    fi
fi

# Ruta rápida: si ya responde, abrir de inmediato sin bloquear ni notificar
if is_healthy "$HEURIX_HEALTH_URL"; then
    open_browser "$HEURIX_URL"
    exit 0
fi

# Evitar lanzamientos simultáneos si se hace doble clic en el Dock
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
    notify "normal" "Heurix" "Heurix ya se está iniciando..."
    exit 0
fi

# Re-verificar tras obtener el candado
if is_healthy "$HEURIX_HEALTH_URL"; then
    open_browser "$HEURIX_URL"
    exit 0
fi

if ! command -v docker >/dev/null 2>&1 || ! docker_cmd info >/dev/null 2>&1; then
    notify "critical" "Heurix" "Docker (${HEURIX_DOCKER_CONTEXT}) no está activo. Inicia el servicio de Docker para abrir Heurix."
    exit 1
fi

notify "normal" "Iniciando Heurix" "Levantando contenedores estables en :${APP_PORT}..."

{
    printf '\n=== [%s] Iniciando Heurix en %s (contexto Docker: %s) ===\n' "$(date -Iseconds)" "$HEURIX_DIR" "$HEURIX_DOCKER_CONTEXT"
    cd "$HEURIX_DIR"
    docker_cmd compose up -d
} >>"$LOG_FILE" 2>&1 || {
    notify "critical" "Error al iniciar Heurix" "Falló docker compose up -d. Revisa $LOG_FILE"
    exit 1
}

deadline=$((SECONDS + HEURIX_TIMEOUT_SEC))
while (( SECONDS < deadline )); do
    if is_healthy "$HEURIX_HEALTH_URL"; then
        open_browser "$HEURIX_URL"
        exit 0
    fi
    sleep 0.5
done

notify "critical" "Heurix tardó demasiado" "La API no respondió en ${HEURIX_TIMEOUT_SEC}s. Revisa $LOG_FILE"
exit 1
