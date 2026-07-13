#!/usr/bin/env bash
set -euo pipefail

APP_NAME="ai-hotkeys"
SOURCE_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/$APP_NAME"
VENV_DIR="$INSTALL_DIR/venv"
BIN_DIR="$HOME/.local/bin"
BIN_PATH="$BIN_DIR/ai-hotkeys"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/$APP_NAME"
CONFIG_PATH="$CONFIG_DIR/config.toml"
PROMPTS_DIR="$CONFIG_DIR/prompts"

print_header() {
  printf '\n==> %s\n' "$1"
}

has_command() {
  command -v "$1" >/dev/null 2>&1
}

confirm() {
  local prompt="$1"
  local default_yes="${2:-yes}"
  local answer

  if [ ! -t 0 ]; then
    [ "$default_yes" = "yes" ]
    return
  fi

  if [ "$default_yes" = "yes" ]; then
    read -r -p "$prompt [Y/n] " answer
    case "${answer,,}" in
      n|no) return 1 ;;
      *) return 0 ;;
    esac
  else
    read -r -p "$prompt [y/N] " answer
    case "${answer,,}" in
      y|yes) return 0 ;;
      *) return 1 ;;
    esac
  fi
}

print_header "Checking Fedora and KDE"

if [ "$(uname -s)" != "Linux" ]; then
  printf 'Warning: AI Hotkeys v2 targets Fedora Linux with KDE Plasma.\n'
fi
if [ ! -f /etc/fedora-release ]; then
  printf 'Warning: Fedora was not detected; package names may differ.\n'
fi
case "${XDG_CURRENT_DESKTOP:-}" in
  *KDE*|*Plasma*) ;;
  *) printf 'Warning: KDE Plasma was not detected in XDG_CURRENT_DESKTOP.\n' ;;
esac

missing_packages=()
has_command python3 || missing_packages+=("python3")
if ! has_command wl-copy || ! has_command wl-paste; then
  missing_packages+=("wl-clipboard")
fi
has_command xclip || missing_packages+=("xclip")
has_command xdotool || missing_packages+=("xdotool")
has_command ydotool || missing_packages+=("ydotool")
has_command kdotool || missing_packages+=("kdotool")
has_command notify-send || missing_packages+=("libnotify")
has_command kdialog || missing_packages+=("kdialog")

if [ "${#missing_packages[@]}" -gt 0 ]; then
  printf 'Missing recommended packages: %s\n' "${missing_packages[*]}"
  if has_command dnf && confirm "Install them with sudo dnf now?" "no"; then
    for package in "${missing_packages[@]}"; do
      if ! sudo dnf install -y "$package"; then
        printf 'Warning: package %s is not available for this Fedora release; continuing.\n' "$package"
      fi
    done
  else
    printf 'Install available packages manually if needed:\n'
    printf '  sudo dnf install -y python3 wl-clipboard xclip xdotool ydotool kdotool libnotify kdialog\n'
  fi
fi

if ! has_command python3; then
  printf 'Error: python3 is required.\n' >&2
  exit 1
fi
if ! has_command google-chrome; then
  printf 'Warning: google-chrome was not found. Update browser_command in config.toml if needed.\n'
fi

if has_command ydotool && has_command systemctl; then
  current_user=$(id -un)
  printf 'Wayland key automation needs the privileged ydotoold service.\n'
  printf 'AI Hotkeys can configure a private ydotool socket owned only by %s.\n' "$current_user"
  if confirm "Configure and start ydotool with sudo?" "no"; then
    sudo "$SOURCE_DIR/scripts/setup-ydotool" "$current_user"
  fi
fi

print_header "Installing AI Hotkeys v2.1"

mkdir -p "$INSTALL_DIR" "$BIN_DIR" "$CONFIG_DIR" "$PROMPTS_DIR"
rm -rf "$INSTALL_DIR/ai_hotkeys" "$INSTALL_DIR/prompts" "$INSTALL_DIR/scripts"

