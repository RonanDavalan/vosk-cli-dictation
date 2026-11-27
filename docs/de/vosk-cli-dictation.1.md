% VOSK-CLI-DICTATION(1) vosk-cli-dictation | Benutzerbefehle
% Ronan Davalan
% 2026-09-18

# NAME

vosk-cli-dictation - Offline-Spracherkennung für die Kommandozeile, systemweit verfügbar.

# ZUSAMMENFASSUNG

**vosk-cli-dictation** [**-l** *LANG* | **--lang** *LANG*]

**vosk-cli-dictation** **\--diagnose**

**vosk-cli-dictation** **\--version**

**vosk-cli-dictation** **\--download-model** [*LANG*] [**\--model-size** *small*|*big*]

**vosk-cli-dictation** {**\--status** | **\--toggle** | **\--dictation-on** | **\--dictation-off** | **\--finalize** | **\--cancel** | **\--sleep** | **\--wake** | **\--sleep-toggle** | **\--stop** | **\--info**}

# BESCHREIBUNG

**vosk-cli-dictation** ist ein Kommandozeilen-Diktierwerkzeug für Linux, das von der Offline-Spracherkennungsengine Vosk angetrieben wird. Es nimmt kontinuierlich Audio über das Mikrofon auf und gibt den erkannten Text direkt in die aktuell aktive Anwendung ein (Terminal, Browser, Editor oder ein beliebiges anderes Fenster), sodass es systemweit verwendet werden kann, anstatt nur innerhalb eines einzelnen Programms.

Die gesamte Spracherkennung läuft lokal: weder Audio noch transkribierter Text werden jemals an einen externen Dienst gesendet.

Die Diktierfunktion wird entweder per Sprache (eine konfigurierbare, sprachspezifische Aktivierungs- und Stoppphrase) oder über Steuerungssubbefehle gestartet und gestoppt, die an eine Tastenkombination auf dem Desktop gebunden werden können. Außerdem kann die Funktion in einen Ruhezustand versetzt werden, um das Mikrofon vollständig freizugeben und die Spracherkennung zu deaktivieren, wenn sie nicht benötigt wird, ohne das Programm zu beenden.

Es läuft jeweils nur eine Sitzung pro Benutzer gleichzeitig. Sie öffnet eine private Unix-Socket-Verbindung an `$XDG_RUNTIME_DIR/vosk-cli-dictation.sock` (Modus `0600`); derselbe Befehl, der mit einem Kontrollflag aufgerufen wird (siehe STEUERUNG EINER LAUFENDEN SITZUNG), verbindet sich mit dieser Socket-Verbindung anstatt eine neue Sitzung zu starten.

Text wird injiziert, indem er in die Zwischenablage kopiert und ein Einfügen simuliert wird; daher werden zwei Arten von Werkzeugen benötigt: ein Tastendruck-Simulator und ein Zwischenablage-Werkzeug.
Unter Wayland sind das **wtype** und **wl-clipboard**; fehlt **wtype**, greift der Tastendruck auf **ydotool** zurück (welches den `ydotoold`-Daemon und Zugriff auf `/dev/uinput` benötigt), doch **wl-clipboard** bleibt erforderlich. Unter X11 sind es **xdotool** und **xclip**. Die nativen Pakete hängen von **wl-clipboard** ab (das Debian-Paket empfiehlt zusätzlich **xclip**); ein Git-Checkout muss sie selbst installieren. Ohne Zwischenablage-Werkzeug erreicht der diktierte Text die Zwischenablage nie, und das Einfügen fügt erneut ein, was zuletzt von Hand kopiert wurde. Ihren Benutzer zur Gruppe `input` hinzuzufügen ist nur für den **ydotool**-Rückfall nötig; **wtype** und **xdotool** brauchen das nicht. **vosk-cli-dictation \--diagnose**
zeigt, welche Tools, Audio-Geräte und Zwischenablage-Zugriff verfügbar sind, und beendet dann das Programm.

Globale Hotkeys über `pynput` beobachten den X-Server: unter Wayland erreichen
sie nur Fenster, die über XWayland laufen, niemals ein fokussiertes natives
Wayland-Fenster. Binden Sie die Kontroll-Unterbefehle an die eigenen
Tastenkombinationseinstellungen Ihres Desktops, damit die Steuerung überall
funktioniert.

# OPTIONEN

