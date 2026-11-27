# Project Configuration Guide

This document provides a detailed explanation of all available options in the `config/config.yaml` file. Properly configuring this file is key to tailoring the application to your specific needs, language, and hardware.

## How Language is Determined

The application chooses which language to use based on this priority order:

1.  **Command-Line Argument (Highest Priority):** Using the `-l` or `--lang` flag (e.g., `python src/main.py -l en`) will always override all other settings.

2.  **Remembered Choice:** the language or model chosen from a running session (`set-lang`, `set-model`), stored in `~/.local/state/vosk-cli-dictation/selection.yaml`. `config.yaml` is never rewritten by the program.

3.  **`default_model` Setting:** a language code from `config.yaml`. With `system` (the factory value, also used when the key is missing), the application follows the language of the session (`LC_ALL`, `LC_MESSAGES`, then `LANG`) if a model for it is installed, and uses English otherwise.

`vosk-cli-dictation --diagnose` prints the language and the model together with the origin of each (`cli`, `selection`, `config` or `system`).

## General Structure of `config.yaml`

The configuration file is organized into logical sections:

```yaml
# Example of the main sections
vosk_models: [...]
default_model: "..."
control_socket: true
audio: [...]
recognition: [...]
sleep: [...]
clipboard: [...]
injection: [...]
language_settings: [...]
refine: [...]
hotkeys: [...]
sound_file: "..."
theme: [...]
```

## Local overrides (`config_local.yaml`)

To keep machine-specific tweaks out of version control, create a
`config_local.yaml` next to the config file actually in use (its path is
printed at launch, and by `vosk-cli-dictation --diagnose`). Any keys it
defines are deep-merged on top of the main configuration: nested sections
merge key by key, so you only repeat the leaves you want to change. The file
is listed in `.gitignore` and is never created automatically.

```yaml
# config_local.yaml — merged over config.yaml, this machine only
language_settings:
  fr:
    voice_commands:
      wake_phrase: "démarre"
      stop_phrase: "zut"
```

A one-word wake or stop phrase is convenient but riskier than the two-word
factory default: a common word is more likely to fire mid-sentence, and a
short word often decodes below `recognition.confidence_threshold`, in which
case a stop phrase is swallowed rather than acted on. Lower that threshold
for the language in the same file if needed.

Set `VOSK_IGNORE_LOCAL_CONFIG=1` to load only `config.yaml` and skip the
overlay for one run (the test suite does this so it always sees the shipped
defaults).

## Configuration Sections in Detail

### `vosk_models`

A list that defines the available Vosk speech recognition models.

-   **`name`** (string): A unique, short name for the model (e.g., `fr`, `en`).
-   **`path_relative`** (string): The relative path to the unzipped Vosk model folder. Resolved
    against, in order, `$XDG_DATA_HOME/vosk-models/` (default `~/.local/share/vosk-models/`),
    `/usr/share/vosk-models/`, then the project root when running from a Git checkout — the
    first of these that actually contains the folder wins. Can also be given as an absolute
    path, which always takes priority. See the manpage, CONFIGURATION section, for the full
    cascade.

```yaml
vosk_models:
  - name: "en"
    path_relative: "vosk-model/vosk-model-small-en-us-0.15"
  - name: "fr"
    path_relative: "vosk-model/vosk-model-small-fr-0.22"
  - name: "de"
    path_relative: "vosk-model/vosk-model-small-de-0.15"
  - name: "es"
    path_relative: "vosk-model/vosk-model-small-es-0.42"
  - name: "zh"
    path_relative: "vosk-model/vosk-model-small-cn-0.22"
```

A model that is declared but not present on disk is reported at startup and skipped; startup only fails if no model at all can be loaded.

### `default_model`

The language of the speech model to load at startup: a language code that matches a `name` in the `vosk_models` list, or `system` — the factory value, also used when the key is missing — to follow the session language (`LC_ALL`, `LC_MESSAGES`, then `LANG`) when a model for that language is installed, and English otherwise. A language given with `-l`, or remembered from a running session, takes precedence.

