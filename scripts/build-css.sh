#!/usr/bin/env bash
# Compila app/static/css/tailwind.generated.css de forma reproducible usando Docker
# (sin requerir Node.js instalado en el host ni CDNs en tiempo de ejecución).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
DOCKER_CONTEXT="${HEURIX_DOCKER_CONTEXT:-default}"

docker --context "$DOCKER_CONTEXT" run --rm \
    --user "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e npm_config_cache=/tmp/.npm \
    -v "$ROOT_DIR:/work" \
    -w /work \
    node:20-alpine \
    sh -c "npx --yes tailwindcss@3.4.17 -c tailwind.config.js -i app/static/css/tailwind.input.css -o app/static/css/tailwind.generated.css --minify"
