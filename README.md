# AI Hotkeys

AI Hotkeys 2.1 is a Fedora KDE utility for sending selected text to ChatGPT or Google Translate with a global hotkey. It uses visible web services in Google Chrome: there is no OpenAI API, subscription integration, local model, request history, or automatic Enter key press.

Version 2 can read the Linux Primary Selection, copy selected text automatically when a safe keyboard backend is available, preserve the original text across consecutive actions, and provide a PySide6 action menu and settings window.

## Demo

```text
Select text with the mouse
        ↓
Press Alt+E
        ↓
AI Hotkeys reads Primary Selection (or safely copies the selection)
        ↓
The prepared prompt is copied and a new ChatGPT tab opens
        ↓
AI Hotkeys pastes it; you review it and press Enter yourself
```

You can then press `Alt+R` without copying again. The session cache recognizes that the clipboard contains an AI Hotkeys prompt and rewrites the original selected text instead.

## Actions And Hotkeys

Hotkeys are assigned manually in KDE System Settings.

| Hotkey | Command | Result |
| --- | --- | --- |
| `Alt+E` | `ai-hotkeys explain` | Explain selected text |
| `Alt+T` | `ai-hotkeys translate` | Open selected text in Google Translate |
| `Alt+R` | `ai-hotkeys rewrite` | Rewrite selected text |
| `Alt+C` | `ai-hotkeys error` | Explain an error |
| `Alt+G` | `ai-hotkeys ask` | Paste only a fresh selection, or open an empty chat |
| `Meta+Space` | `ai-hotkeys menu` | Open the action launcher |

Additional commands:

```bash
ai-hotkeys settings
ai-hotkeys doctor
ai-hotkeys open
ai-hotkeys --help
ai-hotkeys --version
```

AI Hotkeys never sends Enter. Translate uses a URL with automatic source-language detection and does not use a prompt or simulated paste.

## Interface Preview

> Screenshot placeholder: centered action menu with seven action cards.

> Screenshot placeholder: settings window with General, Google Translate, Actions, Hotkeys, and Diagnostics tabs.

## Requirements

- Fedora Linux and KDE Plasma
- Wayland as the primary target; X11 is supported as a fallback
- Google Chrome (`google-chrome`)
- Python 3
- `wl-clipboard`, `xclip`, `xdotool`, `ydotool`, `kdotool`, `libnotify`, and `kdialog`
- PySide6, installed by the installer into a dedicated virtual environment

## Install Or Upgrade

Run from the project directory:

```bash
./install.sh
```

The installer:

- checks Fedora, KDE, Chrome, and command dependencies;
- offers to install missing Fedora packages;
- creates `~/.local/share/ai-hotkeys/venv/` and installs PySide6 there;
- backs up and migrates an existing pre-2.1 config atomically;
- preserves modified prompt templates unless replacement is explicitly confirmed;
- installs `~/.local/bin/ai-hotkeys`;
- runs `ai-hotkeys doctor`.

Installed data:

```text
~/.local/share/ai-hotkeys/
~/.local/bin/ai-hotkeys
~/.config/ai-hotkeys/config.toml
~/.config/ai-hotkeys/prompts/
```

Make sure `~/.local/bin` is in `PATH` when using the command from a terminal. KDE hotkeys should use the full path printed by the installer.

## KDE Hotkeys

Open:

```text
System Settings → Keyboard → Shortcuts
```

Create application shortcuts using the full installed path:

```text
Alt+E      → /home/YOU/.local/bin/ai-hotkeys explain
Alt+T      → /home/YOU/.local/bin/ai-hotkeys translate
Alt+R      → /home/YOU/.local/bin/ai-hotkeys rewrite
Alt+C      → /home/YOU/.local/bin/ai-hotkeys error
Alt+G      → /home/YOU/.local/bin/ai-hotkeys ask
Meta+Space → /home/YOU/.local/bin/ai-hotkeys menu
```

