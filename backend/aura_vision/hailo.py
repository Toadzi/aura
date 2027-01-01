"""YOLOv8s auf dem Hailo-8. Der Chip ist nur innerhalb des with-Blocks belegt."""
from __future__ import annotations

import os
import time
from pathlib import Path

import numpy as np

GERAET = Path("/dev/hailo0")
MODELL = Path(os.environ.get("AURA_MODELL", "~/.local/share/aura/models/yolov8s_h8.hef")).expanduser()
PAUSE_S = 0.3


class HailoFehler(RuntimeError):
    pass


class Hailo:
    def __init__(self, modell=MODELL):
        self.modell = Path(modell)
        self._chip = self._plan = self._netz = self._puffer = None

    def __enter__(self):
        if not GERAET.exists():
            raise HailoFehler(f"{GERAET} fehlt, der Treiber ist für diesen Kernel nicht geladen")
        if not self.modell.exists():
            raise HailoFehler(f"Modell fehlt: {self.modell}")
        from hailo_platform import FormatType, HailoSchedulingAlgorithm, VDevice
        try:
            einstellung = VDevice.create_params()
            einstellung.scheduling_algorithm = HailoSchedulingAlgorithm.ROUND_ROBIN
            self._chip = VDevice(einstellung)
            # Den Plan festhalten: Ohne ihn stürzt HailoRT 4.23 beim Freigeben ab.
            m = self._plan = self._chip.create_infer_model(str(self.modell))
            m.set_batch_size(1)
            m.input().set_format_type(FormatType.UINT8)
            for ausgang in m.outputs:
                ausgang.set_format_type(FormatType.FLOAT32)
            self._netz = m.configure()
            self._eingang = np.empty(m.input().shape, np.uint8)
            # Alle Felder festhalten, der Chip schreibt direkt in ihren Speicher.
            self._puffer = self._netz.create_bindings()
            self._puffer.input().set_buffer(self._eingang)
            self._binde_ausgaenge(m, self._puffer)
            self._lade_weitere()
        except Exception as e:
            self.__exit__()
            raise HailoFehler(f"Chip nicht nutzbar, eventuell durch ein anderes Programm belegt: {e}") from e
        return self

    def _lade_weitere(self):
        """Für ein zweites Modell auf demselben Chip."""

    def _loese_weitere(self):
        """Zweites Modell loslassen, bevor der Chip frei wird."""

    def _binde_ausgaenge(self, plan, puffer):
        self._ausgang = np.empty(plan.output().shape, np.float32)
        puffer.output().set_buffer(self._ausgang)

    def _ergebnis(self):
        return self._puffer.output().get_buffer()

    def __exit__(self, *_):
        # Reihenfolge wichtig: Puffer, Netz, Plan, zuletzt der Chip. Wie HailoRT im eigenen
        # Kontextmanager nur loslassen, shutdown() hing in Version 4.23 zeitweise.
        # Die Pause lässt die HailoRT-Fäden auslaufen, ohne sie stürzte das Freigeben zeitweise ab.
        if self._netz is not None:
            time.sleep(PAUSE_S)
        self._loese_weitere()
        self._puffer = None
        self._netz = None
        self._plan = None
        if self._chip is not None:
            self._chip.release()
        self._chip = None

    def __call__(self, bild):
        np.copyto(self._eingang, bild)
        try:
            self._netz.run([self._puffer], 2000)
            return self._ergebnis()
        except Exception as e:
            raise HailoFehler(f"Auswertung fehlgeschlagen: {e}") from e
