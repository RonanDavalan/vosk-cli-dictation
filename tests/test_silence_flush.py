# Mot absent de l'aperçu : le texte est demandé au décodeur après un silence.

import array
import json
import queue
import threading
import time

import pytest

import src.recognition as rec
from config.config import config
from src.runtime_state import runtime_state, STATE_DICTATING
from src.silence_flush import SILENCE_S, SilenceFlush

CHUNK_S = 0.128


def _block(level):
    return array.array("h", [level, -level] * 1024).tobytes()


VOICE, QUIET = _block(3000), _block(0)
QUIET_BLOCKS = int(SILENCE_S / CHUNK_S) + 1


def _feed(flush, *blocks):
    for block in blocks:
        flush.hear(block)
    return flush.due()


def test_due_only_after_a_voice_followed_by_the_silence():
    flush = SilenceFlush(CHUNK_S)
    assert not _feed(flush, *[QUIET] * 40)
    assert not _feed(flush, VOICE, *[QUIET] * (QUIET_BLOCKS - 1))
    assert _feed(flush, QUIET)
    flush.forget()
    assert not _feed(flush, *[QUIET] * 40)


def test_a_new_word_restarts_the_silence():
    flush = SilenceFlush(CHUNK_S)
    assert not _feed(flush, QUIET, VOICE, *[QUIET] * 6, VOICE, *[QUIET] * 6)


@pytest.mark.parametrize("floor,voice", [(40, 250), (600, 2000)])
def test_a_level_close_to_the_room_noise_is_not_a_voice(floor, voice):
    flush = SilenceFlush(CHUNK_S)
    assert not _feed(
        flush, _block(floor), _block(voice), *[_block(floor)] * QUIET_BLOCKS
    )


class HiddenWord:
    """Décodeur qui entend un mot sans le montrer : aperçu vide, aucune fin."""

    def __init__(self, partial=""):
        self.partial, self.results = partial, 0

    def AcceptWaveform(self, data):
        return False

    def PartialResult(self):
        return json.dumps({"partial": self.partial})

    def Result(self):
        self.results += 1
        return json.dumps({"text": "point" if self.results == 1 else "", "result": []})

    def Reset(self):
        pass


def _recognize(fake, monkeypatch, blocks):
    config.set_language("fr")
    monkeypatch.setattr(rec, "build_recognizer", lambda model, mode: fake)
    audio_q, text_q, ctrl_q = queue.Queue(), queue.Queue(), queue.Queue()
    stop, display, wake = threading.Event(), threading.Event(), threading.Event()
    wake.set()
    runtime_state.set_state(STATE_DICTATING)
    runtime_state._last_transition = 0.0
    for block in blocks:
        audio_q.put_nowait(block)
    thread = threading.Thread(
        target=rec.recognition_thread,
        args=(object(), fake, audio_q, text_q, ctrl_q, stop, display, wake),
        daemon=True,
    )
    thread.start()
    time.sleep(0.4)
    stop.set()
    thread.join(timeout=2.0)
    return [text_q.get_nowait()[0] for _ in range(text_q.qsize())]


def test_hidden_word_is_taken_once_after_the_silence(monkeypatch):
    fake = HiddenWord()
    blocks = [QUIET, VOICE] + [QUIET] * (QUIET_BLOCKS + 20)
    assert _recognize(fake, monkeypatch, blocks) == ["point"]
    assert fake.results == 1


def test_a_visible_word_is_left_to_the_decoder(monkeypatch):
    fake = HiddenWord(partial="point")
    blocks = [QUIET, VOICE] + [QUIET] * (QUIET_BLOCKS + 20)
    assert _recognize(fake, monkeypatch, blocks) == []
    assert fake.results == 0
