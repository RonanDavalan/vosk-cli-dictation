# Projektkonfigurationsanleitung

Dieses Dokument bietet eine detaillierte Erklärung aller verfügbaren Optionen in der `config/config.yaml` Datei. Die korrekte Konfiguration dieser Datei ist entscheidend, um die Anwendung an Ihre spezifischen Bedürfnisse, Ihre Sprache und Ihre Hardware anzupassen.

Wie Sprache bestimmt wird.

Die Anwendung wählt die zu verwendende Sprache anhand folgender Prioritätsreihenfolge aus:

1.  **Befehlszeilenargument (höchste Priorität):** Die Verwendung des Flags `-l` oder `--lang` (z. B. `python src/main.py -l en`) überschreibt immer alle anderen Einstellungen.

2. **Gemerkte Auswahl:** Die Sprache oder das Modell, das aus einer laufenden Sitzung gewählt wurde (`set-lang`, `set-model`), gespeichert in `~/.local/state/vosk-cli-dictation/selection.yaml`. Das Programm schreibt `config.yaml` nie um.

3.  **Einstellung `default_model`:** ein Sprachcode aus `config.yaml`. Mit `system` (Werkswert, gilt auch, wenn der Schlüssel fehlt) folgt die Anwendung der Sprache der Sitzung (`LC_ALL`, `LC_MESSAGES`, dann `LANG`), wenn ein Modell dafür installiert ist, andernfalls verwendet sie Englisch.

`vosk-cli-dictation --diagnose` gibt Sprache und Modell mit der Herkunft jedes Werts aus (`cli`, `selection`, `config` oder `system`).

## Allgemeine Struktur von `config.yaml`

Die Konfigurationsdatei ist in logische Abschnitte unterteilt:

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

## Konfigurationsbereiche im Detail

### `vosk_models`

Eine Liste, die die verfügbaren Vosk-Spracherkennungsmodelle definiert.

-   **`name`** (String): Ein eindeutiger, kurzer Name für das Modell (z.B. `fr`, `en`).
-   **`path_relative`** (String): Der relative Pfad zum entpackten Vosk-Modellordner.  Wird aufgelöst relativ zu, in der folgenden Reihenfolge: `$XDG_DATA_HOME/vosk-models/` (Standard: `~/.local/share/vosk-models/`),
    `/usr/share/vosk-models/`, dann das Projektverzeichnis, wenn es von einem Git-Checkout ausgeführt wird – der erste dieser Pfade, der tatsächlich den Ordner enthält, gewinnt. Kann auch als absoluter Pfad angegeben werden, welcher immer Vorrang hat.  Siehe die Manpage, Abschnitt KONFIGURATION, für die vollständige Auflösung.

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

Ein Modell, das deklariert, aber nicht auf der Festplatte vorhanden ist, wird beim Start gemeldet und übersprungen; der Startvorgang schlägt nur fehl, wenn überhaupt kein Modell geladen werden kann.

### `default_model`

Die Sprache des beim Start geladenen Sprachmodells: ein Sprachcode, der zu einem `name` in der Liste `vosk_models` passt, oder `system` — der Werkswert, der auch gilt, wenn der Schlüssel fehlt —, um der Sprache der Sitzung zu folgen (`LC_ALL`, `LC_MESSAGES`, dann `LANG`), wenn ein Modell dafür installiert ist, andernfalls Englisch. Eine mit `-l` angegebene oder aus einer laufenden Sitzung gemerkte Sprache hat Vorrang.

```yaml
default_model: system
```

### `control_socket`

Boolean, Standardwert: `true`. Wenn aktiviert, hört die laufende Sitzung an einem Unix-Socket unter `$XDG_RUNTIME_DIR/vosk-cli-dictation.sock` (Modus: `0600`) zu, sodass die Steuerungs-Unterbefehle (`--toggle`, `--sleep-toggle`, `--status`, `--stop`, ...) es steuern können. Setzen Sie den Wert auf `false`, um den Socket vollständig zu deaktivieren; das Tool bleibt dann zwar interaktiv nutzbar, kann aber nicht über einen zugewiesenen Tastenkombination gesteuert werden.

```yaml
control_socket: true
```

### `audio`

Parameter für Ihr Mikrofon.

