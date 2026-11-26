# src/runtime_state.py
#
# État partagé de session, protégé par un verrou. Écrit par les threads audio et
# reconnaissance (compteurs, facteur temps réel), lu par l'UI et par le thread
# de contrôle pour répondre à `--status` / `--diagnose`.
#
# Un seul objet pour tout le processus : `runtime_state`, sur le modèle de
# `config`.

import threading
import time

# États exposés côté CLI. Les identifiants d'action de
# configuration (`toggle_recording`, `sleep_toggle`, …) restent inchangés.
STATE_DICTATING = "DICTÉE"
STATE_LISTENING = "ÉCOUTE"
STATE_SLEEPING = "VEILLE"

REFINE_OUTCOMES = ("done", "timeout", "error", "rejected", "skipped")

_RTF_WINDOW = 30  # taille de fenêtre de la moyenne glissante du RTF
_HOTKEY_ECHO_S = 1.0  # fenêtre où une commande de socket identique à un raccourci pynput est le même geste
_DEBOUNCE_S = 0.5  # anti-rebond après une transition d'état (un déclenchement vocal immédiat serait un faux positif)


class UtteranceFlush:
    """Demande de clôture de l'énoncé en cours : l'interface la pose avant un
    arrêt, le fil de reconnaissance rend le texte déjà dit puis la lève."""

    def __init__(self):
        self._requested = threading.Event()

    def request(self):
        self._requested.set()

    def pending(self) -> bool:
        return self._requested.is_set()

    def complete(self):
        self._requested.clear()


class RuntimeState:
    def __init__(self):
        self._lock = threading.Lock()
        self.state = STATE_LISTENING
        # Blocs audio jetés parce que la file de reconnaissance était pleine.
        self.audio_overflow_count = 0
        # Retards de lecture PortAudio détectés (tampon interne qui se remplit).
        self.input_overflow_count = 0
        # Facteur temps réel du décodage : temps mur d'AcceptWaveform / durée
        # audio du bloc. > 1 = le décodage est plus lent que le temps réel.
        self.rtf_mean = 0.0
        self._rtf_samples = 0
        # Horodatage de la dernière transition d'état, pour l'anti-rebond des
        # déclenchements vocaux.
        self._last_transition = 0.0
        # Nombre de transitions d'état : une transition que le thread de
        # reconnaissance n'a pas observée (aller-retour plus court que son tour
        # de boucle) change ce compteur.
        self._transitions = 0
        # Instant où chaque commande est venue d'un raccourci pynput.
        self._last_hotkey = {}
        # Finition des énoncés (src/refine) : énoncés affinés, repli sur le
        # texte de Vosk (délai dépassé, erreur du moteur, texte rejeté) et
        # énoncés-commandes laissés tels quels ; latence moyenne de la finition.
        self.refine_counts = dict.fromkeys(REFINE_OUTCOMES, 0)
        self.refine_mean_ms = 0.0

    def set_state(self, state):
        with self._lock:
            changed = state != self.state
            self.state = state
            if changed:
                self._last_transition = time.monotonic()
                self._transitions += 1

    def transitions(self) -> int:
        with self._lock:
            return self._transitions

    def last_transition(self) -> float:
        """Instant `time.monotonic()` de la dernière transition d'état."""
        with self._lock:
            return self._last_transition

    def note_hotkey(self, command: str):
        """Note l'instant où un raccourci pynput a posé `command` dans la file."""
        with self._lock:
            self._last_hotkey[command] = time.monotonic()

    def is_hotkey_echo(self, command: str, window_s: float = _HOTKEY_ECHO_S) -> bool:
        """True si le même geste vient d'arriver par pynput : la commande de la
        socket qui le suit est celle d'un raccourci de bureau lié à la même touche."""
        with self._lock:
            return (
                time.monotonic() - self._last_hotkey.get(command, float("-inf"))
            ) < window_s

    def in_debounce(self, window_s: float = _DEBOUNCE_S) -> bool:
        """True si une transition d'état a eu lieu il y a moins de `window_s`."""
        with self._lock:
            return (time.monotonic() - self._last_transition) < window_s

    def bump_audio_overflow(self):
        with self._lock:
            self.audio_overflow_count += 1

    def bump_input_overflow(self):
        with self._lock:
            self.input_overflow_count += 1

    def update_rtf(self, sample):
        """Moyenne glissante exponentielle sur ~`_RTF_WINDOW` blocs."""
        alpha = 2.0 / (_RTF_WINDOW + 1)
        with self._lock:
            if self._rtf_samples == 0:
                self.rtf_mean = sample
            else:
                self.rtf_mean = alpha * sample + (1.0 - alpha) * self.rtf_mean
            self._rtf_samples += 1

    def rtf_over(self, threshold):
        with self._lock:
            return self._rtf_samples > 0 and self.rtf_mean > threshold

    def note_refine(self, outcome, ms=None):
        """Compte l'issue de la finition d'un énoncé (REFINE_OUTCOMES) ; `ms` est
        la latence d'une finition réussie."""
        with self._lock:
            self.refine_counts[outcome] += 1
            if outcome == "done" and ms is not None:
                n = self.refine_counts["done"]
                self.refine_mean_ms += (ms - self.refine_mean_ms) / n

    def snapshot(self):
        with self._lock:
            return {
                "state": self.state,
                "audio_overflow_count": self.audio_overflow_count,
                "input_overflow_count": self.input_overflow_count,
                "rtf_mean": round(self.rtf_mean, 3),
                "refine": {**self.refine_counts, "mean_ms": round(self.refine_mean_ms)},
            }


runtime_state = RuntimeState()
