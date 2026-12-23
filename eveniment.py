"""Textele si modelele unui eveniment: deseneaza ramele, scrie lista de modele si setarile cabinei.

Folosit de pagina /cabina/pregatire (pregatire.html) si de alegere.py. Se ruleaza din foto\\cabina\\date.
Ce s-a ales ultima data sta in userdata/rame/eveniment.json.
"""

import io
import json
import logging
import re
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from html import escape
from pathlib import Path

from PIL import Image

import rama
import rama_craciun
import sabloane

logger = logging.getLogger(__name__)
RAME = Path("userdata/rame")
FISIERE = {False: "rama_poza.png", True: "rama_colaj.png"}
ETICHETE = {
    "nunta_eucalipt": "Eucalipt",
    "nunta_trandafiri": "Trandafiri",
    "nunta_deco": "Deco",
    "nunta_monogram": "Monogram",
    "botez_bleu": "Bleu",
    "botez_roz": "Roz",
    "botez_ursulet": "Ursuleț",
    "botez_porumbel": "Porumbel",
    "auriu": "Auriu",
    "album": "Simplu",
    "rama_craciun": "Crăciun",
}
if not rama_craciun.SURSA.is_file():
    del ETICHETE["rama_craciun"]  # desenul nu e inclus in depozit
INDEMN = "Haideți la poză! 📷"
lacat_rama = threading.Lock()  # rama.py isi tine stilul in variabile globale
lacat_salvare = threading.Lock()


def lista_modele():
    """Lista poate fi scrisa de mana: iarta virgula de la final si sare peste ramele fara fisiere."""
    try:
        text = (RAME / "modele.json").read_text(encoding="utf-8-sig")
        lista = json.loads(re.sub(r",(\s*[\]}])", r"\1", text))
    except (FileNotFoundError, ValueError) as exc:
        logger.error(f"modele.json nu poate fi citit: {exc}")
        return []
    bune = [m for m in lista if are_fisiere(m["stil"])]
    if len(bune) < len(lista):
        logger.warning(f"rame fara fisiere, sarite: {[m['stil'] for m in lista if m not in bune]}")
    return bune


def are_fisiere(stil):
    return all((RAME / stil / f).is_file() for f in FISIERE.values())


def cu_text(stil):
    """Ramele facute de utilizator au textul in imagine; pe ele nu scriem."""
    return stil in ETICHETE


def toate():
    """Stilurile cunoscute, apoi folderele adaugate de utilizator."""
    RAME.mkdir(parents=True, exist_ok=True)
    proprii = sorted(d.name for d in RAME.iterdir() if d.is_dir() and d.name not in ETICHETE and are_fisiere(d.name))
    return [*ETICHETE, *proprii]


@lru_cache(96)
def rama_png(stil, text1, text2, colaj):
    """Rama gata scrisa, ca PNG. Tinuta minte, ca salvarea sa refoloseasca previzualizarea."""
    if not cu_text(stil):
        return (RAME / stil / FISIERE[colaj]).read_bytes()
    b = io.BytesIO()
    if stil == "rama_craciun":
        rama_craciun.deseneaza(text1, text2, colaj).save(b, "PNG", dpi=(300, 300))
        return b.getvalue()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        iesire = Path(t, FISIERE[colaj])
        if stil in rama.STILURI:
            with lacat_rama:
                rama.alege_stil(stil)
                rama.deseneaza(text1, text2, Path(t))
        else:
            sabloane.randeaza(sabloane.pagina_html(stil, text1, text2, colaj, eticheta=""), iesire)
        return iesire.read_bytes()


def previzualizare(stil, text1, text2, colaj):
    if not cu_text(stil):
        rama_png.cache_clear()  # utilizatorul isi poate schimba fisierele
    r = Image.open(io.BytesIO(rama_png(stil, text1, text2, colaj))).convert("RGBA")
    r.thumbnail((720, 720))
    fond = Image.new("RGBA", r.size, "#b9b2a7")  # locul pozelor
    fond.alpha_composite(r)
    b = io.BytesIO()
    fond.convert("RGB").save(b, "JPEG", quality=88)
    return b.getvalue()


def stare():
    try:
        ev = json.loads((RAME / "eveniment.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        ev = {"tip": "nunta", "text1": "", "text2": "", "indemn": INDEMN, "altfel": {}}
    ales = {m["stil"]: m["eticheta"] for m in lista_modele()}
    ev["modele"] = [
        {"stil": s, "eticheta": ales.get(s) or ETICHETE.get(s, s), "cu_text": cu_text(s), "ales": s in ales}
        for s in [*ales, *(x for x in toate() if x not in ales)]
    ]
    return ev


def salveaza(tip, text1, text2, indemn, modele):
    """modele: [{stil, eticheta, altfel: None sau [text1, text2]}], in ordinea aratata invitatilor."""
    from photobooth.appconfig import appconfig

    with lacat_salvare:
        texte = {m["stil"]: tuple(m.get("altfel") or (text1, text2)) for m in modele}
        lucrari = [(s, *t, colaj) for s, t in texte.items() if cu_text(s) for colaj in (False, True)]
        with ThreadPoolExecutor(4) as ex:  # intai toate desenele; abia apoi se schimba fisierele
            imagini = list(ex.map(lambda x: rama_png(*x), lucrari))
        for (stil, _, _, colaj), png in zip(lucrari, imagini):
            tinta = RAME / stil / FISIERE[colaj]
            tinta.parent.mkdir(parents=True, exist_ok=True)
            nou = tinta.with_suffix(".nou")
            nou.write_bytes(png)
            nou.replace(tinta)
        lista = [{"stil": m["stil"], "eticheta": m["eticheta"]} for m in modele]
        ev = {"tip": tip, "text1": text1, "text2": text2, "indemn": indemn, "altfel": {m["stil"]: m["altfel"] for m in modele if m.get("altfel")}}
        (RAME / "modele.json").write_text(json.dumps(lista, ensure_ascii=False, indent=2), encoding="utf-8")
        (RAME / "eveniment.json").write_text(json.dumps(ev, ensure_ascii=False, indent=2), encoding="utf-8")

        appconfig.actions.image = appconfig.actions.image[:1]
        appconfig.actions.collage = appconfig.actions.collage[:1]
        appconfig.uisettings.AUTOCLOSE_NEW_ITEM_ARRIVED = 60  # timp de ales si de tiparit
        rama.configureaza(RAME / modele[0]["stil"], text1)  # prima rama e cea implicita
        appconfig.uisettings.FRONTPAGE_TEXT = (
            '<div class="fixed-center text-center text-white" style="text-shadow: 3px 3px 6px #333;">'
            f'<div class="text-h2 text-weight-bold">{escape(text1)}</div><div class="text-h4">{escape(indemn)}</div></div>'
        )
        appconfig.persist()