-   **`sample_rate`** (Integer): Die Abtastrate, mit der Ihr Modell trainiert wurde (normalerweise `16000`).
-   **`channels`** (Integer): Anzahl der Audio-Kanäle (sollte `1` für Mono sein).
-   **`frames_per_buffer`** (Integer): `2048` oder `4096` sind übliche Werte.
-   **`buffer_size`** (Integer): Die Größe des Audio-Puffers.
-   **`queue_max_chunks`** (Integer): Maximale Tiefe der Audio-Warteschlange, in `buffer_size` Blöcken (`16` ≈ 2 Sekunden). Wenn die Erkennung hinterherhinkt, wird der älteste Block verworfen, anstatt die Latenz zu erhöhen; ein Überlaufzähler wird in `--status` und `--diagnose` angezeigt.

```yaml
audio:
  sample_rate: 16000
  channels: 1
  frames_per_buffer: 4096
  buffer_size: 2048
  queue_max_chunks: 16
```

### `recognition`

Parameter für die Vosk-Spracherkennungsengine.

-   **`confidence_threshold`** (float, 0.0-1.0, Standardwert `0.55`): Eine Sprachauslösephrase (Start oder Stopp) wird nur berücksichtigt, wenn die durchschnittliche Konfidenz ihrer Wörter diesen Wert erreicht. Darunter wird eine Startphrase als normaler Text behandelt; eine **Stopp**phrase wird verschluckt — weder ausgeführt noch in das Dokument eingegeben — und ein Hinweis wird ausgegeben. Pro Sprache mit einem gleichnamigen Schlüssel unter `language_settings.<lang>` überschreibbar.
-   **`restricted_grammar_in_listening`** (boolean, Standardwert: `true`): Während des Lauschens nach der Startphrase, wird die Spracherkennung mit einer Kaldi-Grammatik durchgeführt, die auf diese Phrase beschränkt ist. Der CPU-Verbrauch sinkt deutlich, allerdings wird beim Start die vollständige Spracherkennung neu aufgebaut. Setzen Sie den Wert auf `false`, um die vollständige Spracherkennung im "Listening"-Modus aktiv zu halten. Pro Sprache unter `language_settings.<lang>` überschreibbar — die Werkskonfiguration deaktiviert es für `es`, wo das kleine Modell die beschränkte Grammatik langsamer decodiert als die vollständige.
-   **`restricted_stop_in_dictation`** (boolean, Standardwert: `false`, experimentell): Während des Diktierens läuft ein zweiter, auf die Stoppphrase beschränkter Erkenner neben dem vollständigen. Er liefert ein Stoppsignal mit hoher Konfidenz, unabhängig von `confidence_threshold` — derselbe Mechanismus wie für die Startphrase im Lauschzustand. Pro Sprache unter `language_settings.<lang>` überschreibbar; auf `false` setzen auf Hardware, wo die zusätzliche beschränkte Decodierung pro Audioblock zu teuer ist (sie ist etwa 5× günstiger als die vollständige Decodierung).
-   **`endpoint_hold_ms`** (ganze Zahl, Standardwert: `750`): Während des Diktierens, wie lange das von Vosk gemeldete Äußerungsende anhalten muss, bevor der Text getippt wird. Ohne diese Verzögerung verliert das vollständige Modell ein nach kurzer Pause gesprochenes Wort, typischerweise einen abschließenden „Punkt“. Ein größerer Wert behält mehr späte Wörter und tippt später; `0` tippt bei der ersten Meldung. Für sich allein gesprochene Satzzeichenwörter werden bei der ersten Meldung getippt. Pro Sprache überschreibbar. Ein Stopp per Tastenkürzel, Symbol oder Unterbefehl tippt das bereits Gesagte, ohne zu warten.

```yaml
recognition:
  confidence_threshold: 0.55
  restricted_grammar_in_listening: true
  restricted_stop_in_dictation: false
  endpoint_hold_ms: 750
```

### `sleep`

-   **`releases_device`** (boolean, Standardwert: `true`): Im Ruhezustand den Audio-Stream schließen, sodass das Mikrofon vollständig freigegeben wird (die LED erlischt) und ein anderes Programm es verwenden kann; das erneute Öffnen beim Aufwachen dauert etwa 200 ms. Setzen Sie den Wert auf `false`, um den Stream nur anzuhalten, ohne ihn zu schließen – das Gerät bleibt belegt, aber das Aufwachen ist etwas schneller.

```yaml
sleep:
  releases_device: true
```