cp -a "$SOURCE_DIR/ai_hotkeys" "$INSTALL_DIR/"
cp -a "$SOURCE_DIR/prompts" "$INSTALL_DIR/"
cp -a "$SOURCE_DIR/scripts" "$INSTALL_DIR/"
cp -a "$SOURCE_DIR/README.md" "$SOURCE_DIR/LICENSE" "$SOURCE_DIR/config.example.toml" "$INSTALL_DIR/"
cp -a "$SOURCE_DIR/CHANGELOG.md" "$SOURCE_DIR/install.sh" "$SOURCE_DIR/uninstall.sh" "$INSTALL_DIR/"

if [ ! -x "$VENV_DIR/bin/python" ]; then
  printf 'Creating Python virtual environment...\n'
  python3 -m venv "$VENV_DIR"
fi

if ! "$VENV_DIR/bin/python" -c 'import PySide6' >/dev/null 2>&1; then
  printf 'Installing PySide6 into the application virtual environment...\n'
  "$VENV_DIR/bin/python" -m pip install 'PySide6>=6.6,<7'
fi

cat > "$BIN_PATH" <<WRAPPER
#!/usr/bin/env bash
set -euo pipefail

export PYTHONPATH="$INSTALL_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec "$VENV_DIR/bin/python" -m ai_hotkeys.main "\$@"
WRAPPER
chmod +x "$BIN_PATH"

if [ ! -f "$CONFIG_PATH" ]; then
  cp "$SOURCE_DIR/config.example.toml" "$CONFIG_PATH"
  chmod 600 "$CONFIG_PATH"
  printf 'Created config: %s\n' "$CONFIG_PATH"
else
  PYTHONPATH="$INSTALL_DIR" "$VENV_DIR/bin/python" -c \
    'import sys; from pathlib import Path; from ai_hotkeys.config import migrate_config; p=Path(sys.argv[1]); backup=migrate_config(p); print(f"Backed up existing config: {backup}" if backup else "Config already contains current settings.")' \
    "$CONFIG_PATH"
  printf 'Checked existing config: %s\n' "$CONFIG_PATH"
fi

different_prompts=()
for template in "$SOURCE_DIR"/prompts/*.txt; do
  target="$PROMPTS_DIR/$(basename "$template")"
  if [ ! -f "$target" ]; then
    cp "$template" "$target"
  elif ! cmp -s "$template" "$target"; then
    different_prompts+=("$template")
  fi
done

if [ "${#different_prompts[@]}" -gt 0 ]; then
  if confirm "Replace existing prompt templates with the v2 defaults?" "no"; then
    backup_dir="$CONFIG_DIR/prompts-v1-backup-$(date +%Y%m%d-%H%M%S)"
    cp -a "$PROMPTS_DIR" "$backup_dir"
    for template in "${different_prompts[@]}"; do
      cp "$template" "$PROMPTS_DIR/$(basename "$template")"
    done
    printf 'Old prompt templates backed up to: %s\n' "$backup_dir"
  else
    printf 'Kept existing prompt templates. Defaults can be restored in ai-hotkeys settings.\n'
  fi
fi

print_header "Diagnostics"
"$BIN_PATH" doctor || true

print_header "KDE hotkey commands"
cat <<EOF
Assign these manually in System Settings -> Keyboard -> Shortcuts:

Alt+E      -> $BIN_PATH explain
Alt+T      -> $BIN_PATH translate
Alt+R      -> $BIN_PATH rewrite
Alt+C      -> $BIN_PATH error
Alt+G      -> $BIN_PATH ask
Meta+Space -> $BIN_PATH menu

Settings: $BIN_PATH settings
Doctor:   $BIN_PATH doctor
EOF

if has_command ydotool; then
  cat <<'EOF'

Wayland automatic copy/paste requires the ydotool system service and permission
to use its socket. Run `systemctl status ydotool` and see the README setup section
if doctor reports that the input backend is unavailable.
EOF
fi

print_header "Done"
printf 'Run: %s settings\n' "$BIN_PATH"
