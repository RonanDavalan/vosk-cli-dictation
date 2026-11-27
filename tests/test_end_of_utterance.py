# Fin d'énoncé : retenue avant de prendre le final, clôture demandée par un
# arrêt, jonction d'un signe dit seul, table `isolated_aliases` d'un fichier
# utilisateur qui n'en porte pas.

import json
import queue
import textwrap
import threading
import time

import pytest

import src.recognition as rec
import src.ui as ui
from config.config import Config, config
from src.runtime_state import UtteranceFlush, runtime_state, STATE_DICTATING
from src.text_processing import TextProcessor

NNBSP = " "
PARTIAL = ("partial", {"partial": "phrase"})


def _final(text):
    return ("final", {"text": text, "partial": text, "result": []})


class FakeRec:
    def __init__(self, script, last=""):
        self.script = list(script)
        self.step = ("partial", {"partial": ""})
        self.last = last
        self.results = 0

    def AcceptWaveform(self, data):
        self.step = self.script.pop(0) if self.script else ("partial", {"partial": ""})
        return self.step[0] == "final"

    def Result(self):
        self.results += 1
        return json.dumps(self.step[1])

    def PartialResult(self):
        return json.dumps(self.step[1])

    def FinalResult(self):
        text, self.last = self.last, ""
        return json.dumps({"text": text})

    def Reset(self):
        pass


def _recognize(fake, monkeypatch, blocks, flush=None, hold_ms=500):
    config.set_language("fr")
    monkeypatch.setitem(config.data["recognition"], "endpoint_hold_ms", hold_ms)
    monkeypatch.setattr(rec, "build_recognizer", lambda model, mode: fake)
    audio_q, text_q, ctrl_q = queue.Queue(), queue.Queue(), queue.Queue()
    stop, display, wake = threading.Event(), threading.Event(), threading.Event()
    wake.set()
    runtime_state.set_state(STATE_DICTATING)
    runtime_state._last_transition = 0.0
    for _ in range(blocks):
        audio_q.put_nowait(b"\x00\x00")
    t = threading.Thread(
        target=rec.recognition_thread,
        args=(object(), fake, audio_q, text_q, ctrl_q, stop, display, wake),
        kwargs={"flush": flush},
        daemon=True,
    )
    t.start()
    time.sleep(0.4)
    stop.set()
    t.join(timeout=2.0)
    return [text_q.get_nowait()[0] for _ in range(text_q.qsize())]


def test_withdrawn_end_of_utterance_keeps_the_late_word(monkeypatch):
    # La fin annoncée puis retirée (un mot arrive) ne rend rien ; la fin qui
    # tient 500 ms (cinq blocs de 128 ms) rend l'énoncé entier, une fois.
    script = [_final("fin")] * 2 + [PARTIAL] + [_final("fin de la phrase point")] * 5
    fake = FakeRec(script)
    assert _recognize(fake, monkeypatch, len(script)) == ["fin de la phrase point"]
    assert fake.results == 1


def test_end_of_utterance_not_held_long_enough_gives_nothing(monkeypatch):
    script = [_final("fin")] * 4
    assert _recognize(FakeRec(script), monkeypatch, len(script)) == []


def test_zero_hold_takes_the_first_final(monkeypatch):
    texts = _recognize(FakeRec([_final("fin")]), monkeypatch, 1, hold_ms=0)
    assert texts == ["fin"]


@pytest.mark.parametrize("said", ["point", "point d'interrogation", "poids"])
def test_punctuation_said_alone_is_not_held(monkeypatch, said):
    script = [_final(said), _final("virgule")]
    assert _recognize(FakeRec(script), monkeypatch, 2) == [said, "virgule"]


def test_flush_returns_the_open_utterance(monkeypatch):
    flush = UtteranceFlush()
    flush.request()
    fake = FakeRec([PARTIAL], last="point")
    assert _recognize(fake, monkeypatch, 1, flush=flush) == ["point"]
    assert not flush.pending()


@pytest.fixture
def interface(monkeypatch):
    typed, copied, failures = [], [], []
    monkeypatch.setattr(
        ui, "type_text", lambda s: (typed.append(s), s not in failures)[1]
    )
    monkeypatch.setattr(ui, "play_sound", lambda: None)
    monkeypatch.setattr(ui, "ensure_clipboard_text", lambda text: True)

    class _Clip:
        @staticmethod
        def copy(text):
            copied.append(text)

    monkeypatch.setattr(ui, "pyperclip", _Clip)
    config.set_language("fr")
    text_q, ctrl_q = queue.Queue(), queue.Queue()
    stop, wake = threading.Event(), threading.Event()
    wake.set()
    flush = UtteranceFlush()
    t = threading.Thread(
        target=ui.ui_thread,
        args=(
            text_q,
            ctrl_q,
            stop,
            TextProcessor("fr"),
            threading.Event(),
            threading.Event(),
            wake,
        ),
        kwargs={"flush": flush},
        daemon=True,
    )
    t.start()
    ctrl_q.put_nowait("DICTATION_ON")
    time.sleep(0.3)
    runtime_state._last_transition = 0.0
    yield text_q, ctrl_q, flush, typed, copied, failures
    stop.set()
    t.join(timeout=2.0)


def _recognition_answers(text_q, flush, text):
    deadline = time.monotonic() + 1.0
    while not flush.pending() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert flush.pending()
    text_q.put_nowait((text, []))
    flush.complete()
    time.sleep(0.3)