### `clipboard`

Der Text wird injiziert, indem er in die Zwischenablage kopiert und dann durch eine Simulation eingefügt wird.

-   **`restore`** (Boolean, Standardwert: `true`): Setzt den vorherigen Inhalt der Zwischenablage des Benutzers wieder ein, nachdem ein Einfügen stattgefunden hat. Inhalte der Zwischenablage, die keine Texte sind (z. B. ein Bild), werden niemals gespeichert oder überschrieben. Kann auch pro Ausführung deaktiviert werden (mit `--no-clipboard-restore`).
-   **`restore_delay_ms`** (Integer, Standardwert: `400`): Maximales Zeitfenster, in kurzen Abschnitten abgefragt, das der Zielanwendung zum Lesen der Auswahl gelassen wird, bevor die Zwischenablage wiederhergestellt wird. Die Wartezeit endet früher, wenn sich die Zwischenablage bereits geändert hat (ein anderer Eigentümer hat übernommen).
-   **`defer_restore`** (Boolean, Standardwert: `false`): Bei `true` wird die Zwischenablage zwischen den diktierten Segmenten nicht wiederhergestellt; der ursprüngliche Inhalt wird einmalig am Ende der Sitzung zurückgesetzt (Pause, `--finalize`, Ruhezustand oder Beenden). Das behebt das Problem, dass unter Wayland mit GTK-Anwendungen der vorherige Inhalt der Zwischenablage eingefügt wird, um den Preis einer während des Diktierens nicht wiederhergestellten Zwischenablage.
-   **`confirm_timeout_ms`** (Integer, Standardwert: `500`): Maximale Wartezeit, bis bestätigt wird, dass die Zwischenablage tatsächlich unseren Text enthält, bevor der Einfügetaste-Befehl gesendet wird.

```yaml
clipboard:
  restore: true
  restore_delay_ms: 400
  defer_restore: false
  confirm_timeout_ms: 500
```

### `injection`

-   **`paste_combo`** (String, Standardwert: `ctrl+v`) und **`terminal_paste_combo`** (Standardwert: `ctrl+shift+v`): Die Tastenkombination, die zum Einfügen verwendet wird. Unter X11 wird die Fensterklasse des fokussierten Fensters mit `terminal_window_classes` verglichen, um automatisch die richtige Kombination auszuwählen; unter Wayland gibt es keine API für fokussierte Fenster, daher wird `paste_combo` verwendet, es sei denn, Sie überschreiben sie.
-   **`terminal_window_classes`** (Liste): Fensterklassen, die als Terminals behandelt werden (nur X11).
-   **`ydotool_keycodes`** (Zuordnung): Physische Linux-Tastencodes, die nur auf dem `ydotool` Fallback-Pfad verwendet werden. Überschreiben Sie diese unter einer nicht-QWERTY-Tastaturbelegung, wenn dieser Fallback tatsächlich verwendet wird; der Standard-Wayland-Pfad (`wtype`) funktioniert mit Keysyms und ist unabhängig von der Tastaturbelegung.

```yaml
injection:
  paste_combo: "ctrl+v"
  terminal_paste_combo: "ctrl+shift+v"
  terminal_window_classes: ["konsole", "gnome-terminal-server", "xterm", "st", "alacritty", "kitty", "foot"]
  ydotool_keycodes: {}
```

### `language_settings`

Dieser Abschnitt enthält Einstellungen, die für eine bestimmte Sprache gelten. Die Werkskonfiguration enthält fünf: `en`, `fr`, `de`, `es`, `zh`. Eine von einer früheren Version geschriebene Konfigurationsdatei erhält den Block einer fehlenden Sprache aus der mitgelieferten Datei; die Datei selbst wird nie neu geschrieben.

