#!/usr/bin/env bash
# Instala (o desinstala) el lanzador de escritorio Linux de Heurix para GNOME/XDG.
# No requiere sudo: instala en ~/.local/bin, ~/.local/share/icons y ~/.local/share/applications.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
PARENT_DIR="$(dirname "$REPO_ROOT")"

# Por defecto apunta a ../stable si existe (esquema worktree heurix-app/{stable,dev})
if [[ -f "$PARENT_DIR/stable/docker-compose.yml" ]]; then
    TARGET_DIR="$PARENT_DIR/stable"
else
    TARGET_DIR="$REPO_ROOT"
fi

BROWSER="firefox"
UNINSTALL="false"

usage() {
    cat <<'EOF'
Uso: install-desktop-launcher.sh [opciones]

Opciones:
  --target-dir <ruta>   Carpeta estable de Heurix a lanzar (por defecto: ../stable si existe)
  --browser <cmd>       Navegador a usar (por defecto: firefox)
  --uninstall           Elimina el lanzador, script e iconos instalados del usuario
  -h, --help            Muestra esta ayuda
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --target-dir)
            TARGET_DIR="$(cd "$2" && pwd)"
            shift 2
            ;;
        --browser)
            BROWSER="$2"
            shift 2
            ;;
        --uninstall)
            UNINSTALL="true"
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

BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"
ICON_512_DIR="$HOME/.local/share/icons/hicolor/512x512/apps"
ICON_64_DIR="$HOME/.local/share/icons/hicolor/64x64/apps"

BIN_TARGET="$BIN_DIR/heurix-launch"
DESKTOP_FILE="$APPS_DIR/heurix.desktop"
ICON_512_TARGET="$ICON_512_DIR/heurix.png"
ICON_64_TARGET="$ICON_64_DIR/heurix.png"

refresh_desktop_caches() {
    if command -v update-desktop-database >/dev/null 2>&1 && [[ -d "$APPS_DIR" ]]; then
        update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1 && [[ -f "$HOME/.local/share/icons/hicolor/index.theme" ]]; then
        gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true
    fi
}

if [[ "$UNINSTALL" == "true" ]]; then
    rm -f "$BIN_TARGET" "$DESKTOP_FILE" "$ICON_512_TARGET" "$ICON_64_TARGET"
    refresh_desktop_caches
    echo "Lanzador de escritorio Heurix desinstalado."
    exit 0
fi

if [[ ! -f "$TARGET_DIR/docker-compose.yml" ]]; then
    echo "Error: no se encontró docker-compose.yml en $TARGET_DIR" >&2
    exit 1
fi

ICON_512_SRC="$REPO_ROOT/app/static/img/heurix-desktop-icon.png"
ICON_64_SRC="$REPO_ROOT/app/static/img/heurix-favicon.png"
LAUNCHER_SRC="$SCRIPT_DIR/heurix-launcher.sh"

for required in "$ICON_512_SRC" "$ICON_64_SRC" "$LAUNCHER_SRC"; do
    if [[ ! -f "$required" ]]; then
        echo "Error: archivo requerido no encontrado: $required" >&2
        exit 1
    fi
done

mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICON_512_DIR" "$ICON_64_DIR"

install -m 755 "$LAUNCHER_SRC" "$BIN_TARGET"
install -m 644 "$ICON_512_SRC" "$ICON_512_TARGET"
install -m 644 "$ICON_64_SRC" "$ICON_64_TARGET"

cat >"$DESKTOP_FILE" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Heurix
GenericName=Analítica de Estudio y Trabajo
Comment=Espejo analítico para aprendizaje profundo y trabajo intelectual (arranque bajo demanda)
Exec=$BIN_TARGET --dir "$TARGET_DIR" --browser "$BROWSER"
Icon=$ICON_512_TARGET
Terminal=false
Categories=Office;ProjectManagement;
Keywords=heurix;hx;estudio;trabajo;pomodoro;productividad;analitica;
StartupNotify=true
Actions=StopHeurix;

[Desktop Action StopHeurix]
Name=Detener Heurix (liberar RAM)
Exec=$BIN_TARGET --dir "$TARGET_DIR" --stop
EOF

chmod 644 "$DESKTOP_FILE"
refresh_desktop_caches

echo "Lanzador Heurix instalado correctamente:"
echo "  Entorno objetivo : $TARGET_DIR"
echo "  Navegador        : $BROWSER"
echo "  Script           : $BIN_TARGET"
echo "  Icono            : $ICON_512_TARGET"
echo "  Acceso directo   : $DESKTOP_FILE"
echo ""
echo "Ya puedes buscar 'Heurix' en Actividades / Menú de aplicaciones y anclarlo al Dock."
echo "Tip: haz clic derecho en el icono del Dock -> 'Detener Heurix (liberar RAM)' cuando termines."
