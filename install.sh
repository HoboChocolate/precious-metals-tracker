#!/usr/bin/env bash
#
# Put Metals Tracker in the applications menu, or take it back out again
# with --uninstall. Nothing here needs root: everything goes under your
# own home folder, and the app itself stays wherever you keep it.

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
apps="$data/applications"
icons="$data/icons/hicolor"
entry="$apps/metals-tracker.desktop"
sizes="16 22 24 32 48 64 128 256"

if [ "${1:-}" = "--uninstall" ]; then
    rm -f "$entry"
    for size in $sizes; do
        rm -f "$icons/${size}x${size}/apps/metals-tracker.png"
    done
    rm -f "$icons/scalable/apps/metals-tracker.svg"
    echo "Removed Metals Tracker from the menu. The app itself is untouched."
else
    # The menu entry, with this folder's real path written into it.
    mkdir -p "$apps"
    sed "s|__APPDIR__|$here|g" "$here/metals-tracker.desktop" > "$entry"
    chmod +x "$entry"

    # The icon, at every size the desktop might ask for.
    for size in $sizes; do
        mkdir -p "$icons/${size}x${size}/apps"
        cp "$here/icons/metals-tracker-${size}.png" \
           "$icons/${size}x${size}/apps/metals-tracker.png"
    done
    mkdir -p "$icons/scalable/apps"
    cp "$here/icons/metals-tracker.svg" "$icons/scalable/apps/metals-tracker.svg"

    echo "Installed. Look for \"Metals Tracker\" in the menu."
    echo "Running it from: $here/metals.py"
fi

# Nudge the desktop into noticing. Both are missing on some systems, and
# it works without them, so neither one failing is a problem.
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$apps" || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t "$icons" >/dev/null 2>&1 || true
fi