```yaml
default_model: system
```

### `control_socket`

Boolean, default `true`. When enabled, the running session listens on a Unix socket at `$XDG_RUNTIME_DIR/vosk-cli-dictation.sock` (mode `0600`) so the control subcommands (`--toggle`, `--sleep-toggle`, `--status`, `--stop`, …) can drive it. Set to `false` to disable the socket entirely; the tool then remains usable interactively but cannot be controlled from a bound shortcut.

```yaml
control_socket: true
```

### `audio`

Parameters for your microphone.

-   **`sample_rate`** (integer): The sample rate your model was trained on (usually `16000`).
-   **`channels`** (integer): Number of audio channels (should be `1` for mono).
-   **`frames_per_buffer`** (integer): `2048` or `4096` are common values.
-   **`buffer_size`** (integer): The size of the audio buffer.
-   **`queue_max_chunks`** (integer): Maximum depth of the audio queue, in `buffer_size` chunks (`16` ≈ 2 s). When recognition falls behind, the oldest chunk is dropped rather than letting latency drift; an overflow counter is surfaced in `--status` and `--diagnose`.

```yaml
audio:
  sample_rate: 16000
  channels: 1
  frames_per_buffer: 4096
  buffer_size: 2048
  queue_max_chunks: 16
```

### `recognition`

Parameters for the Vosk recognition engine.

-   **`confidence_threshold`** (float, 0.0-1.0, default `0.55`): a voice trigger phrase (wake or stop) is only acted on when the average confidence of its words reaches this value. Below it, a wake phrase is treated as ordinary text; a **stop** phrase is swallowed — neither acted on nor typed into the document — and a hint is printed. Can be overridden per language with a key of the same name under `language_settings.<lang>`.
-   **`restricted_grammar_in_listening`** (boolean, default `true`): while listening for the wake phrase, decode with a Kaldi grammar restricted to that phrase. CPU at rest drops sharply for most models, at the cost of rebuilding the full recognizer on wake. Set to `false` to keep the full recognizer running in the listening state. Can be overridden per language with a key of the same name under `language_settings.<lang>` — the factory config disables it for `es`, where the small model decodes the restricted grammar more slowly than the full one.
-   **`restricted_stop_in_dictation`** (boolean, default `false`, experimental): while dictating, run a second lightweight recognizer restricted to the stop phrase, alongside the full one. It provides a high-confidence stop signal independent of `confidence_threshold` — the same mechanism used for the wake phrase while listening. Overridable per language under `language_settings.<lang>`; set to `false` on hardware where the extra restricted decode per audio block is too costly (it is roughly 5× cheaper than the full decode).
-   **`endpoint_hold_ms`** (integer, default `750`): while dictating, how long the end of an utterance announced by Vosk must hold before its text is typed. Without this delay the full model loses a word said after a short pause, typically a final "period". A larger value keeps more late words and types later; `0` types at the first announcement. Punctuation words said on their own are typed at the first announcement. Overridable per language. A stop by shortcut, icon or subcommand types what has already been said without waiting.

```yaml
recognition:
  confidence_threshold: 0.55
  restricted_grammar_in_listening: true
  restricted_stop_in_dictation: false
  endpoint_hold_ms: 750
```

### `sleep`

-   **`releases_device`** (boolean, default `true`): in sleep mode, close the audio stream so the microphone is fully released (its LED goes off) and another program can use it; reopening on wake takes about 200 ms. Set to `false` to only stop the stream without closing it — the device stays claimed but wake is marginally faster.

```yaml
sleep:
  releases_device: true
```

### `clipboard`

Text is injected by placing it on the clipboard and simulating a paste.

