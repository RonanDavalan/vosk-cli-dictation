# src/recognition.py
#
# Thread de reconnaissance : décode l'audio avec Vosk et pilote les trois états
# (DICTÉE, ÉCOUTE, VEILLE). Pourquoi : le décodeur doit changer de grammaire, se
# reconstruire après une trame malformée et échanger son modèle entre deux
# énoncés sans jamais bloquer la capture audio ni l'interface.

import collections
import json
import locale
import queue
import os
import time
import datetime
from vosk import Model, KaldiRecognizer
from config.config import config
from src.i18n import get_translation
from src.silence_flush import SilenceFlush
from src.runtime_state import (
    runtime_state,
    STATE_DICTATING,
    STATE_LISTENING,
    STATE_SLEEPING,
)
from src.voice_commands import (
    normalize_tokens,
    phrase_tokens,
    find_phrase,
    mean_confidence,
)

MODE_FULL = "full"
MODE_LISTENING = "listening"

# Reprise bornée sur trame malformée : une trame malformée ne tue pas le
# thread, on reconstruit le recognizer. Si la reconstruction ne rétablit
# rien — cas observé sur un Raspberry Pi, json.JSONDecodeError à chaque trame,
# Reset() sans effet — on ne boucle pas indéfiniment : au-delà de
# DECODE_ERROR_MAX_CONSECUTIVE trames en échec d'affilée, le thread pose
# stop_event et termine la session proprement. Tout décodage réussi remet le
# compteur à zéro.
DECODE_ERROR_MAX_CONSECUTIVE = 5

# Finition : audio gardé pour un énoncé (la fenêtre de Whisper est de 30 s) et
# marge reprise avant le premier partiel.
REFINE_MAX_AUDIO_S = 30.0
REFINE_PREROLL_S = 0.8

# En DICTÉE, durée pendant laquelle la fin d'énoncé annoncée par Vosk doit tenir
# avant que le texte soit pris. Sans elle, le modèle complet coupe l'énoncé alors
# qu'un mot dit après une courte pause (« point ») est encore en cours de
# décodage, et ce mot n'apparaît dans aucun énoncé. Un énoncé fait des seuls mots
# de ponctuation n'est pas retenu : des signes dits un à un se colleraient
# (« point » puis « virgule » deviendrait « point virgule »).
ENDPOINT_HOLD_MS = 750


def punctuation_phrases(lang: str) -> list:
    """Commandes de ponctuation de la langue, lectures isolées comprises."""
    settings = config.language_settings.get(lang, {})
    phrases = list(settings.get("isolated_aliases") or {})
    for section in (settings.get("punctuation") or {}).values():
        if isinstance(section, dict):
            phrases.extend(section)
    return phrases


def punctuation_words(lang: str) -> set:
    """Mots dont sont faites les commandes de ponctuation de la langue."""
    return {t for phrase in punctuation_phrases(lang) for t in normalize_tokens(phrase)}


def only_punctuation(text: str, lang: str) -> bool:
    """`text` est-il fait des seuls mots de ponctuation ? Sans espacement des
    mots, un idéogramme d'une commande est aussi un mot courant (« 一起 ») :
    seule une suite de commandes entières compte."""
    tokens = normalize_tokens(text)
    if config.typography(lang)["word_spacing"]:
        words = punctuation_words(lang)
        return all(token in words for token in tokens)
    commands = [normalize_tokens(p) for p in punctuation_phrases(lang)]
    reached = {0}
    for i in range(len(tokens)):
        if i in reached:
            reached.update(
                i + len(c) for c in commands if c and tokens[i : i + len(c)] == c
            )
    return len(tokens) in reached


def force_c_numeric_locale():
    """Vosk/Kaldi sérialise les flottants de `SetWords(True)` avec le
    séparateur décimal de `LC_NUMERIC`. Sous une locale à virgule — p. ex.
    `LC_ALL=fr_FR.UTF-8` — `Result()` rend « "conf" : 0,822848 », JSON
    invalide, et `json.loads` casse (jamais reproduit sous locale « C »).

    Appelé au démarrage (`src/main.py`), dans `build_recognizer()`, et — parce
    qu'un essai interactif en conditions réelles (Raspberry Pi) a montré un
    basculement de `LC_NUMERIC` vers la virgule APRÈS le dernier
    `build_recognizer()`, d'une source non identifiée et une seule fois tôt dans
    la session — juste avant chaque `Result()`/`PartialResult()` de la boucle de
    reconnaissance. Idempotent, coût d'un `setlocale` (négligeable), sans effet
    si la locale est déjà neutre."""
    try:
        locale.setlocale(locale.LC_NUMERIC, "C")
    except locale.Error:
        pass