**-l** *LANG*, **\--lang** *LANG*
:   Erzwingt die Schnittstellen- und Spracherkennungsprache für diese Sitzung
    (`en`, `fr`, `de`, `es` oder `zh`), wobei die gemerkte Auswahl und der Wert `default_model` aus
    der Konfigurationsdatei überschrieben werden. *LANG* muss mit dem Namen eines
    der unter `vosk_models` in der Konfigurationsdatei definierten Modelle übereinstimmen.

**\--version**
:   Zeigen Sie die Version an und beenden Sie das Programm.

**\--diagnose**
:   Überprüfen Sie die Umgebung (Sitzungstyp, Injektions-Backend, Tools, Modelle,
    Audioeingabe, Zwischenablage, Kontrollsocket) und beenden Sie das Programm. Der Exit-Status ist `0`
    wenn alle Prüfungen erfolgreich sind.

**\--download-model** [*LANG*]
:   Lädt das Vosk-Modell für *LANG* (oder die aktuelle Sprache, wenn
    nicht angegeben) nach `~/.local/share/vosk-models/` herunter, prüft dessen
    Prüfsumme und beendet sich dann. Beim ersten Start wird ein Modell auch
    interaktiv angeboten, wenn keines installiert ist.

**\--model-size** *small*|*big*
:   Mit **\--download-model**: das kleine Modell (Standard) oder das
    vollständige Modell (je nach Sprache 1,3 bis 1,9 GB, beim Entpacken etwa
    das Dreifache an freiem Speicherplatz).

# STEUERUNG EINER LAUFENDEN SITZUNG

Jede der folgenden Flags verbindet sich mit dem Socket der laufenden Sitzung,
führt die Aktion aus, gibt den Zustand aus, den die Sitzung beim Empfang des Befehls meldet (`OK DICTÉE`,
`OK ÉCOUTE`, `OK VEILLE`; die Aktion wirkt unmittelbar danach, und **\--status** liefert dann den neuen Zustand) oder `ERR <reason>`, und beendet sich. Sie sollen
an Tastenkombinationen auf dem Desktop gebunden werden.

**\--status**
:   Geben Sie den aktuellen Zustand aus, ohne ihn zu ändern. Ist eine Verfeinerung
    gewählt, nennt eine zweite Zeile ihre Zähler.

**\--info**
:   Gibt den vollständigen Zustand der laufenden Sitzung in einer Zeile aus: `OK`,
    gefolgt von einem JSON-Objekt (`state`, `lang`, `lang_source`, `langs`,
    `model`, `models`, `loading`, `last_error`…).

**\--toggle**
:   Wechselt zwischen Diktat (DICTÉE) und Zuhören (ÉCOUTE).

**\--dictation-on**, **\--dictation-off**
:   Erzwinge Diktierfunktion ein oder aus.

**\--finalize**
:   Die Diktierfunktion beenden und den akkumulierten Text kopieren – entspricht dem Stopp-Befehl.

**\--cancel**
:   Die aktuelle Sitzungspuffer löschen, ohne etwas einzugeben.

**\--sleep**, **\--wake**, **\--sleep-toggle**
:   Einschalten, Ausschalten oder Umschalten des Energiesparmodus (VEILLE).

**\--stop**
:   Beenden Sie die laufende Sitzung sauber.

Vier weitere Anfragen werden direkt in den Socket geschrieben (zum Beispiel
`printf 'set-lang en\n' | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`). Sie ändern eine
laufende Sitzung ohne Neustart:

`set-lang` *fr*|*en*|*de*|*es*|*zh*|*system*
:   Wechselt die Sprache. Das Modell dieser Sprache, in der aktuellen Größe,
    wenn installiert, wird im Hintergrund geladen und ersetzt das aktuelle
    zwischen zwei Äußerungen.

`set-model` *Ordner*
:   Wechselt zu einem installierten Modellordner aus dem Feld `models` von
    **\--info**.

`set-refine` *none*|*whisper:GRÖSSE*
:   Ändert die Verfeinerung jeder Äußerung durch Whisper (GRÖSSE: *tiny*, *base*,
    *small*, *medium*, *large-v3-turbo*). Die Größe wird im Hintergrund geladen,
    während der Text von Vosk getippt wird; beim ersten Gebrauch werden ihre
    Gewichte heruntergeladen. Antwortet `ERR unsupported`, wenn `faster-whisper`
    nicht installiert ist.

`reset-selection`
:   Vergisst die gespeicherte Auswahl, die Verfeinerung eingeschlossen, und kehrt
    zu dem zurück, was `config.yaml` oder die Systemsprache ergibt. Sie nimmt
    kein Argument.

