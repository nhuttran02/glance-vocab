#!/usr/bin/env bash
set -e

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="$(which python)"
ICON_PATH="$APP_DIR/assets/icon.png"
DESKTOP_FILE="$HOME/.local/share/applications/glance-vocab.desktop"

mkdir -p "$HOME/.local/share/applications"

cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Name=Glance Vocab
Comment=Floating vocabulary widget
Exec=$PYTHON_BIN $APP_DIR/main.py
Icon=$ICON_PATH
Terminal=false
Type=Application
Categories=Education;Utility;
StartupWMClass=glance-vocab
EOF

chmod +x "$DESKTOP_FILE"
update-desktop-database "$HOME/.local/share/applications/"

echo "   Install successfully at: $DESKTOP_FILE"
echo "   Exec: $PYTHON_BIN $APP_DIR/main.py"
echo "   Icon: $ICON_PATH"