The Settings window also shows these commands and can open KDE's shortcut settings.

## Fedora KDE Wayland

### Primary Selection

Highlighting text usually places it in Linux Primary Selection. AI Hotkeys first reads it with:

```bash
wl-paste --primary --no-newline
```

This often works in Chrome, Konsole, VS Code, PDF readers, and Telegram without pressing `Ctrl+C`.

If Primary Selection is empty, AI Hotkeys can use `kdotool` plus `ydotool` to issue `Ctrl+C`. For a detected terminal it issues `Ctrl+Shift+C`; it never sends plain `Ctrl+C` to an unknown application because that could interrupt a terminal process. If the active application cannot be identified, it safely falls back to the existing clipboard and shows a short notification.

`xdotool` is never executed in a Wayland session, even when XWayland provides `DISPLAY=:0`. It is reserved for sessions explicitly identified as X11.

### Configure ydotool

Fedora packages `ydotoold` as a system service. Install it:

```bash
sudo dnf install -y ydotool
```

The daemon needs root access to the virtual `uinput` device. The bundled setup creates a private `/run/ydotool/socket` owned by your user, loads `uinput` at boot, and starts the service:

```bash
sudo ./scripts/setup-ydotool "$USER"
```

The installer offers to run this setup but never invokes `sudo` without confirmation. This design does not add the user to the security-sensitive `input` group. The root daemon can inject input, while its control socket is accessible only to the selected user.

Verify:

```bash
systemctl status ydotool.service
ls -l /run/ydotool/socket
ai-hotkeys doctor
```