-   **`voice_commands`**: die zwei Wörter `wake_phrase` und `stop_phrase` für diese Sprache. Zwei Wörter, sodass ein normaler Satz sie nie auslöst. Akzente zählen beim Vergleich mit dem Gehörten nicht: `demarre` erkennt „démarre“. (Die vorherigen, einwortigen Schlüssel `start_word` / `stop_word` werden weiterhin gelesen, falls vorhanden, zur Abwärtskompatibilität.)
-   **`punctuation`**: Ein Wörterbuch, um automatisch Satzzeichen einzufügen, das in logische Gruppen organisiert ist. Spanische Satzzeichen `¿` und `¡` werden nur durch explizite Befehle (`"abrir interrogación"`, `"abrir exclamación"`) eingefügt, niemals automatisch.
-   **`typography`**: Sprachspezifische Ausgaberegeln – siehe unten.
-   **`recognition_aliases`**: Korrigiert häufige Erkennungsfehler von Vosk. Die mitgelieferte Tabelle enthält nur allgemeine, unumstrittene Korrekturen (z. B. `"de points": "deux points"`); die französische Tabelle enthält außerdem die Gedankenstrich-Homophone `"tirer"`, `"tirés"`, `"tirait"`, `"tirez"` (alle auf `"tiret"` abgebildet), weil das kleine französische Modell den Gedankenstrich-Befehl so ausgibt. Korpus-spezifische Korrekturen befinden sich in `config/config.example.yaml`, zum Kopieren und Anpassen.
-   **`isolated_aliases`**: Wie `recognition_aliases`, gilt aber nur, wenn die ganze Äußerung genau dieses eine Wort ist. Die französische Tabelle enthält `"poids": "point"` und `"gueule": "virgule"`: Das vollständige französische Modell versteht „poids“ für ein einzeln gesprochenes „point“ und „gueule“ für ein einzeln gesprochenes „virgule“, während „le poids“ innerhalb eines Satzes unverändert bleibt. Mit `isolated_aliases: {}` wird die Funktion abgeschaltet. Eine Konfigurationsdatei ohne den Schlüssel `isolated_aliases` für eine Sprache verwendet die mitgelieferte Tabelle. Ein einzeln erkanntes „d'interrogation“ wird als „point d'interrogation“ (`?`) gelesen: Nach einer Pause kann das Modell das erste Wort verlieren.
-   **`custom_vocabulary`**: Ein Wörterbuch für korrektursensible Korrekturen, die nach Aliasen angewendet werden (z. B. `"ia": "IA"`).

```yaml
language_settings:
  fr: # Settings for French
    voice_commands:
      wake_phrase: "active dictée"
      stop_phrase: "stop dictée"
    punctuation:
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

Ersetzt eine bisher fest codierte französische Version. Pro Sprache:

-   **`thin_space`** (boolean): Fügt einen schmalen, nicht-umbruchbaren Abstand (U+202F) vor den in `space_before` aufgeführten Symbolen ein. `true` für Französisch, `false` ansonsten. Deaktivieren Sie diese Option, wenn der schmale Abstand `grep` oder Ihr Terminal beeinträchtigt.
-   **`space_before`** (liste): Symbole, die einen führenden Trenner (einen schmalen Abstand, wenn `thin_space`, andernfalls ein normales Leerzeichen) benötigen. Leer für Englisch, Deutsch, Spanisch und Chinesisch.
-   **`space_after`** (liste): Symbole, denen ein Leerzeichen folgt.
-   **`capitalize_sentence_start`** (boolean): Setzt den ersten Wort jedes Satzes groß. Im Deutschen werden nur Satzanfänge großgeschrieben; Eigennamen bleiben unverändert, da eine zuverlässige Großschreibung von Substantiven einen morphologischen Analysator erfordern würde.
-   **`quote_open`** / **`quote_close`**: öffnende und schließende Anführungszeichen (`« »` für Französisch, `„ "` für Deutsch, `“ ”` für Chinesisch).
-   **`word_spacing`** (boolean, Standardwert `true`): `false` für Chinesisch. Die Leerzeichen, die das Modell zwischen Wörter setzt, werden beim Tippen entfernt (Leerzeichen zwischen zwei lateinischen Wörtern bleiben), und Satzzeichenbefehle werden Zeichen für Zeichen verglichen, unabhängig davon, wie das Modell sie trennt.

#### Chinesisch

Aktivierungs- und Stoppphrase von `language_settings.zh` behalten ein Leerzeichen zwischen den Wörtern des Modellvokabulars (`开始 输入`, `停止 输入`): Die eingeschränkte Grammatik beim Lauschen braucht es, und die Phrase wird erkannt, wie auch immer das Gehörte getrennt wird. `isolated_aliases` ist für Chinesisch leer: Ein allein gesprochenes Satzzeichenwort kann als gleich klingendes Wort verstanden werden (`问好` statt `问号`, `都好` statt `逗号`), und das sind gewöhnliche chinesische Wörter; ergänzen Sie dort eine Korrektur, wenn Ihre Stimme es erfordert.

