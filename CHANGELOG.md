# Changelog

All notable changes to AI Hotkeys are documented here.

## 2.0.0 - 2026-07-11

### Added

- Primary Selection support for using highlighted text without a manual copy.
- Safe automatic copy with terminal detection and Wayland/X11 backends.
- Runtime session cache that preserves the original text across consecutive actions.
- Clean-text Ask behavior and empty-chat fallback.
- PySide6 action menu (`ai-hotkeys menu`) and settings application.
- `ai-hotkeys doctor` privacy-safe diagnostics.
- Atomic v2 config writes and v1 config migration.
- Dedicated application virtual environment.
- Private per-user ydotool socket setup without `input` group membership.

### Changed

- Browser and paste delays are configurable.
- Wayland paste uses ydotool; X11 uses xdotool only for a confirmed X11 window.
- Prompt templates now match the v2 actions.
- Installer checks ydotool, kdotool, and PySide6 requirements.

### Privacy

- No API, request history, clipboard logging, or automatic Enter key press.
- Session source text is kept only under `$XDG_RUNTIME_DIR/ai-hotkeys/`.

## 1.0.0

- Clipboard-based Explain, Translate, Rewrite, Error, Ask, and Open actions.
- Chrome tab opening and best-effort paste without automatic submission.