The official upstream explains why `ydotoold` is mandatory and uses Linux `uinput`: [ReimuNotMoe/ydotool](https://github.com/ReimuNotMoe/ydotool). Fedora package information is available in the [Fedora package index](https://packages.fedoraproject.org/pkgs/ydotool/ydotool/). The service override is intentionally specific to the desktop user who runs AI Hotkeys; re-run the setup with another username to transfer access.

`kdotool` identifies the active KDE Wayland window. If it is unavailable for your Fedora release, Primary Selection and ordinary clipboard fallback still work; blind copy key presses remain disabled.

## X11

On X11, Primary Selection is read with:

```bash
xclip -selection primary -o
```

AI Hotkeys uses `xdotool` for safe copy/paste automation after identifying the active X11 window. `wl-clipboard` and `ydotool` are not required for an X11-only session, but keeping them installed makes switching sessions seamless.

## Text Selection Order

For Explain, Rewrite, and Error:

1. Read non-empty Primary Selection.
2. If enabled, identify the active application and copy with the appropriate shortcut.
3. Fall back to the regular clipboard.
4. If that clipboard contains the last AI Hotkeys prompt, use `last_source` from session cache.

For Translate:

1. Use only a fresh Primary Selection or successful automatic copy.
2. Open Google Translate with `sl=auto`, configured target language, and URL-encoded text.
3. If the text exceeds `translate.max_chars`, keep the full text in clipboard and open empty Google Translate.

For Ask:

1. Use only a fresh Primary Selection or successful automatic copy.
2. Paste the selected text without a prompt template.
3. If no fresh selection exists, open a blank ChatGPT tab.

Ask never uses stale clipboard or session-cache text.

## Session Cache

The cache lives at:

```text
$XDG_RUNTIME_DIR/ai-hotkeys/session.json
```

It stores the last source text, its SHA-256 hash, the hash of the last generated prompt, and an update timestamp. It is not request history and disappears with the user's runtime session. Files and directories are created with user-only permissions.

## Configuration

Settings are stored in `~/.config/ai-hotkeys/config.toml`:

```toml
browser_command = "google-chrome"
chatgpt_url = "https://chatgpt.com/"
open_new_tab = true

auto_copy = true
auto_paste = true
auto_send = false

copy_delay_ms = 300
browser_open_delay_ms = 2200
paste_delay_ms = 300

notifications_enabled = true
notifications_verbose = false
large_text_warning_enabled = true
max_chars = 12000
duplicate_action_window_ms = 900

terminal_app_ids = ["konsole", "org.kde.konsole", "kitty", "alacritty"]

[translate]
url = "https://translate.google.com/"
source_language = "auto"
target_language = "en"
max_chars = 5000
```

Use `ai-hotkeys settings` for the full editor. Config saves use a temporary file and atomic rename. `auto_send` is permanently false in v2.

Prompt templates live in `~/.config/ai-hotkeys/prompts/`. Explain, Rewrite, and Error use `{{text}}` as the source placeholder. Ask and Translate do not use templates; `translate.txt` remains only for v2.0 compatibility.

`duplicate_action_window_ms` prevents a rapid second invocation of the same hotkey from opening another tab. Different actions do not block each other.

## Diagnostics

Run:

```bash
ai-hotkeys doctor
```

The report includes the session type, selected clipboard/selection/input backends, real ydotool daemon reachability, dependency status, config/cache paths, and only clipboard length plus a short SHA-256 digest. It never prints clipboard or selected content or runs xdotool on Wayland.

## Troubleshooting

### Prompt is copied but not pasted on Wayland

Run `ai-hotkeys doctor`. `ydotool_ready` should be `yes` and `input_backend` should be `ydotool`. If not, check the reported reason, service, and private socket, then re-run `sudo ./scripts/setup-ydotool "$USER"` from the project directory.

The prompt remains in the ordinary clipboard, so manual `Ctrl+V` is always available.

### Selection is not detected

Test it without exposing content:

```bash
ai-hotkeys doctor
```

Check `primary_selection`, `wl-paste`, and `kdotool`. Some applications do not publish Primary Selection; in that case automatic copy or the v1 clipboard fallback is used.

### Konsole copy interrupts a command

AI Hotkeys sends `Ctrl+Shift+C` only when the active app matches `terminal_app_ids`. Add the terminal's application ID in Settings. If active-window detection fails, AI Hotkeys does not send a copy shortcut.

### Chrome opens too early or too slowly

Adjust `browser_open_delay_ms` and `paste_delay_ms` in Settings. The exact prompt is written to the clipboard again immediately before paste.

### PySide6 is missing

Re-run `./install.sh`. PySide6 belongs in the application venv, not the system Python environment.

## Privacy

- No OpenAI API or local model is used.
- AI Hotkeys sends no hidden network request itself; it opens user-visible ChatGPT or Google Translate pages.
- Clipboard and selected text are never logged.
- Diagnostics show only lengths and hashes.
- No request history is stored.
- Session cache is temporary.
- Enter is never pressed automatically.

## v1 Compatibility

AI Hotkeys v1 required a manual `Ctrl+C`, built a prompt from the ordinary clipboard, copied it back, opened Chrome, and attempted a paste. All v1 action commands remain available in v2, and ordinary clipboard reading remains the final fallback. Existing config and custom prompts are migrated or preserved during upgrade.

## Uninstall

```bash
./uninstall.sh
```

The installed app, venv, wrapper, and runtime cache are removed. User config and modified prompts are deleted only after confirmation.

## Development

```bash
./scripts/ai-hotkeys --help
python3 -m unittest discover -v
python3 -m compileall ai_hotkeys tests
bash -n install.sh uninstall.sh scripts/ai-hotkeys
```

GUI commands require PySide6. The installer provides it in the installed venv.

## Roadmap

- v1: clipboard actions and best-effort browser paste
- v2.0: Primary Selection, safe automatic copy, session cache, action menu, settings, diagnostics
- v2.1: safe Wayland backend selection, Google Translate, daemon-aware diagnostics, debounce
- v3: optional portal-based Wayland input and more polished launcher navigation
- v4: optional providers or local-model integrations, kept separate from the no-API default

## License

MIT. See [LICENSE](LICENSE).
