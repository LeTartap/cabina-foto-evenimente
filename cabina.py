"""Porneste photobooth-app cu o corectie pentru digiCamControl.

digiCamControl trimite uneori un cadru live gol (mai ales primul). photobooth-app 9.2.2
considera asta defect permanent si opreste camera. Aici cadrul gol devine o eroare
trecatoare, pe care aplicatia stie deja sa o reincerce.
"""

import ctypes
import shutil
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

import requests

from photobooth.services.backends import digicamcontrol


def copie_proprie(cale, limita=8.0):
    """Asteapta poza completa si intoarce o copie a ei.

    digiCamControl mai tine fisierul deschis dupa transfer (miniaturi), iar aplicatia
    scrie orientarea in el; pe original asta da PermissionError sau "Invalid argument".
    """
    sfarsit = time.monotonic() + limita
    anterior = None
    while time.monotonic() < sfarsit:
        try:
            date = cale.read_bytes()
            jpg = cale.suffix.lower() in (".jpg", ".jpeg")
            if date and len(date) == anterior and (not jpg or b"\xff\xd9" in date[-4096:]):
                copie = Path("tmp", f"aparat_{uuid.uuid4().hex}{cale.suffix}").resolve()
                copie.write_bytes(date)
                return copie
            anterior = len(date)
        except OSError:
            pass  # inca se scrie sau nu exista inca
        time.sleep(0.08)
    raise RuntimeError(f"{cale.name} nu e gata dupa {limita} s")


def fara_selectie():
    """Un clic in fereastra neagra ar selecta text si ar pune toata cabina pe pauza (QuickEdit)."""
    k = ctypes.windll.kernel32
    k.GetStdHandle.restype = ctypes.c_void_p
    intrare, mod = ctypes.c_void_p(k.GetStdHandle(-10)), ctypes.c_ulong()
    if k.GetConsoleMode(intrare, ctypes.byref(mod)):
        k.SetConsoleMode(intrare, (mod.value | 0x80) & ~0x40)


class Curatenie(threading.Thread):
    """digiCamControl lasa in TEMP cate o copie a fiecarei poze. Atinge doar fisierele anuntate de el acum.

    JPG-ul are deja copie in cabina, deci se sterge. RAW-ul poate fi singura copie, deci se muta in date\\raw.
    """

    def __init__(self):
        super().__init__(daemon=True)
        self.lista, self.lacat = [], threading.Lock()

    def adauga(self, cale):
        with self.lacat:
            self.lista.append((time.monotonic() + 20, cale))

    def run(self):
        while True:
            time.sleep(5)
            with self.lacat:
                gata = [x for x in self.lista if x[0] <= time.monotonic()]
                self.lista = [x for x in self.lista if x not in gata]
            for _, cale in gata:
                try:
                    nef = cale.with_suffix(".nef")
                    if nef.exists():
                        Path("raw").mkdir(exist_ok=True)
                        shutil.move(nef, Path("raw", f"{time.strftime('%Y%m%d-%H%M%S')}_{nef.name}"))
                    cale.with_suffix(".jpg").unlink(missing_ok=True)
                except OSError:
                    self.adauga(cale)  # inca e folosit; mai incearca


curatenie = Curatenie()
curatenie.start()


class SesiuneSigura(requests.Session):
    def _live_activ(self, baza):
        """True daca vin cadre live diferite (nu doar ultimul cadru ramas in memorie)."""
        cadre = set()
        for _ in range(8):
            cadru = super().get(f"{baza}/liveview.jpg", timeout=3).content
            if cadru:
                cadre.add(cadru)
            if len(cadre) > 1:
                return True
            time.sleep(0.15)
        return False

    def get(self, url, **kwargs):
        kwargs.setdefault("timeout", 20)  # aplicatia nu pune limita si poate astepta la nesfarsit
        # LiveViewWnd_Show trimis cand imaginea live merge deja blocheaza digiCamControl
        if str(url).endswith("CMD=LiveViewWnd_Show"):
            baza = str(url).split("/?")[0]
            if self._live_activ(baza):
                return super().get(f"{baza}/liveview.jpg", **kwargs)
        raspuns = super().get(url, **kwargs)
        if str(url).endswith("/liveview.jpg") and raspuns.ok and not raspuns.content:
            raise RuntimeError("cadru live gol, reincerc")
        # numele pozei vine inainte ca digiCamControl sa termine de scris fisierul
        if "param1=lastcaptured" in str(url) and raspuns.text not in ("", "-", "?"):
            sursa = Path(tempfile.gettempdir(), raspuns.text)
            if sursa.suffix.lower() == ".nef":  # aparatul e pe RAW+JPG; cabina foloseste JPG-ul
                sursa = sursa.with_suffix(".jpg")
            copie = copie_proprie(sursa)
            curatenie.adauga(sursa)
            raspuns.encoding, raspuns._content = "utf-8", str(copie).encode("utf-8")
        return raspuns


# doar modulul digicamcontrol vede sesiunea modificata
digicamcontrol.requests = SimpleNamespace(Session=SesiuneSigura)

from photobooth.__main__ import main  # noqa: E402
from photobooth.services import share  # noqa: E402  (dupa main, altfel import circular)

share.TIMEOUT_PROCESS_RUN = 40  # implicit 6 s, prea putin pentru driverul Canon

import modele  # noqa: E402

modele.instaleaza()  # alegerea sablonului dupa poza

if __name__ == "__main__":
    fara_selectie()
    # ecranul si calculatorul nu adorm cat merge cabina (ES_CONTINUOUS | SYSTEM | DISPLAY)
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)
    main(sys.argv[1:])