def _diagnostics_dir() -> str:
    """Répertoire d'écriture des captures de diagnostic (chaîne Result() fautive).

    Jamais /tmp, jamais le dépôt de code. Ordre de préférence :
    1. $VOSK_CLI_DIAG_DIR s'il est défini ;
    2. `scripts/diagnostics/` du répertoire tampon, à côté du dépôt de code, s'il
       existe déjà (cas du poste de développement) ;
    3. `~/.local/state/vosk-cli-dictation/diagnostics/` (cas paquet installé).
    """
    env = os.environ.get("VOSK_CLI_DIAG_DIR")
    if env:
        return env
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tampon_scripts = os.path.join(os.path.dirname(repo_root), "scripts")
    if os.path.isdir(tampon_scripts):
        return os.path.join(tampon_scripts, "diagnostics")
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return os.path.join(base, "vosk-cli-dictation", "diagnostics")


def _capture_malformed_result(raw: str) -> str:
    """Écrit la chaîne brute renvoyée par Result()/PartialResult() qui n'a pas
    pu être parsée en JSON. Retourne le chemin écrit, ou '' si l'écriture a
    échoué. Tronque à 1 Kio."""
    snippet = raw[:1024] if isinstance(raw, str) else repr(raw)[:1024]
    try:
        d = _diagnostics_dir()
        os.makedirs(d, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
        path = os.path.join(d, f"vosk-result-malforme_{stamp}.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(snippet)
        return path
    except Exception:
        return ""


# Recognizer secondaire en DICTÉE, à grammaire restreinte sur la phrase
# d'arrêt. Détection d'arrêt de haute confiance, indépendante du garde de
# confiance sur le recognizer complet.
MODE_STOP = "stop"


def put_text(text_queue, text, words, refined=False):
    """Rend un énoncé au thread UI. Un texte affiné porte un troisième élément
    pour que l'UI garde sa casse."""
    _ = get_translation()
    try:
        text_queue.put_nowait((text, words, True) if refined else (text, words))
    except queue.Full:
        print(
            f"\n{config.color_error}"
            f"{_('Text queue full; the UI thread is not consuming. Dropping a result.')}"
            f"{config.RESET}"
        )


def load_model(model_name: str, folder: str = None):
    """
    Charge un modèle Vosk par son nom (p. ex. 'fr'), ou par le dossier d'un
    modèle installé (`folder`, p. ex. le choix mémorisé dans selection.yaml).
    Retourne (model, recognizer, model_name_on_disk) ou (None, None, None) en échec.

    L'objet Model est retourné avec le recognizer pour que le thread de
    reconnaissance puisse reconstruire un recognizer à grammaire restreinte
    pour ÉCOUTE et un complet pour DICTÉE sans recharger le modèle depuis le
    disque.
    """
    _ = get_translation()
    model_path = None
    if folder:
        chosen = config.installed_model(folder, model_name)
        model_path = chosen["path"] if chosen else None
    model_path = model_path or config.get_model_path_by_name(model_name)
    if not model_path:
        # Langue sans modèle déclaré dans config.yaml : un modèle du catalogue
        # installé pour elle (p. ex. un modèle complet téléchargé seul).
        model_path = next(
            (
                m["path"]
                for m in sorted(
                    config.installed_models(), key=lambda m: m["size"] != "small"
                )
                if m["lang"] == model_name
            ),
            None,
        )

    if not model_path:
        for model in config.data.get("vosk_models", []):
            if model["name"] != model_name or os.path.isabs(model["path_relative"]):
                continue
            print(
                f"{config.color_error}{_('No model found for')} '{model_name}'.{config.RESET}"
            )
            print(f"{config.color_info}{_('Searched:')}{config.RESET}")
            for racine in config.model_search_roots(model["path_relative"]):
                print(f"  - {racine}")
            print(
                f"{config.color_info}{_('Download Vosk models from:')} https://alphacephei.com/vosk/models{config.RESET}"
            )
            print(
                f"{config.color_info}{_('Or run:')} vosk-cli-dictation --download-model {model_name}{config.RESET}"
            )
            break
        return None, None, None

    model_name_on_disk = os.path.basename(model_path)

    if not os.path.isdir(model_path):
        print(
            f"{config.color_error}{_('Error: Model folder not found:')} {model_path}{config.RESET}"
        )
        print(
            f"{config.color_info}{_('Please check your config.yaml and ensure the model is unzipped.')}{config.RESET}"
        )
        return None, None, None

    try:
        print(
            f"{config.color_info}{_('Attempting to load model:')} {model_name_on_disk}...{config.RESET}"
        )
        model = Model(model_path)
        recognizer = build_recognizer(model, MODE_FULL)
        print(
            f"{config.color_success}{_('Model loaded successfully:')} {model_name_on_disk}{config.RESET}"
        )
        return model, recognizer, model_name_on_disk
    except Exception as e:
        error_msg = _("Fatal error while loading model '{model_name}': {error}").format(
            model_name=model_name_on_disk, error=e
        )
        print(f"{config.color_error}{error_msg}{config.RESET}")
        return None, None, None


def build_recognizer(model, mode: str):
    """Construit un KaldiRecognizer pour le mode donné.

    - MODE_FULL : vocabulaire complet, utilisé en DICTÉE (et en ÉCOUTE quand
      la grammaire restreinte est coupée).
    - MODE_LISTENING : grammaire restreinte à la phrase de réveil plus
      "[unk]", pour que le décodeur ne fasse presque rien au repos.
      Reconstruit en MODE_FULL au réveil.
    """
    force_c_numeric_locale()
    sample_rate = config.audio["sample_rate"]
    if mode in (MODE_LISTENING, MODE_STOP):
        # ensure_ascii=False est indispensable : Vosk ne déséchappe pas les
        # \uXXXX dans la grammaire, il traiterait « dictée » comme le mot
        # littéral "dictée" et le déclarerait hors vocabulaire.
        phrase = config.WAKE_PHRASE if mode == MODE_LISTENING else config.STOP_PHRASE
        grammar = json.dumps([phrase, "[unk]"], ensure_ascii=False)
        rec = KaldiRecognizer(model, sample_rate, grammar)
    else:
        rec = KaldiRecognizer(model, sample_rate)
    rec.SetWords(True)
    return rec


def _target_mode(state: str) -> str:
    """Mode de recognizer voulu pour un état donné.

    La grammaire restreinte en ÉCOUTE est désactivable par langue : une clé
    `restricted_grammar_in_listening` sous `language_settings.<lang>`
    surcharge le global `recognition.restricted_grammar_in_listening`.
    Coupée pour `es` (la grammaire restreinte y décode plus lentement que la
    grammaire complète, mesuré au banc).
    """
    if state != STATE_LISTENING:
        return MODE_FULL
    per_lang = config.recognition_setting("restricted_grammar_in_listening", True)
    return MODE_LISTENING if per_lang else MODE_FULL


def recognition_thread(
    model,
    recognizer,
    audio_queue: queue.Queue,
    text_queue: queue.Queue,
    control_queue: queue.Queue,
    stop_event,
    display_partials_event,
    wake_event,
    switch=None,
    refiner=None,
    flush=None,
):
    """
    Décode l'audio et pilote la sémantique des commandes vocales.

    - En DICTÉE : les résultats finaux (texte + confiance par mot) vont au
      thread UI, qui gère la phrase d'arrêt et la frappe.
    - En ÉCOUTE : la phrase de réveil est appariée sur un résultat final avec
      garde de confiance — jamais sur un résultat partiel : sous grammaire
      restreinte, les partiels forcent la phrase sur de l'audio ambigu et
      réveilleraient sur « active » seul. Un appariement
      demande au thread UI le passage en DICTÉE et réinitialise le recognizer
      pour ne pas réémettre la phrase.
    - En VEILLE : le thread attend sur wake_event ; au réveil il reconstruit
      le recognizer pour l'état courant.
    - `switch` (src/engine_switch.py) : un modèle chargé en arrière-plan est
      pris entre deux énoncés, jamais au milieu d'un énoncé.
    - `refiner` (src/refine/pipeline.py) : en DICTÉE, l'audio de chaque énoncé
      est gardé depuis la fin du précédent (30 s au plus) ; quand Vosk le
      termine, le texte part à la file de finition, qui le rend dans l'ordre,
      affiné ou repris tel quel. Sans moteur actif, rien n'est gardé.
    - `flush` (runtime_state.UtteranceFlush) : avant un arrêt demandé par
      raccourci, socket ou icône, l'audio en file est décodé et l'énoncé en
      cours est rendu.
    """
    _ = get_translation()
    last_partial_length = 0
    in_progress_label = _("[In progress]")

    chunk_audio_s = config.audio["buffer_size"] / config.audio["sample_rate"]
    last_rtf_warning = 0.0
    # Cadence fixe du log d'erreur de décodage : une trame malformée est
    # journalisée au plus une fois toutes les DECODE_ERROR_THROTTLE_S secondes.
    last_decode_error_warning = 0.0
    DECODE_ERROR_THROTTLE_S = 5.0
    # Trames en échec de décodage consécutives (remis à zéro par tout décodage
    # réussi) et capture unique de la chaîne fautive pour la session.
    consecutive_decode_errors = 0
    malformed_result_captured = False

    conf_threshold = config.recognition_setting("confidence_threshold", 0.55)
    wake_tokens = phrase_tokens(config.WAKE_PHRASE)
    # Après un réveil ÉCOUTE->DICTÉE, l'audio mis en file pendant la
    # reconstruction du recognizer contient la fin de « active dictée » et du
    # silence — décodé, il produisait un mot parasite (« Les »). L'audio est
    # ignoré jusqu'à wake_discard_ms après la transition, et non après la
    # reconstruction : sa durée dépend de la machine et amputait la phrase.
    wake_discard_ms = config.recognition_setting("wake_discard_ms", 300)
    discard_until = 0.0
    endpoint_hold_s = (
        config.recognition_setting("endpoint_hold_ms", ENDPOINT_HOLD_MS) / 1000.0
    )
    # Blocs consécutifs pour lesquels Vosk annonce la fin de l'énoncé.
    endpoint_chunks = 0
    command_lang = config.current_lang
    silence_flush = SilenceFlush(chunk_audio_s)
    # Détecteur d'arrêt à grammaire restreinte en DICTÉE.
    stop_tokens = phrase_tokens(config.STOP_PHRASE)
    restricted_stop_enabled = bool(
        config.recognition_setting("restricted_stop_in_dictation", False)
    )

    # Mode silence — arrêt automatique en DICTÉE après silence_timeout_ms
    # sans résultat (partiel ou final) non vide, une fois qu'au moins un mot a
    # déjà été capté dans la session en cours (sinon une hésitation avant de
    # parler finaliserait une session vide). Réglages relus au point d'échange
    # d'un modèle (swap_point), car la langue peut changer en cours de session.
    interaction_mode = config.interaction_mode
    silence_timeout_s = config.interaction_setting("silence_timeout_ms", 700) / 1000.0
    last_dictation_result_ts = 0.0
    word_captured_in_session = False

    # current_mode volontairement incohérent avec last_state=None : la première
    # itération réconcilie le recognizer avec l'état de départ. Au lancement
    # normal l'appli est en ÉCOUTE avec un recognizer complet ; sans cette
    # réconciliation la grammaire restreinte ne s'activerait jamais au repos.
    current_mode = MODE_FULL
    last_state = None
    # Après avoir demandé une transition, on cesse de détecter jusqu'à ce que
    # l'état ait réellement changé (évite les demandes en rafale, le temps que
    # le thread UI traite la control_queue).
    pending_wake = False
    # Transition comptée par runtime_state quand la demande part : toute
    # transition ensuite la lève, vue ou non par cette boucle.
    request_epoch = 0
    # Recognizer d'arrêt (None hors DICTÉE ou si désactivé) et verrou
    # anti-rafale symétrique de pending_wake.
    stop_rec = None
    pending_stop = False

    def clear_partial():
        nonlocal last_partial_length
        if last_partial_length > 0:
            print(f"\r{' ' * last_partial_length}\r", end="", flush=True)
            last_partial_length = 0

    def rebuild_for(state):
        nonlocal recognizer, current_mode
        want = _target_mode(state)
        if want != current_mode:
            recognizer = build_recognizer(model, want)
            current_mode = want
        else:
            try:
                recognizer.Reset()
            except Exception:
                pass

    def request_wake():
        nonlocal pending_wake, request_epoch
        try:
            control_queue.put_nowait("DICTATION_ON")
            request_epoch = runtime_state.transitions()
            pending_wake = True
        except queue.Full:
            print(
                f"\n{config.color_error}"
                f"{_('Control queue full; the UI thread is not responding.')}"
                f"{config.RESET}"
            )

    def rebuild_stop_rec(state):
        """(Re)construit le recognizer d'arrêt en DICTÉE, le libère ailleurs.
        Reset s'il existe déjà pour repartir d'un flux propre."""
        nonlocal stop_rec
        if state == STATE_DICTATING and restricted_stop_enabled:
            if stop_rec is None:
                stop_rec = build_recognizer(model, MODE_STOP)
            else:
                try:
                    stop_rec.Reset()
                except Exception:
                    pass
        else:
            stop_rec = None

    # Arrêt demandé par le silence : l'énoncé en cours reste à rendre.
    stop_keeps_utterance = False

    def request_stop(keep_utterance=False):
        nonlocal pending_stop, request_epoch, stop_keeps_utterance
        try:
            control_queue.put_nowait("FINALIZE_SESSION")
            request_epoch = runtime_state.transitions()
            pending_stop = True
            stop_keeps_utterance = keep_utterance
        except queue.Full:
            print(
                f"\n{config.color_error}"
                f"{_('Control queue full; the UI thread is not responding.')}"
                f"{config.RESET}"
            )

    def check_silence_timeout():
        """Pousse FINALIZE_SESSION (même chemin que la phrase d'arrêt) si le
        mode silence est actif, qu'un mot a déjà été capté, et qu'aucun
        résultat non vide n'est arrivé depuis silence_timeout_s."""
        if (
            interaction_mode == "silence"
            and word_captured_in_session
            and not pending_stop
            and time.monotonic() - last_dictation_result_ts >= silence_timeout_s
        ):
            request_stop(keep_utterance=True)

    def stop_rec_hit(data) -> bool:
        """Alimente le recognizer d'arrêt avec `data` et dit si la phrase d'arrêt
        vient d'être reconnue.

        Conservateur (un faux positif sur voix réelle l'impose) :
        - seulement sur un FINAL (les partiels sous grammaire restreinte sont
          instables et « forcent » la phrase sur de l'audio ambigu) ;
        - le texte du final doit être EXACTEMENT la phrase d'arrêt, pas la
          contenir ;
        - confiance moyenne des mots ≥ conf_threshold (une correspondance
          forcée sur de l'audio ambigu score bas).
        """
        try:
            if not stop_rec.AcceptWaveform(data):
                stop_rec.PartialResult()  # draine le partiel, jamais déclencheur
                return False
            res = json.loads(stop_rec.Result())
            toks = normalize_tokens(res.get("text", ""))
            if toks != stop_tokens:
                return False
            return (
                mean_confidence(res.get("result", []), 0, len(stop_tokens))
                >= conf_threshold
            )
        except Exception:
            return False

    # Un partiel non vide veut dire qu'un énoncé est en cours.
    utterance_open = False

    # Audio de l'énoncé en cours pour la finition. Le premier partiel non vide
    # (voice_mark) arrive après le début de la voix : on remonte de
    # REFINE_PREROLL_S pour ne pas la couper, et on laisse de côté le silence
    # qui précède, sur lequel un moteur de finition invente du texte.
    refine_max_chunks = (
        max(1, int(REFINE_MAX_AUDIO_S / chunk_audio_s)) if chunk_audio_s > 0 else 1
    )
    refine_preroll_chunks = (
        int(REFINE_PREROLL_S / chunk_audio_s) + 1 if chunk_audio_s > 0 else 0
    )
    utterance_audio = collections.deque()
    voice_mark = None

    def refine_wanted():
        return refiner is not None and (refiner.active() or refiner.pending() > 0)

    def forget_utterance_audio():
        nonlocal voice_mark
        utterance_audio.clear()
        voice_mark = None

    def keep_audio(data):
        nonlocal voice_mark
        utterance_audio.append(data)
        if len(utterance_audio) > refine_max_chunks:
            utterance_audio.popleft()
            if voice_mark is not None:
                voice_mark = max(0, voice_mark - 1)

    def take_utterance_audio():
        nonlocal voice_mark
        start = 0 if voice_mark is None else max(0, voice_mark - refine_preroll_chunks)
        pcm = b"".join(list(utterance_audio)[start:])
        forget_utterance_audio()
        return pcm

    def is_command_utterance(text):
        tokens = normalize_tokens(text)
        return (
            find_phrase(tokens, stop_tokens) != -1
            or find_phrase(tokens, wake_tokens) != -1
        )

    def hand_over_text(text, words):
        """Donne le texte final d'un énoncé de DICTÉE à l'UI, par la file de
        finition quand un moteur est actif ou qu'un énoncé précédent y attend
        encore (l'ordre de frappe est celui des énoncés)."""
        pcm = take_utterance_audio()
        if not refine_wanted():
            put_text(text_queue, text, words)
            return
        command = is_command_utterance(text)
        if command and refiner.active():
            runtime_state.note_refine("skipped")
        refiner.submit(
            text,
            words,
            pcm,
            config.current_lang,
            refine=refiner.active() and not command,
            guard=lambda refined: not is_command_utterance(refined),
        )

    def worth_holding() -> bool:
        """L'énoncé en cours porte-t-il autre chose que de la ponctuation ?"""
        partial = json.loads(recognizer.PartialResult()).get("partial", "")
        return not only_punctuation(partial, command_lang)

    def finish_utterance():
        """Décode l'audio déjà en file et rend l'énoncé en cours."""
        nonlocal utterance_open, endpoint_chunks
        force_c_numeric_locale()
        # La file continue de se remplir : seuls les blocs déjà présents comptent.
        for _i in range(audio_queue.qsize()):
            try:
                data = audio_queue.get_nowait()
            except queue.Empty:
                break
            if time.monotonic() < discard_until:
                continue
            if refine_wanted():
                keep_audio(data)
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                if result.get("text"):
                    hand_over_text(result["text"], result.get("result", []))
        result = json.loads(recognizer.FinalResult())
        utterance_open = False
        endpoint_chunks = 0
        clear_partial()
        if result.get("text"):
            hand_over_text(result["text"], result.get("result", []))

    def swap_point():
        """Prend le modèle que `switch` a fini de charger, à condition qu'aucun
        énoncé ne soit en cours. Les réglages qui dépendent de la langue sont
        relus, les recognizers refaits sur le nouveau modèle."""
        nonlocal model, recognizer, current_mode, stop_rec, pending_wake, pending_stop
        nonlocal _, in_progress_label, conf_threshold, wake_tokens, wake_discard_ms
        nonlocal endpoint_hold_s, endpoint_chunks, command_lang
        nonlocal \
            stop_tokens, \
            restricted_stop_enabled, \
            interaction_mode, \
            silence_timeout_s
        if switch is None or utterance_open or not switch.has_ready():
            return
        engine = switch.take_ready()
        switch.commit(engine)
        model = engine.model
        _ = get_translation()
        in_progress_label = _("[In progress]")
        conf_threshold = config.recognition_setting("confidence_threshold", 0.55)
        wake_tokens = phrase_tokens(config.WAKE_PHRASE)
        wake_discard_ms = config.recognition_setting("wake_discard_ms", 300)
        stop_tokens = phrase_tokens(config.STOP_PHRASE)
        restricted_stop_enabled = bool(
            config.recognition_setting("restricted_stop_in_dictation", False)
        )
        endpoint_hold_s = (
            config.recognition_setting("endpoint_hold_ms", ENDPOINT_HOLD_MS) / 1000.0
        )
        endpoint_chunks = 0
        command_lang = config.current_lang
        interaction_mode = config.interaction_mode
        silence_timeout_s = (
            config.interaction_setting("silence_timeout_ms", 700) / 1000.0
        )
        clear_partial()
        forget_utterance_audio()
        pending_wake = False
        pending_stop = False
        current_mode = None
        stop_rec = None
        if wake_event.is_set():
            # En VEILLE, la sortie de veille reconstruit tout pour l'état courant.
            rebuild_for(runtime_state.state)
            rebuild_stop_rec(runtime_state.state)

    while not stop_event.is_set():
        swap_point()
        if not wake_event.is_set():
            if wake_event.wait(timeout=1.0):
                clear_partial()
                # Sortie de VEILLE : reconstruire pour l'état courant.
                last_state = runtime_state.state
                pending_wake = False
                pending_stop = False
                current_mode = None  # force la reconstruction
                rebuild_for(last_state)
                rebuild_stop_rec(last_state)
            continue

        if (
            pending_wake or pending_stop
        ) and runtime_state.transitions() != request_epoch:
            pending_wake = False
            pending_stop = False

        # Suivi des transitions d'état pour l'échange de grammaire.
        state = runtime_state.state
        if state != last_state:
            if state == STATE_SLEEPING:
                pass  # géré par wake_event au tour suivant
            else:
                rebuild_for(state)
                rebuild_stop_rec(state)
            if state != STATE_LISTENING:
                pending_wake = False
            if state != STATE_DICTATING:
                pending_stop = False
            forget_utterance_audio()
            silence_flush.forget()
            endpoint_chunks = 0
            # Entrée en DICTÉE -> jeter l'audio capté avant la fin de la fenêtre
            # d'ignorance. Les blocs en file sont les derniers captés : ceux qui
            # suivent la fin de la fenêtre sont gardés.
            if state == STATE_DICTATING and last_state == STATE_LISTENING:
                discard_until = (
                    runtime_state.last_transition() + wake_discard_ms / 1000.0
                )
                late_s = time.monotonic() - discard_until
                keep = max(0, int(late_s / chunk_audio_s)) if chunk_audio_s > 0 else 0
                try:
                    while audio_queue.qsize() > keep:
                        audio_queue.get_nowait()
                except queue.Empty:
                    pass
                # Réarmer le minuteur de silence sur une nouvelle session, sans
                # mot capté tant que le décodeur n'a rien rendu.
                last_dictation_result_ts = time.monotonic()
                word_captured_in_session = False
            last_state = state

        if flush is not None and flush.pending():
            try:
                if state == STATE_DICTATING and (
                    not pending_stop or stop_keeps_utterance
                ):
                    finish_utterance()
            except Exception as e:
                print(
                    f"\n{config.color_error}"
                    f"{_('Recognition error on a frame (recovering):')} {e}"
                    f"{config.RESET}"
                )
            finally:
                flush.complete()

        try:
            data = audio_queue.get(timeout=0.1)

            # Fenêtre d'ignorance juste après le réveil — on jette le bloc sans
            # le décoder, pour que le recognizer complet neuf démarre sur de
            # l'audio propre (pas la fin de « active dictée »).
            if state == STATE_DICTATING and time.monotonic() < discard_until:
                clear_partial()
                continue

            # Garde par trame : un essai interactif en conditions réelles montre
            # que LC_NUMERIC bascule sur une virgule APRÈS le dernier
            # build_recognizer() — source non identifiée, une seule fois, tôt
            # dans la session. Sans cette ligne, le premier final avec mots
            # casse (json.loads sur « "conf" : 0,822848 »), la couche de reprise
            # reconstruit le recognizer et se rétablit — mais l'utilisateur voit
            # un message d'erreur et perd un final. On neutralise la locale
            # numérique juste avant chaque Result()/PartialResult() de la
            # boucle : coût d'un setlocale par trame (~microsecondes), plus
            # aucune trame perdue.
            force_c_numeric_locale()

            if state == STATE_DICTATING and refine_wanted():
                keep_audio(data)

            t0 = time.perf_counter()
            is_final = recognizer.AcceptWaveform(data)
            if chunk_audio_s > 0:
                runtime_state.update_rtf((time.perf_counter() - t0) / chunk_audio_s)
                if runtime_state.rtf_over(0.9):
                    now = time.monotonic()
                    if now - last_rtf_warning >= 5.0:
                        last_rtf_warning = now
                        snap = runtime_state.snapshot()
                        print(
                            f"\n{config.color_warning}"
                            f"{_('Decoding is slower than real time (RTF {rtf}); latency may drift.').format(rtf=snap['rtf_mean'])}"
                            f"{config.RESET}"
                        )

            # Arrêt vocal de haute confiance via le recognizer restreint, avant
            # même que le recognizer complet ait finalisé.
            if (
                state == STATE_DICTATING
                and stop_rec is not None
                and not pending_stop
                and not runtime_state.in_debounce()
            ):
                if stop_rec_hit(data):
                    try:
                        recognizer.Reset()
                    except Exception:
                        pass
                    try:
                        stop_rec.Reset()
                    except Exception:
                        pass
                    clear_partial()
                    request_stop()
                    continue

            if is_final and state == STATE_DICTATING:
                endpoint_chunks += 1
                is_final = (
                    endpoint_chunks - 1
                ) * chunk_audio_s >= endpoint_hold_s or not worth_holding()
                if is_final:
                    endpoint_chunks = 0
            else:
                endpoint_chunks = 0

            # Mot entendu, silence, aperçu vide : Vosk ne le rendrait que bien
            # plus tard, ou d'un bloc avec le mot suivant.
            silence_flush.hear(data)
            if (
                state == STATE_DICTATING
                and not is_final
                and silence_flush.due()
                and not json.loads(recognizer.PartialResult()).get("partial")
            ):
                silence_flush.forget()
                is_final = True

            if is_final:
                utterance_open = False
                result_dict = json.loads(recognizer.Result())
                consecutive_decode_errors = 0
                text = result_dict.get("text", "")
                words = result_dict.get("result", [])

                if state == STATE_LISTENING:
                    if not pending_wake and not runtime_state.in_debounce():
                        tokens = normalize_tokens(text)
                        idx = find_phrase(tokens, wake_tokens)
                        if idx != -1:
                            # Le garde de confiance s'applique dans TOUS les
                            # modes : sous grammaire restreinte, un final
                            # quelconque réveillerait sinon sans garde.
                            conf = mean_confidence(words, idx, len(wake_tokens))
                            if conf >= conf_threshold:
                                try:
                                    recognizer.Reset()
                                except Exception:
                                    pass
                                request_wake()
                    clear_partial()
                    continue

                if state == STATE_DICTATING and text and not pending_stop:
                    last_dictation_result_ts = time.monotonic()
                    word_captured_in_session = True
                    hand_over_text(text, words)
                    clear_partial()
            else:
                partial_dict = json.loads(recognizer.PartialResult())
                consecutive_decode_errors = 0
                partial_text = partial_dict.get("partial", "").strip()
                utterance_open = bool(partial_text)

                if state == STATE_DICTATING and partial_text:
                    last_dictation_result_ts = time.monotonic()
                    word_captured_in_session = True
                    if voice_mark is None and utterance_audio:
                        voice_mark = len(utterance_audio) - 1

                # Aucun réveil sur les partiels : la grammaire restreinte force
                # la phrase de réveil sur de l'audio ambigu (« active » seul
                # réveillerait la dictée) et aucun garde de confiance n'existe
                # sur un partiel. Le réveil se fait uniquement sur un final
                # avec confiance (bloc ci-dessus).

                if display_partials_event.is_set() and partial_text:
                    print(f"\r{' ' * last_partial_length}\r", end="", flush=True)
                    display_text = f"{config.color_info}{in_progress_label} {partial_text}{config.RESET}"
                    print(display_text, end="", flush=True)
                    last_partial_length = len(in_progress_label) + 1 + len(partial_text)
                elif last_partial_length > 0:
                    print(f"\r{' ' * last_partial_length}\r", end="", flush=True)
                    last_partial_length = 0

            if state == STATE_DICTATING:
                check_silence_timeout()

        except queue.Empty:
            if state == STATE_DICTATING:
                check_silence_timeout()
            continue
        except Exception as e:
            # Une erreur sur une trame — au premier chef une json.JSONDecodeError
            # sur Result()/PartialResult() — ne termine pas le décodage. On
            # reconstruit le recognizer : Reset() seul s'est montré sans effet
            # sur un Raspberry Pi (erreur à chaque trame). Si les échecs
            # s'enchaînent au-delà de DECODE_ERROR_MAX_CONSECUTIVE, la
            # reconstruction ne rétablit rien : on pose stop_event et on termine
            # la session proprement plutôt que de boucler à vide. Tout décodage
            # réussi a remis consecutive_decode_errors à zéro plus haut.
            clear_partial()
            consecutive_decode_errors += 1

            if isinstance(e, json.JSONDecodeError) and not malformed_result_captured:
                malformed_result_captured = True
                raw = getattr(e, "doc", "") or ""
                path = _capture_malformed_result(raw)
                where = f" — {path}" if path else ""
                print(
                    f"\n{config.color_error}"
                    f"{_('Malformed decoder output captured:')} {raw[:200]!r}{where}"
                    f"{config.RESET}"
                )

            now = time.monotonic()
            if now - last_decode_error_warning >= DECODE_ERROR_THROTTLE_S:
                last_decode_error_warning = now
                print(
                    f"\n{config.color_error}"
                    f"{_('Recognition error on a frame (recovering):')} {e}"
                    f"{config.RESET}"
                )

            if consecutive_decode_errors >= DECODE_ERROR_MAX_CONSECUTIVE:
                print(
                    f"\n{config.color_error}"
                    f"{_('The recognition engine is not recovering; ending the session. Please restart the tool.')}"
                    f"{config.RESET}"
                )
                stop_event.set()
                break

            try:
                recognizer = build_recognizer(model, current_mode or MODE_FULL)
            except Exception:
                try:
                    recognizer.Reset()
                except Exception:
                    pass
            if stop_rec is not None:
                try:
                    stop_rec = build_recognizer(model, MODE_STOP)
                except Exception:
                    pass
            continue

    clear_partial()