-   **`restore`** (boolean, default `true`): put the user's previous clipboard content back after pasting. A non-text clipboard (an image, for instance) is never saved or overwritten. Can also be disabled per run with `--no-clipboard-restore`.
-   **`restore_delay_ms`** (integer, default `400`): the maximum window, polled in short slices, left for the target application to read the selection before the clipboard is restored. The wait stops early if the clipboard has already changed (another owner took over).
-   **`defer_restore`** (boolean, default `false`): when `true`, the clipboard is not restored between dictated segments; the original content is put back once at the end of the session (pause, `--finalize`, sleep, or exit). This removes the "pastes the previous clipboard content" race seen under Wayland with GTK applications, at the cost of the clipboard not being restored while you dictate.
-   **`confirm_timeout_ms`** (integer, default `500`): maximum time to wait for confirmation that the clipboard actually holds our text before sending the paste keystroke.

```yaml
clipboard:
  restore: true
  restore_delay_ms: 400
  defer_restore: false
  confirm_timeout_ms: 500
```

### `injection`

-   **`paste_combo`** (string, default `ctrl+v`) and **`terminal_paste_combo`** (default `ctrl+shift+v`): the key combination used to paste. Under X11 the window class of the focused window is checked against `terminal_window_classes` to pick the right one automatically; under Wayland there is no focused-window API, so `paste_combo` is used unless you override it.
-   **`terminal_window_classes`** (list): window classes treated as terminals (X11 only).
-   **`ydotool_keycodes`** (mapping): physical Linux keycodes, used only on the `ydotool` fallback path. Override these under a non-QWERTY layout if that fallback is actually in use; the nominal Wayland path (`wtype`) works by keysym and is layout-independent.

```yaml
injection:
  paste_combo: "ctrl+v"
  terminal_paste_combo: "ctrl+shift+v"
  terminal_window_classes: ["konsole", "gnome-terminal-server", "xterm", "st", "alacritty", "kitty", "foot"]
  ydotool_keycodes: {}
```

### `language_settings`

This section contains settings that are specific to a language. The factory
configuration ships five: `en`, `fr`, `de`, `es`, `zh`. A configuration file written by an earlier version receives the block of a language it lacks from the shipped file; the file itself is never rewritten.

-   **`voice_commands`**: the two-word `wake_phrase` and `stop_phrase` for this language. Two words so an ordinary sentence never triggers them. Accents do not count when the phrase is compared with what is heard: `demarre` matches "démarre". (The former single-word `start_word` / `stop_word` keys are still read if present, for backward compatibility.)
-   **`punctuation`**: A dictionary to automatically insert punctuation, organized into logical groups. Spanish `¿` and `¡` are inserted only by explicit commands (`"abrir interrogación"`, `"abrir exclamación"`), never automatically. Two optional keys, set per language under `language_settings.<lang>.punctuation`, control the recognition mode: **`mode`** (`"inline"` by default, or `"explicit"`) and **`trigger`** (the word that gates punctuation in `explicit` mode, e.g. `"ponctuation"` for French, `"punctuation"` for English). In `explicit` mode a punctuation command is only converted when the `trigger` immediately precedes it — the trigger is then consumed and never typed; otherwise the words are typed literally (`"ponctuation virgule"` → `,`, but a bare `"virgule"` stays a word). The trigger word is only consumed when a known command follows it, so it can still be dictated as an ordinary word elsewhere. Use `explicit` when you dictate prose that mentions punctuation by name; keep `inline` for fast formal dictation.
-   **`typography`**: per-language output rules — see below.
-   **`recognition_aliases`**: Corrects common recognition errors from Vosk. The shipped table holds only generic, uncontroversial fixes (e.g. `"de points": "deux points"`); the French table also ships the dash homophones `"tirer"`, `"tirés"`, `"tirait"`, `"tirez"` (all mapping to `"tiret"`), because the small French model renders the dash command that way. Corpus-specific corrections live in `config/config.example.yaml`, to copy and adapt.
-   **`isolated_aliases`**: Like `recognition_aliases`, but applied only when the whole utterance is that single word. The French table ships `"poids": "point"` and `"gueule": "virgule"`: the full French model hears "poids" for a lone "point" and "gueule" for a lone "virgule", while "le poids" inside a sentence is left alone. Set `isolated_aliases: {}` to switch it off. A configuration file with no `isolated_aliases` key for a language uses the shipped table. A lone "d'interrogation" is read as "point d'interrogation" (`?`): after a pause the model may drop its first word.
-   **`custom_vocabulary`**: A dictionary for case-sensitive corrections, applied after aliases (e.g., `"ia": "IA"`).