Alle vier antworten sofort `OK <Zustand>` oder `ERR bad-argument`, `ERR no-model`,
`ERR busy`. Schlägt das Laden fehl, bleibt das aktuelle Modell, und `last_error`
in **\--info** nennt den Grund. Die Auswahl wird in `selection.yaml` gespeichert.

# SPRACHBEFEHLE

Der Aktivierungsausdruck und der Stoppausdruck bestehen jeweils aus zwei Wörtern und können pro Sprache unter `language_settings.<lang>.voice_commands` konfiguriert werden. Es werden zwei Wörter anstelle von einem verwendet, damit ein normaler Satz diese nicht auslöst. Mit der Werkseinstellung:

Englisch
:   Sagen Sie **"start dictation"**, um zu beginnen, **"stop dictation"**, um zu beenden, und kopieren Sie das Ergebnis in die Zwischenablage.

Französisch
:   **"active dictée"** / **"stop dictée"**.

Deutsch
:   **"diktat starten"** / **"diktat stoppen"**.

Spanisch
:   **"iniciar dictado"** / **"terminar dictado"**.

Chinesisch
:   **"开始 输入"** / **"停止 输入"**. Chinesischer Text wird ohne Leerzeichen
    zwischen den Zeichen getippt, mit vollbreiten Satzzeichen (`逗号` ，, `句号` 。,
    `问号` ？).

Eine Auslösephrase wird nur berücksichtigt, wenn die durchschnittliche
Erkennungsgenauigkeit ihrer Wörter `recognition.confidence_threshold` überschreitet
(Standardwert `0.55`, pro Sprache überschreibbar). Eine Stoppphrase, die unter dem
Schwellenwert erkannt wird, wird verschluckt — weder ausgeführt noch in das Dokument
eingegeben — und ein Hinweis wird ausgegeben; wiederholen Sie sie oder verwenden Sie
`--finalize`. Während des Diktierens liefert ein zweiter, auf die Stoppphrase
beschränkter Erkenner ein Stoppsignal mit hoher Konfidenz, unabhängig von diesem
Schwellenwert (`recognition.restricted_stop_in_dictation`, standardmäßig inaktiv, pro
Sprache überschreibbar). Wenn eine Phrase zweimal hintereinander ausgesprochen wird,
wird sie wörtlich eingegeben, anstatt einen Auslöser zu aktivieren.

Während des Diktierens wird der Text einer Äußerung getippt, sobald ihr Ende
`recognition.endpoint_hold_ms` (Standardwert `750`) angehalten hat, damit ein nach
kurzer Pause gesprochenes Wort nicht verloren geht. Ein Stopp per Tastenkürzel,
Symbol oder Unterbefehl tippt das bereits Gesagte.

Die Zeichensetzung und Anordnung von Wörtern (Komma, Punkt, Zeilenumbruch usw.) werden ebenfalls durch Sprache vorgegeben; die vollständige, sprachspezifische Liste ist unter `language_settings.<lang>.punctuation` in der Konfigurationsdatei definiert und wird vom Programm selbst beim Start ausgegeben.

# AUSLÖSEMODI

`interaction.mode` in der Konfigurationsdatei legt fest, wie eine Diktiersitzung startet und stoppt. Standard `toggle`, unverändert gegenüber früheren Versionen: eine Geste startet, eine eigene Geste stoppt (Sprachbefehl, Tastenkombination oder Kontroll-Unterbefehl). Zwei weitere Modi:

**maintenue**
:   Push-to-Talk. Die Diktierfunktion dauert genau so lange, wie die unter `hotkeys.push_to_talk` konfigurierte Taste (Standard `ctrl_r`, eine einzelne Taste, keine Kombination) gedrückt gehalten wird. Best-Effort X11/XWayland, wie die Tastenkombinationen unten; unter nativem Wayland stattdessen ein Tool binden, das Tastendruck von Loslassen unterscheiden kann (`sway bindsym --release`, `xbindkeys`), an **\--dictation-on** / **\--finalize**.

**silence**
:   Ein einzelner Tastendruck (oder das Aktivierungswort) startet die Sitzung; sie stoppt und kopiert sich selbst, sobald `interaction.silence_timeout_ms` (Standard `700`, pro Sprache überschreibbar) ohne Decoder-Ausgabe verstrichen ist, sofern mindestens ein Wort erfasst wurde — ein Zögern vor dem Sprechen beendet nie eine leere Sitzung.

In allen drei Modi bleiben das gesprochene Stoppwort sowie **\--finalize** / **\--cancel** als Sicherheitsnetz aktiv.

# TASTENBELEGUNGEN