### `interaction`

Wie eine Diktiersitzung startet und stoppt. Drei Modi, jeweils einer aktiv:

```yaml
interaction:
  mode: toggle
  silence_timeout_ms: 700
```

-   **`mode`** (`toggle` | `maintenue` | `silence`, Standard `toggle`): der ausgelieferte Standard ist unverändert gegenüber früheren Versionen — eine Geste startet, eine eigene Geste stoppt (Sprachbefehl, `--dictation-on` / `--dictation-off` / `--finalize`).
    -   **`maintenue`** (Push-to-Talk): Die Diktatur dauert genau so lange, wie die unter `hotkeys.push_to_talk` konfigurierte Taste gedrückt gehalten wird. Siehe `hotkeys` unten.
    -   **`silence`**: Ein einzelner Tastendruck (oder das Aktivierungswort) startet die Sitzung; sie stoppt und kopiert sich selbst, sobald `silence_timeout_ms` ohne Decoder-Ausgabe verstrichen ist, sofern mindestens ein Wort erfasst wurde. Ein Zögern vor dem Sprechen beendet nie eine leere Sitzung.
-   **`silence_timeout_ms`** (Ganzzahl, Standard `700`): Stille-Verzögerung für den Modus `silence`. Pro Sprache überschreibbar unter `language_settings.<lang>.silence_timeout_ms`, gleiches Muster wie `recognition.confidence_threshold`.

In allen drei Modi bleiben das gesprochene Stoppwort sowie `--finalize` / `--cancel` als Sicherheitsnetz aktiv — kein Modus entfernt einen bestehenden Weg zum Stoppen.

### `refine`

Jede beendete Äußerung wird vor dem Tippen mit `faster-whisper` verfeinert (siehe README, „Jede Äußerung mit Whisper verfeinern“). Solange `engine` auf `none` steht, ändert sich nichts.

```yaml
refine:
  engine: none
  model: auto
  device: auto
  compute_type: auto
  timeout_ms: 2000
```

-   **`engine`** (`none` | `whisper`, Standard `none`): `whisper` schaltet die Verfeinerung ein. `faster-whisper` muss in der Python-Umgebung des Diktats installiert sein (das optionale Paket `vosk-cli-dictation-whisper` fügt es hinzu, oder `pip install faster-whisper` aus einer Git-Kopie); `vosk-cli-dictation --diagnose` sagt, ob es das ist.
-   **`model`** (`auto` | `tiny` | `base` | `small` | `medium` | `large-v3-turbo`, Standard `auto`): die Whisper-Größe. `auto` ergibt `large-v3-turbo`, wenn eine Grafikkarte bedient, und keine Verfeinerung auf einem Prozessor, wo keine Größe unter 500 ms pro Äußerung bleibt. Die Gewichte werden beim ersten Gebrauch unter `~/.local/share/vosk-cli-dictation/whisper-models` geladen.
-   **`device`** (`auto` | `cpu` | `cuda`, Standard `auto`): `auto` nimmt die Karte, wenn CTranslate2 eine sieht und `libcublas.so.12` sich laden lässt (Debian und Ubuntu: `sudo apt install libcublas12 libcublaslt12`), sonst den Prozessor. `cuda` ohne die Bibliothek wird mit diesem Rezept abgelehnt.
-   **`compute_type`** (Standard `auto`): `float16` auf `cuda`, `int8` auf `cpu`; `int8_float16` spart Grafikspeicher.
-   **`timeout_ms`** (Ganzzahl, Standard `2000`): nach dieser Frist ab dem Ende einer Äußerung wird der Text von Vosk unverändert getippt und der Rückfall gezählt (`--status`, `--diagnose`, `--info`).

Eine im Menü des Symbols oder mit `set-refine` gewählte Größe wird in `selection.yaml` gespeichert und hat Vorrang vor diesem Abschnitt; „Zur Konfiguration zurückkehren“ löscht sie.

### `hotkeys`