#### Per-language overrides of `recognition.*`

Any of these keys, normally set once under the global `recognition` block, can
be overridden for a single language by repeating it under
`language_settings.<lang>` — the per-language value wins. The factory config
uses this for `es` (`restricted_grammar_in_listening: false`).

| key | effect when overridden per language |
|---|---|
| `confidence_threshold` | trigger-phrase confidence gate for that language |
| `restricted_grammar_in_listening` | restricted-grammar decoding while listening |
| `restricted_stop_in_dictation` | experimental second stop recogniser while dictating |
| `wake_discard_ms` | audio discarded right after a wake, to drop a stray word |
| `endpoint_hold_ms` | delay before the text of a finished utterance is typed |

```yaml
language_settings:
  es:
    restricted_grammar_in_listening: false   # per-language override
    confidence_threshold: 0.5                 # per-language override
    voice_commands: [...]
```

```yaml
language_settings:
  fr: # Settings for French
    voice_commands:
      wake_phrase: "active dictée"
      stop_phrase: "stop dictée"
    punctuation:
      mode: inline
      trigger: ponctuation
      simple:
        "virgule": ","
      double:
        "point d'exclamation": "!"
      layout:
        "nouvelle ligne": "\n"
      special:
        "ouvrez la parenthèse": "("
    typography:
      thin_space: true
      space_before: ["?", "!", ":", ";", "»"]
      space_after: [",", ".", ";", ":", "?", "!"]
      capitalize_sentence_start: true
      quote_open: "« "
      quote_close: "»"
    recognition_aliases:
      "de points": "deux points"
    custom_vocabulary:
      "ia": "IA"
```

#### `typography`

Replaces what used to be a hard-coded French branch. Per language:

-   **`thin_space`** (boolean): insert a narrow no-break space (U+202F) before the symbols listed in `space_before`. `true` for French, `false` elsewhere. Disable it if the thin space breaks `grep` or your terminal.
-   **`space_before`** (list): symbols that take a leading separator (a thin space when `thin_space`, otherwise a plain space). Empty for English, German, Spanish and Chinese.
-   **`space_after`** (list): symbols followed by a space.
-   **`capitalize_sentence_start`** (boolean): capitalize the first word of each sentence. German capitalizes only sentence starts — common nouns are left as recognized, since reliable noun capitalization would need a morphological analyzer.
-   **`quote_open`** / **`quote_close`**: opening and closing quotation marks (`« »` for French, `„ "` for German, `“ ”` for Chinese).
-   **`word_spacing`** (boolean, default `true`): `false` for Chinese. The spaces the model puts between words are removed at typing (spaces between two Latin words stay), and punctuation commands are compared character by character, whatever the way the model split them.

#### Chinese

The wake and stop phrases of `language_settings.zh` keep a space between the words of the model's vocabulary (`开始 输入`, `停止 输入`): the restricted grammar used while listening needs it, and the phrase is recognized however the model splits what it hears. `isolated_aliases` is empty for Chinese: a punctuation word said alone may be heard as a homophone (`问好` for `问号`, `都好` for `逗号`), and those words are ordinary Chinese; add a correction there if your voice calls for it.


### `interaction`

How a dictation session starts and stops. Three modes, one active at a time:

```yaml
interaction:
  mode: toggle
  silence_timeout_ms: 700
```