@pytest.mark.parametrize(
    "command", ["FINALIZE_SESSION", "TOGGLE_RECORDING", "DICTATION_OFF", "SLEEP_ON"]
)
def test_stop_command_types_the_last_words_first(interface, command):
    text_q, ctrl_q, flush, typed, _copied, _failures = interface
    ctrl_q.put_nowait(command)
    _recognition_answers(text_q, flush, "dernier mot point")
    assert typed == ["Dernier mot. "]
    assert runtime_state.state != STATE_DICTATING


def test_toggle_after_a_flushed_stop_phrase_does_not_restart(interface):
    text_q, ctrl_q, flush, typed, copied, _failures = interface
    ctrl_q.put_nowait("TOGGLE_RECORDING")
    _recognition_answers(text_q, flush, "bonjour stop dictée")
    assert typed == ["Bonjour"] and copied == ["Bonjour"]
    assert runtime_state.state != STATE_DICTATING


def test_a_failed_paste_does_not_stop_typing_the_next_utterances(interface):
    text_q, _ctrl, _flush, typed, _copied, failures = interface
    failures.append("Un")
    text_q.put_nowait(("un", []))
    text_q.put_nowait(("deux", []))
    time.sleep(0.3)
    assert typed == ["Un", " deux"]


@pytest.mark.parametrize(
    "lang,previous,said,expected",
    [
        ("fr", "Tu viens", "point d'interrogation", NNBSP),
        ("fr", "Voici", "deux points", NNBSP),
        ("en", "Are you sure", "question mark", ""),
        ("fr", "Fin de la phrase", "point", ""),
        ("fr", "Attends", "trois petits points", ""),
        ("fr", "Un (", "mot", ""),
        ("fr", "Une ligne", "à la ligne", ""),
        ("fr", "Une, ", "suite", ""),
        ("fr", "Un mot", "suite", " "),
        ("fr", "", "point d'interrogation", ""),
    ],
)
def test_separator_between_utterances(lang, previous, said, expected):
    processor = TextProcessor(lang)
    processor.capitalize_next_word = False
    text = processor.process(said)
    assert processor.separator_before(previous, text) == expected


def test_user_file_without_table_gets_the_shipped_one(tmp_path):
    shipped = textwrap.dedent(
        """
        language_settings:
          fr:
            isolated_aliases:
              "poids": "point"
        """
    )
    (tmp_path / "config.fr.yaml").write_text(shipped, encoding="utf-8")
    data = {"language_settings": {"fr": {}}}
    Config._fill_isolated_aliases(data, (str(tmp_path),))
    assert data["language_settings"]["fr"]["isolated_aliases"] == {"poids": "point"}
    data = {"language_settings": {"fr": {"isolated_aliases": {}}}}
    Config._fill_isolated_aliases(data, (str(tmp_path),))
    assert data["language_settings"]["fr"]["isolated_aliases"] == {}


def test_shipped_templates_of_this_tree_carry_the_french_table(tmp_path):
    data = {"language_settings": {"fr": {}}}
    Config._fill_isolated_aliases(data, (str(tmp_path / "absent"), None))
    assert data["language_settings"]["fr"]["isolated_aliases"]["poids"] == "point"


def test_stop_on_silence_still_returns_a_word_the_preview_never_showed(monkeypatch):
    # L'arrêt sur silence tombe avant le rattrapage : la demande de clôture de
    # l'interface doit encore rendre l'énoncé.
    config.set_language("fr")
    monkeypatch.setattr(type(config), "interaction_mode", "silence")
    monkeypatch.setitem(config.data["interaction"], "silence_timeout_ms", 100)
    fake = FakeRec([_final("bonjour")], last="point")
    monkeypatch.setitem(config.data["recognition"], "endpoint_hold_ms", 0)
    monkeypatch.setattr(rec, "build_recognizer", lambda model, mode: fake)
    audio_q, text_q, ctrl_q = queue.Queue(), queue.Queue(), queue.Queue()
    stop, display, wake = threading.Event(), threading.Event(), threading.Event()
    wake.set()
    flush = UtteranceFlush()
    runtime_state.set_state(STATE_DICTATING)
    runtime_state._last_transition = 0.0
    audio_q.put_nowait(b"\x00\x00")
    t = threading.Thread(
        target=rec.recognition_thread,
        args=(object(), fake, audio_q, text_q, ctrl_q, stop, display, wake),
        kwargs={"flush": flush},
        daemon=True,
    )
    t.start()
    assert ctrl_q.get(timeout=2.0) == "FINALIZE_SESSION"
    flush.request()
    texts = [text_q.get(timeout=1.0)[0], text_q.get(timeout=1.0)[0]]
    stop.set()
    t.join(timeout=2.0)
    assert texts == ["bonjour", "point"]


def test_delete_word_sends_no_backspace_for_text_never_typed(interface, monkeypatch):
    text_q, ctrl_q, _flush, _typed, _copied, failures = interface
    pressed = []
    monkeypatch.setattr(ui, "press_key", pressed.append)
    failures.append(" deux")
    text_q.put_nowait(("un", []))
    text_q.put_nowait(("deux", []))
    time.sleep(0.3)
    ctrl_q.put_nowait("/delete-word")
    time.sleep(0.3)
    assert pressed == []
    ctrl_q.put_nowait("/delete-word")
    time.sleep(0.3)
    assert pressed == ["BackSpace"] * 2
