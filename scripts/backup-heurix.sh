#!/usr/bin/env bash
# Respaldo comprimido de PostgreSQL para Heurix (HU-020).
# Ejecuta pg_dump dentro del servicio `db` de Docker Compose, guarda un archivo
# `.sql.gz` con marca de tiempo en `backups/` y conserva automáticamente los
# últimos N respaldos (10 por defecto).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

TARGET_DIR="${HEURIX_DIR:-$DEFAULT_DIR}"
OUTPUT_DIR=""
KEEP_COUNT="${HEURIX_BACKUP_KEEP:-10}"
DOCKER_CONTEXT="${HEURIX_DOCKER_CONTEXT:-default}"

usage() {
    cat <<'EOF'
Uso: backup-heurix.sh [opciones]

Opciones:
  --dir <ruta>             Carpeta del entorno Heurix (con docker-compose.yml y .env)
  --output-dir <ruta>      Carpeta destino para archivos .sql.gz (por defecto: <dir>/backups)
  --keep <N>               Cantidad máxima de respaldos a conservar (por defecto: 10)
  --docker-context <ctx>   Contexto Docker a usar (por defecto: default)
  -h, --help               Muestra esta ayuda
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dir)
            TARGET_DIR="$2"
            shift 2
            ;;
        --output-dir)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --keep)
            KEEP_COUNT="$2"
            shift 2
            ;;
        --docker-context)
            DOCKER_CONTEXT="$2"
            shift 2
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

if [[ ! "$KEEP_COUNT" =~ ^[1-9][0-9]*$ ]]; then
    echo "Error: --keep debe ser un entero positivo (recibido: '$KEEP_COUNT')." >&2
    exit 2
fi

if [[ ! -f "$TARGET_DIR/docker-compose.yml" ]]; then
    echo "Error: no se encontró docker-compose.yml en '$TARGET_DIR'." >&2
    exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
    echo "Error: Docker no está instalado o no está en PATH." >&2
    exit 1
fi

if ! command -v gzip >/dev/null 2>&1; then
    echo "Error: gzip no está instalado o no está en PATH." >&2
    exit 1
fi

read_env_var() {
    local key="$1"
    local default_val="$2"
    local env_file="$TARGET_DIR/.env"
    local val="$default_val"
    if [[ -f "$env_file" ]]; then
        local raw
        raw="$(grep -E "^[[:space:]]*${key}=" "$env_file" | tail -n 1 | cut -d'=' -f2- | tr -d '\r' || true)"
        raw="${raw#"${raw%%[![:space:]]*}"}"
        raw="${raw%"${raw##*[![:space:]]}"}"
        raw="${raw%\"}"
        raw="${raw#\"}"
        raw="${raw%\'}"
        raw="${raw#\'}"
        if [[ -n "$raw" ]]; then
            val="$raw"
        fi
    fi
    printf '%s' "$val"
}

OUTPUT_DIR="${OUTPUT_DIR:-$TARGET_DIR/backups}"
POSTGRES_USER="$(read_env_var "POSTGRES_USER" "heurix")"
POSTGRES_DB="$(read_env_var "POSTGRES_DB" "heurix_db")"

mkdir -p "$OUTPUT_DIR"

compose_cmd() {
    (cd "$TARGET_DIR" && docker --context "$DOCKER_CONTEXT" compose "$@")
}

if ! compose_cmd ps --status running --services 2>/dev/null | grep -qx "db"; then
    echo "Error: el contenedor 'db' no está en ejecución en '$TARGET_DIR'." >&2
    echo "Inícialo primero con: (cd \"$TARGET_DIR\" && docker compose up -d db)" >&2
    exit 1
fi

TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP_FILE="$OUTPUT_DIR/heurix_backup_${TIMESTAMP}.sql.gz"
TMP_FILE="${BACKUP_FILE}.tmp.$$"

cleanup() {
    rm -f "$TMP_FILE"
}
trap cleanup EXIT

compose_cmd exec -T db pg_dump \
    -U "$POSTGRES_USER" \
    -d "$POSTGRES_DB" \
    --clean \
    --if-exists \
    --no-owner \
    --no-privileges \
    | gzip -9 > "$TMP_FILE"

if [[ ! -s "$TMP_FILE" ]] || ! gzip -t "$TMP_FILE"; then
    echo "Error: el respaldo generado está vacío o corrupto." >&2
    exit 1
fi

mv "$TMP_FILE" "$BACKUP_FILE"

# Rotación automática: conservar únicamente los últimos KEEP_COUNT respaldos
shopt -s nullglob
mapfile -t ALL_BACKUPS < <(ls -1t "$OUTPUT_DIR"/heurix_backup_*.sql.gz 2>/dev/null || true)
shopt -u nullglob

REMOVED=0
if (( ${#ALL_BACKUPS[@]} > KEEP_COUNT )); then
    for old_file in "${ALL_BACKUPS[@]:KEEP_COUNT}"; do
        rm -f "$old_file"
        REMOVED=$((REMOVED + 1))
    done
fi

KEPT=$(( ${#ALL_BACKUPS[@]} - REMOVED ))
SIZE_HUMAN="$(du -h "$BACKUP_FILE" | cut -f1)"
echo "Respaldo creado: $BACKUP_FILE ($SIZE_HUMAN)"
echo "Respaldos conservados en $OUTPUT_DIR: $KEPT (límite: $KEEP_COUNT, eliminados: $REMOVED)"