Globale `pynput`-Hotkeys werden aktiviert, sobald ein X-Server erreichbar ist und `hotkeys.pynput_enabled` wahr ist. `pynput` beobachtet den X-Server, daher erreichen die Hotkeys unter Wayland nur Fenster, die über XWayland laufen (viele Electron- und Alt-Anwendungen), niemals ein fokussiertes natives Wayland-Fenster; die an eine Desktop-Verknüpfung gebundenen Kontroll-Unterbefehle decken jedes Fenster ab. Der `pynput`-Listener verbraucht das Tastenereignis ebenfalls nicht: die Kombination erreicht auch das fokussierte Fenster, sodass ihre Verwendung bei einem Cursor in einem Terminal eine Escape-Sequenz einfügt (zum Beispiel `^[s` für **Alt+S**). Für einen sauberen Stopp aus einem beliebigen Fenster binden Sie stattdessen **\--finalize** (oder **\--toggle**, **\--sleep-toggle**) an eine Desktop-Tastenkombination. Die Werkseinstellungen definieren:

**Alt+H**
:   Aktiviert oder deaktiviert die Diktierfunktion. Dies pausiert oder setzt die Diktierfunktion fort; es wird **nichts**
    in die Zwischenablage kopiert, im Gegensatz zu **Alt+S** und der Stoppphrase.
    Während der Pause bleibt das Mikrofon aktiv und die Aktivierungsphrase funktioniert weiterhin.

**Alt+S**
:   Hält die aktuelle Diktierfunktion an und kopiert den erfassten Text in die Zwischenablage – entspricht der Stopp-Phrase. Die Kombination gelangt auch in das fokussierte Fenster (siehe oben) und verfehlt native Wayland-Fenster; bevorzugen Sie **\--finalize**, an eine Desktop-Tastenkombination gebunden.

**Alt+W**
:   Aktiviert den Energiesparmodus, einen dritten Zustand, der sich von den beiden oben genannten unterscheidet. Im Energiesparmodus wird der Audio-Stream beendet (das Mikrofon wird freigegeben) und die Spracherkennung wird deaktiviert, wodurch die CPU-Auslastung auf nahezu Null sinkt; die Aktivierungsphrase kann erst gehört werden, wenn der Energiesparmodus wieder deaktiviert wird. **Alt+W** selbst funktioniert weiterhin im Energiesparmodus, da es nicht von Audio abhängig ist. Die Aktivierung des Energiesparmodus während einer Diktierfunktion beendet diese sauber, sodass kein Audio während eines Satzes verloren geht.

**Strg+C**
:   Das Programm beenden.

Die ersten drei Hotkeys können im Abschnitt `hotkeys` der Konfigurationsdatei konfiguriert werden. **Strg+C** ist jedoch nicht konfigurierbar: Es ist das Standard-Interrupt-Signal, das immer aktiv ist und niemals über die Konfiguration neu belegt wird.

`hotkeys.push_to_talk` (Standard `ctrl_r`) ist ein vierter, einzelner Tasteneintrag, der nur verwendet wird, wenn `interaction.mode` auf `maintenue` steht — siehe AUSLÖSEMODI oben.

# MANUELLE BEDIENUNGSANWEISUNGEN

Während das Programm läuft, kann es auch über das Terminalfenster gesteuert werden, indem man einen der folgenden Befehle eingibt und die Eingabetaste drückt:

**/cancel**
:   Beendet die aktuelle Aufnahme ohne jegliche Textausgabe.

**/delete-word**
:   Löscht das zuletzt eingegebene Wort.

**/nl**
:   Eine neue Zeile einfügen (simuliert das Drücken der Eingabetaste).

# KONFIGURATION

Das Laufzeitverhalten wird durch eine YAML-Konfigurationsdatei gesteuert: Sie enthält verfügbare Sprachmodelle, Audio-Parameter, den Erkennungssicherheits-Schwellenwert, sprachspezifische Sprachbefehle und Satzzeichen, Hotkeys, Benachrichtigungstöne und das Konsolen-Farbthema.

Die Konfigurationsdatei wird anhand der ersten passenden Regel gefunden; sobald eine Regel zutrifft, werden die restlichen Regeln nicht mehr berücksichtigt.