-   **`mode`** (`toggle` | `maintenue` | `silence`, default `toggle`): the shipped default is unchanged from earlier releases — one gesture starts, a separate gesture stops (wake/stop voice phrase, `--dictation-on` / `--dictation-off` / `--finalize`).
    -   **`maintenue`** (push-to-talk): the dictation lasts exactly as long as the key configured under `hotkeys.push_to_talk` is held down. See `hotkeys` below.
    -   **`silence`**: a single press (or the wake phrase) starts the session; it stops and copies itself once `silence_timeout_ms` passes with no decoder output, as soon as at least one word has been captured. A hesitation before speaking never finalizes an empty session.
-   **`silence_timeout_ms`** (integer, default `700`): silence delay for the `silence` mode. Overridable per language under `language_settings.<lang>.silence_timeout_ms`, the same pattern as `recognition.confidence_threshold`.

In every mode, the spoken stop phrase and `--finalize` / `--cancel` keep working as a safety net — no mode removes an existing way to stop.

### `refine`

Refining every finished utterance with `faster-whisper` before it is typed (see the README, "Refining Each Utterance With Whisper"). Nothing changes while `engine` is `none`.

```yaml
refine:
  engine: none
  model: auto
  device: auto
  compute_type: auto
  timeout_ms: 2000
```

-   **`engine`** (`none` | `whisper`, default `none`): `whisper` turns the refinement on. `faster-whisper` must be installed in the Python environment of the dictation (the optional package `vosk-cli-dictation-whisper` adds it, or `pip install faster-whisper` from a Git checkout); `vosk-cli-dictation --diagnose` says whether it is.
-   **`model`** (`auto` | `tiny` | `base` | `small` | `medium` | `large-v3-turbo`, default `auto`): the Whisper size. `auto` gives `large-v3-turbo` when a graphics card serves, and no refinement on a processor, where no size stays under 500 ms per utterance. The weights download at first use under `~/.local/share/vosk-cli-dictation/whisper-models`.
-   **`device`** (`auto` | `cpu` | `cuda`, default `auto`): `auto` takes the card when CTranslate2 sees one and `libcublas.so.12` loads (Debian and Ubuntu: `sudo apt install libcublas12 libcublaslt12`), the processor otherwise. `cuda` without the library is refused with that remedy.
-   **`compute_type`** (default `auto`): `float16` on `cuda`, `int8` on `cpu`; `int8_float16` saves video memory.
-   **`timeout_ms`** (integer, default `2000`): past this delay after the end of an utterance, the text of Vosk is typed as it is and the fallback is counted (`--status`, `--diagnose`, `--info`).

A size chosen from the icon menu or with `set-refine` is remembered in `selection.yaml` and wins over this section; "Revert to the configuration" clears it.

### `hotkeys`

Global keyboard shortcuts via `pynput`. `pynput` watches the X server, so it
is started whenever one is reachable; under Wayland it only sees key events
for windows running through XWayland (many Electron and legacy apps), never
for a focused native-Wayland window. The listener also does not consume the
key event: the combination reaches the focused window too, so pressing it
while the cursor is in a terminal inserts an escape sequence (`^[s` for
`Alt+S`). For control that works everywhere, bind the control subcommands
(`--toggle`, `--finalize`, `--sleep-toggle`) to your desktop's own shortcut
settings instead.

-   **`pynput_enabled`** (boolean, default `true`): honoured on every session type. Set to `false` to never start the `pynput` listener.
-   **`push_to_talk`** (single key name, default `ctrl_r`): the key held down in `interaction.mode: maintenue` (push-to-talk). A single key, not a chord — releasing one key of a chord is ambiguous. Same best-effort X11/XWayland reach as the shortcuts below; under native Wayland, bind a shortcut tool able to tell key-down from key-up (`sway bindsym --release`, `xbindkeys`) to `vosk-cli-dictation --dictation-on` / `--finalize` instead.
-   **`pynput_keys`**: A list of Pynput keys for the shortcut.
-   **`display_name`**: A string shown in the help message.

