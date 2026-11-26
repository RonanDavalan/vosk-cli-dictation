# src/silence_flush.py
#
# Dit quand une voix entendue est suivie d'un silence assez long pour demander le
# texte au décodeur. Pourquoi : un mot dit seul peut rester absent de l'aperçu de
# Vosk, qui prend alors l'énoncé pour du silence et ne rend le mot que plusieurs
# secondes plus tard.

import array
import collections

SILENCE_S = 1.4
# Le plancher de bruit est le bloc le plus faible de cette durée ; la voix le
# dépasse de VOICE_OVER_FLOOR fois, et jamais sous VOICE_MIN_LEVEL (sur 32767).
FLOOR_WINDOW_S = 5.0
VOICE_OVER_FLOOR = 4
VOICE_MIN_LEVEL = 300


class SilenceFlush:
    def __init__(self, chunk_s: float):
        self.chunk_s = chunk_s
        size = max(1, int(FLOOR_WINDOW_S / chunk_s)) if chunk_s > 0 else 1
        self.levels = collections.deque(maxlen=size)
        self.forget()

    def forget(self):
        """Oublie la voix entendue ; le plancher de bruit est gardé."""
        self.pending = False
        self.quiet_s = 0.0

    def hear(self, data: bytes):
        """Prend un bloc PCM 16 bits."""
        samples = array.array("h", data[: len(data) // 2 * 2])
        if not samples:
            return
        level = (sum(s * s for s in samples) / len(samples)) ** 0.5
        self.levels.append(level)
        if level > max(VOICE_OVER_FLOOR * min(self.levels), VOICE_MIN_LEVEL):
            self.pending = True
            self.quiet_s = 0.0
        else:
            self.quiet_s += self.chunk_s

    def due(self) -> bool:
        return self.pending and self.quiet_s >= SILENCE_S