Globale Tastenkombinationen über `pynput`. `pynput` beobachtet den X-Server: es wird gestartet, sobald einer erreichbar ist, und sieht unter Wayland Tasten nur für Fenster, die über XWayland laufen (viele Electron- und Alt-Anwendungen), niemals für ein fokussiertes natives Wayland-Fenster. Der Listener verbraucht das Tastenereignis ebenfalls nicht: die Kombination erreicht auch das fokussierte Fenster, sodass ihre Verwendung bei einem Cursor in einem Terminal eine Escape-Sequenz einfügt (`^[s` für `Alt+S`). Für eine Steuerung, die überall funktioniert, binden Sie stattdessen die Kontroll-Unterbefehle (`--toggle`, `--finalize`, `--sleep-toggle`) an die eigenen Tastenkombinationseinstellungen Ihres Desktops.

-   **`pynput_enabled`** (boolesch, Standardwert: `true`): Wird bei jedem Sitzungstyp berücksichtigt. Setzen Sie den Wert auf `false`, um den `pynput` Listener nie zu starten.
-   **`push_to_talk`** (einzelner Tastenname, Standard `ctrl_r`): die in `interaction.mode: maintenue` (Push-to-Talk) gedrückt gehaltene Taste. Eine einzelne Taste, keine Kombination — das Loslassen einer Taste innerhalb einer Kombination ist mehrdeutig. Gleiche Best-Effort-Reichweite X11/XWayland wie die Tastenkombinationen unten; unter nativem Wayland stattdessen ein Tool binden, das Tastendruck von Loslassen unterscheiden kann (`sway bindsym --release`, `xbindkeys`), an `vosk-cli-dictation --dictation-on` / `--finalize`.
-   **`pynput_keys`**: Eine Liste von Pynput-Tasten für die Tastenkombination.
-   **`display_name`**: Ein String, der in der Hilfenachricht angezeigt wird.

```yaml
hotkeys:
  pynput_enabled: true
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

-   **`toggle_recording`** (Standard: `Alt+H`): Startet oder pausiert die aktuelle Diktierfunktion. Während
    der Pause bleibt das Mikrofon aktiv und die Sprachaktivierungsphrase funktioniert weiterhin.
-   **`finalize_session`** (Standard: `Alt+S`): Stoppt die Diktierfunktion und kopiert den
    gesammelten Text in die Zwischenablage. Die Kombination gelangt in das fokussierte
    Fenster und verfehlt native Wayland-Fenster (siehe oben) — bevorzugen Sie `vosk-cli-dictation --finalize`, an
    eine Desktop-Tastenkombination gebunden.
-   **`sleep_toggle`** (Standard: `Alt+W`): Schaltet den **Energiesparmodus** ein, einen dritten Zustand,
    der sich von den beiden oben genannten unterscheidet. Im Energiesparmodus wird der
    Audiostream geschlossen (das Mikrofon wird freigegeben) und die Spracherkennung wird
    blockiert, sodass die CPU-Auslastung auf nahezu Null sinkt – aber die
    Sprachaktivierungsphrase kann erst wieder erkannt werden, wenn der Energiesparmodus
    wieder ausgeschaltet wird. Nur die **`Alt+W`**-Tastenkombination selbst funktioniert
    weiter, da sie nicht vom Audio abhängt. Das Aktivieren des Energiesparmodus während
    einer laufenden Diktierfunktion stoppt diese sauber (als ob **`Alt+H`** gedrückt
    worden wäre), sodass kein Audio während eines Satzes verloren geht.

    ```bash
    # How to test / how to run
    cd ~/git/vosk-cli-dictation/vosk-cli-dictation
    source vosk-env/bin/activate
    python3 src/main.py
    # Alt+W toggles sleep mode; Alt+H toggles dictation; Alt+S finalizes and copies.
    ```

### `sound_file`

Der absolute Pfad zu einer Sounddatei für Benachrichtigungen (z.B. `.oga`, `.wav`).

```yaml
sound_file: "/usr/share/sounds/freedesktop/stereo/audio-volume-change.oga"
```

### `theme`

Dieser Abschnitt ermöglicht es Ihnen, die Farben der Anwendung in der Konsole anzupassen. Die Werte müssen gültige `colorama` Farbnamen sein (z. B. `GREEN`, `RED`, `BLUE`).

-   **`ready_message`**: Farbe der Meldung "Skript ist bereit".
-   **`help_text`**: Hauptfarbe für den Hilfe-Meldungsbereich.
-   **`help_title`**: Farbe für Titel innerhalb der Hilfe-Meldung.
-   **`info`**, **`success`**, **`warning`**, **`error`**: Farben für Statusmeldungen.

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
