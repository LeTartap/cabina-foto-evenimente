"""Alegerea sablonului dupa poza: rute adaugate peste photobooth-app, fara sa-i modific fisierele.

Lista de sabloane oferite e in date/userdata/rame/modele.json (scrisa de eveniment.py, din pagina /cabina/pregatire).
Originalele raman neatinse; se rescrie doar poza prelucrata.
"""

import io
import logging
import threading
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

import eveniment
import photobooth
from eveniment import RAME, lista_modele
from photobooth.application import app
from photobooth.container import container
from photobooth.services.mediaprocessing.processes import process_and_generate_collage, process_phase1images

logger = logging.getLogger(__name__)
AICI = Path(__file__).resolve().parent
INDEX = Path(photobooth.__file__).resolve().parent.parent / "web" / "frontend" / "index.html"
FARA_CACHE = {"Cache-Control": "no-store"}
lacat = threading.Lock()
ruta = APIRouter()


class Proba(BaseModel):
    stil: str
    text1: str = Field(max_length=60)
    text2: str = Field(max_length=60)
    colaj: bool


class Model(BaseModel):
    stil: str
    eticheta: str = Field(max_length=40)
    altfel: tuple[str, str] | None = None


class Eveniment(BaseModel):
    tip: Literal["nunta", "botez", "alt"]
    text1: str = Field(max_length=60)
    text2: str = Field(max_length=60)
    indemn: str = Field(max_length=60)
    modele: list[Model] = Field(min_length=1, max_length=20)


def verifica(request: Request, stiluri):
    """Doar pagina cabinei poate schimba setarile, nu alt site deschis in browser."""
    if request.headers.get("origin") != f"http://{request.headers.get('host')}":
        raise HTTPException(403, "cerere din alta pagina")
    if not set(stiluri) <= set(eveniment.toate()):
        raise HTTPException(404, "sablon necunoscut")


@ruta.get("/cabina/pregatire")
def pregatire():
    return FileResponse(AICI / "pregatire.html", media_type="text/html", headers=FARA_CACHE)


@ruta.get("/cabina/pregatire/date")
def pregatire_date():
    return eveniment.stare()


@ruta.post("/cabina/pregatire/proba")
def pregatire_proba(p: Proba, request: Request):
    verifica(request, [p.stil])
    return Response(eveniment.previzualizare(p.stil, p.text1, p.text2, p.colaj), media_type="image/jpeg", headers=FARA_CACHE)


@ruta.post("/cabina/pregatire/salveaza")
def pregatire_salveaza(e: Eveniment, request: Request):
    verifica(request, [m.stil for m in e.modele])
    eveniment.salveaza(e.tip, e.text1, e.text2, e.indemn, [m.model_dump() for m in e.modele])
    logger.info(f"eveniment salvat: {len(e.modele)} modele")
    return {"ok": True}


@ruta.get("/userdata/rame/{cale:path}")
def fisier_rama(cale: str):
    """Rama aratata la numaratoare. Aplicatia o trimite fara regula de cache, iar browserul ar arata un timp textul vechi."""
    f = (RAME / cale).resolve()
    if not f.is_relative_to(RAME.resolve()) or not f.is_file():
        raise HTTPException(404, "rama nu exista")
    return FileResponse(f, headers=FARA_CACHE)


@ruta.get("/cabina/versiune")
def versiune():
    """Ecranul de start se reincarca singur cand se schimba evenimentul."""
    f = RAME / "eveniment.json"
    return f.stat().st_mtime_ns // 1_000_000 if f.exists() else 0


def cauta(item_id, stil):
    """Doar sabloanele din lista, doar poze si colaje."""
    if stil not in [m["stil"] for m in lista_modele()]:
        raise HTTPException(404, "sablon necunoscut")
    try:
        item = container.mediacollection_service.get_item(item_id)
    except FileNotFoundError as exc:
        raise HTTPException(404, "poza nu exista") from exc
    if item.media_type not in ("image", "collage"):
        raise HTTPException(406, "doar poze si colaje")
    return item, RAME / stil / ("rama_poza.png" if item.media_type == "image" else "rama_colaj.png")


def poze_colaj(item):
    rude = container.mediacollection_service.get_items_relto_job(item.job_identifier)
    poze = [x.processed for x in reversed(rude) if x.media_type == "image"]
    if len(poze) != len(item.pipeline_config["merge_definition"]):
        raise HTTPException(409, "lipsesc pozele colajului")
    return poze


@ruta.get("/")
def pagina():
    html = INDEX.read_text(encoding="utf-8").replace("</body>", '<script src="/cabina/modele.js"></script></body>')
    return HTMLResponse(html, headers=FARA_CACHE)


@ruta.get("/cabina/modele.js")
def script():
    return FileResponse(AICI / "modele.js", media_type="text/javascript", headers=FARA_CACHE)


@ruta.get("/cabina/modele")
def modele():
    return lista_modele()


@ruta.get("/cabina/proba/{item_id}/{stil}")
def proba(item_id: UUID, stil: str):
    """Previzualizare mica, cu poza invitatului in sablon."""
    item, fisier_rama = cauta(item_id, stil)
    with Image.open(fisier_rama) as r:
        r = r.convert("RGBA")
        lat = 780
        k = lat / r.width
        if item.media_type == "image":
            x0, y0, x1, y1 = r.getchannel("A").point(lambda v: 255 if v < 255 else 0).getbbox()
            surse = [(item.captured_original, (x0, y0, x1 - x0, y1 - y0))]
        else:
            locuri = [(m["pos_x"], m["pos_y"], m["width"], m["height"]) for m in item.pipeline_config["merge_definition"]]
            surse = list(zip(poze_colaj(item), locuri, strict=True))
        rama = r.resize((lat, round(r.height * k)), Image.Resampling.LANCZOS)
    foaie = Image.new("RGBA", rama.size, "white")
    for sursa, (x, y, w, h) in surse:
        cutie = (max(1, round(w * k) + 2), max(1, round(h * k) + 2))
        with Image.open(sursa) as p:
            p.draft("RGB", cutie)  # decodare rapida, la rezolutie mica
            foaie.paste(ImageOps.fit(ImageOps.exif_transpose(p).convert("RGB"), cutie), (round(x * k) - 1, round(y * k) - 1))
    foaie.alpha_composite(rama)
    b = io.BytesIO()
    foaie.convert("RGB").save(b, "JPEG", quality=85)
    return Response(b.getvalue(), media_type="image/jpeg", headers=FARA_CACHE)


@ruta.post("/cabina/alege/{item_id}/{stil}")
def alege(item_id: UUID, stil: str):
    with lacat:
        item, fisier_rama = cauta(item_id, stil)
        serviciu = container.mediacollection_service
        if item.media_type == "image":
            cadru = {**item.pipeline_config["img_frame"], "enable": True, "image": str(fisier_rama)}
            item.pipeline_config = item.pipeline_config | {"img_frame": cadru}
            process_phase1images(serviciu.cache.get_cached_repr(item=item, dimension="full", processed=False).filepath, item)
        else:
            poze = poze_colaj(item)
            item.pipeline_config = item.pipeline_config | {"canvas_img_front_enable": True, "canvas_img_front_file": str(fisier_rama)}
            process_and_generate_collage(poze, item)
        serviciu.update_item(item)  # anunta pagina sa reincarce poza
    logger.info(f"sablon ales: {stil} pentru {item}")
    return {"ok": True}


def instaleaza():
    # inaintea paginii statice a aplicatiei, care altfel prinde orice adresa
    app.router.routes[0:0] = ruta.routes