```yaml
hotkeys:
  pynput_enabled: true
  push_to_talk: "ctrl_r"
  toggle_recording:
    pynput_keys: ["alt_l", "h"]
    display_name: "[Alt+H]"
  finalize_session:
    pynput_keys: ["alt_l", "s"]
    display_name: "[Alt+S]"
  sleep_toggle:
    pynput_keys: ["alt_l", "w"]
    display_name: "[Alt+W]"
```

-   **`toggle_recording`** (default `Alt+H`): starts or pauses the current dictation. While
    paused, the microphone stays active and the voice wake phrase still works.
-   **`finalize_session`** (default `Alt+S`): stops the dictation and copies the accumulated
    text to the clipboard. The chord leaks into the focused window (see above) and misses
    native-Wayland windows — prefer `vosk-cli-dictation --finalize` bound to a desktop shortcut.
-   **`sleep_toggle`** (default `Alt+W`): toggles **sleep mode**, a third state distinct from
    the two above. In sleep mode the audio stream is closed (the microphone is released) and
    recognition is blocked, so CPU use drops to near zero — but the wake phrase cannot be
    heard until sleep mode is toggled off again. Only the `Alt+W` hotkey itself keeps working
    while asleep, since it does not depend on audio. Triggering sleep mode while a dictation
    is in progress stops it cleanly first (as if `Alt+H` had been pressed), so no audio is
    lost mid-sentence.

    ```bash
    # How to test / how to run
    cd ~/git/vosk-cli-dictation/vosk-cli-dictation
    source vosk-env/bin/activate
    python3 src/main.py
    # Alt+W toggles sleep mode; Alt+H toggles dictation; Alt+S finalizes and copies.
    ```

#### Binding shortcuts on KDE Plasma (Wayland)

Under a Plasma Wayland session `pynput` only sees key events from XWayland
windows, so the `hotkeys` section above is unreliable for native-Wayland
windows. Bind the control subcommands to Plasma's own shortcuts instead —
this is the path that works everywhere:

1.  Open **System Settings → Keyboard → Shortcuts → Add New → Command or
    Script**.
2.  Add one entry per action:
    -   `vosk-cli-dictation --toggle` — start or pause dictation
    -   `vosk-cli-dictation --finalize` — stop and copy the accumulated text
    -   `vosk-cli-dictation --sleep-toggle` — enter or leave sleep mode
3.  Assign a key to each — for example `Meta+D`, `Meta+F`, `Meta+W`. Avoid
    `Alt`-based combinations that applications commonly use.
4.  Apply. The shortcut runs the command, which connects to the running
    session through its control socket; no key event reaches the focused
    window, so nothing leaks into a terminal.

If `vosk-cli-dictation` is not on `PATH` (a git checkout rather than a native
package), point the shortcut at the checkout instead — adapt the path
to your clone:

```
~/git/vosk-cli-dictation/vosk-cli-dictation/vosk-env/bin/python3 \
  ~/git/vosk-cli-dictation/vosk-cli-dictation/src/main.py --toggle
```

### `sound_file`

The absolute path to a notification sound file (e.g., `.oga`, `.wav`).

```yaml
sound_file: "/usr/share/sounds/freedesktop/stereo/audio-volume-change.oga"
```

### `theme`

This section allows you to customize the application's colors in the console. The values must be valid `colorama` color names (e.g., `GREEN`, `RED`, `BLUE`).

-   **`ready_message`**: Color of the "Script is ready" message.
-   **`help_text`**: Main color for the help message block.
-   **`help_title`**: Color for titles within the help message.
-   **`info`**, **`success`**, **`warning`**, **`error`**: Colors for status messages.

```yaml
theme:
  ready_message: "GREEN"
  help_text: "BLUE"
  help_title: "CYAN"
  info: "BLUE"
  success: "GREEN"
  warning: "YELLOW"
  error: "RED"
```