1. Der Pfad, der in der Umgebungsvariablen **VOSK_CONFIG** angegeben ist, falls diese gesetzt ist. Wird unverändert verwendet; wird niemals automatisch erstellt.
2. `config/config.yaml`, relativ zum Projektverzeichnis, wenn die Ausführung von einem Git-Checkout (Entwicklungsmodus) erfolgt.
3. `$XDG_CONFIG_HOME/vosk-cli-dictation/config.yaml` (Standard: `~/.config/vosk-cli-dictation/config.yaml`). Wird beim ersten Ausführen automatisch aus der Vorlage erstellt, wenn die Installation über ein natives Paket erfolgt.
4. Die vom Paket mitgelieferte Vorlage, schreibgeschützt.

Die aktive Sprache wird in folgender Reihenfolge ausgewählt: zuerst die Option **\--lang**,
falls angegeben; sonst die gemerkte Auswahl (`selection.yaml`); sonst der Wert
`default_model` aus der Konfigurationsdatei, wobei `system` (Werkswert) die
Sprache der Sitzung (`LC_ALL`, `LC_MESSAGES`, dann `LANG`) bedeutet, wenn ein
Modell dafür installiert ist, andernfalls Englisch. **\--diagnose** gibt jeden
Wert mit seiner Herkunft aus.

Siehe **configuration.md** in der Projektdokumentation für die vollständige
Referenz aller Konfigurationsschlüssel.

# DATEIEN

`~/.config/vosk-cli-dictation/config.yaml`
:   Konfigurationsdatei pro Benutzer (Installation über ein natives Paket).

`/usr/share/vosk-cli-dictation/config.yaml`
:   Konfigurationsvorlage für die Fabrik (Installation als natives Paket), schreibgeschützt.

`~/.local/share/vosk-models/`
:   Standardmäßiger Suchpfad für Vosk-Akustikmodelle (Installation über ein natives Paket).

`config/config.yaml`
:   Konfigurationsdatei, die verwendet wird, wenn die Anwendung von einem Git-Repository ausgeführt wird.

`vosk-model/`
:   Standardmäßiger Speicherort, an dem nach Vosk-Spracherkennungsmodellen gesucht wird, wenn die Ausführung von einem Git-Checkout erfolgt.

`~/.local/state/vosk-cli-dictation/selection.yaml`
:   Aus einer laufenden Sitzung gemerkte Sprache und gemerktes Modell; wird beim
    nächsten Start gelesen. Löschen kehrt zur Konfigurationsdatei zurück.

`~/.local/share/vosk-cli-dictation/whisper-models/`
:   Beim ersten Gebrauch einer Größe geladene Whisper-Gewichte (Abschnitt **refine**
    der Konfigurationsdatei).

`$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`
:   Kontroll-Socket der laufenden Sitzung (Modus `0600`). Wird bei einem sauberen
    Beendigungsvorgang entfernt; ein veralteter Socket, der durch einen Absturz
    verbleibt, wird erkannt und beim nächsten Start ersetzt.

# PLATTFORMEN

vosk-cli-dictation wird als native Pakete ausgeliefert: **Debian** 12 und neuer sowie Ubuntu 24.04 und neuer (`sudo apt install ./vosk-cli-dictation_*_all.deb`), **Fedora** (`sudo dnf install ./vosk-cli-dictation-*.noarch.rpm`), **openSUSE** Leap (`sudo zypper install ./vosk-cli-dictation-*.noarch.rpm`) und **Arch** Linux (`sudo pacman -U ./vosk-cli-dictation-*.pkg.tar.zst`). Installation und Diagnose sind im Container validiert; ein Container belegt weder das Mikrofon noch die Tastatureingabe in einer grafischen Sitzung.

# AUSGANGSZUSTAND

**0**
:   Das Programm wurde sauber beendet, auch nach dem Drücken von **Strg+C**.

Nicht Null.
:   Startvorgang fehlgeschlagen: weder **ydotool** noch **xdotool** sind verfügbar, kein
    Spracherkennungsmodell konnte geladen werden oder das Audio-Gerät
    konnte nicht geöffnet werden.

# BEISPIELE

Mit der Standardsprache aus der Konfigurationsdatei starten:

```
vosk-cli-dictation
```

Englisch für diese Sitzung erzwingen:

```
vosk-cli-dictation --lang en
```

# SIEHE AUCH

**vosk-cli-dictation-tray**(1), das Symbol im Benachrichtigungsbereich.

Vosk-Modelle und Downloads: *https://alphacephei.com/vosk/models*

Projekt-Homepage: *https://vosk.davalan.fr/*

# FEHLER

Melden Sie Fehler im Fehlerverfolgungssystem des Projekts:
*https://github.com/RonanDavalan/vosk-cli-dictation/issues*

# AUTOR

Ronan Davalan und die in CONTRIBUTORS.md aufgeführten Mitwirkenden.
