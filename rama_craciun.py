"""Rama de Craciun (glob cu Mosul) din imaginea utilizatorului: surse\\craciun.webp, 720x1080, transparenta.

Poza: 1200x1800, pe verticala, fotografia intra in glob, textul pe cer.
Colaj: 1800x1200, Mosul in caseta a patra, textul in glob. Folosita de eveniment.py.
"""

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from rama import CASETA_TEXT, FERESTRE_COLAJ, H, L

SURSA = Path(__file__).resolve().parent / "surse" / "craciun.webp"
FONTURI = Path(r"C:\Windows\Fonts")
ROSU, ALBASTRU = (168, 28, 36, 255), (38, 66, 98, 255)


def cer(w, h):
    """Cer de iarna: albastru deschis sus, alb spre zapada."""
    sus, jos = (150, 190, 224), (240, 247, 252)
    g = Image.new("RGB", (1, h))
    for y in range(h):
        k = min(1, y / (h * 0.65))
        g.putpixel((0, y), tuple(round(a + (b - a) * k) for a, b in zip(sus, jos)))
    return g.resize((w, h)).convert("RGBA")


@lru_cache(1)
def baza_poza():
    sursa = Image.open(SURSA).convert("RGBA")
    # interiorul globului = zona transparenta legata de centrul lui, cu fulgii din ea acoperiti
    gol = sursa.getchannel("A").point(lambda v: 255 if v < 60 else 0)
    # umbra renului din glob e semitransparenta si tine tot de interior
    umbra = (190, 520, 420, 692)
    gol.paste(sursa.getchannel("A").crop(umbra).point(lambda v: 255 if v < 235 else 0), umbra[:2])
    ImageDraw.floodfill(gol, (450, 480), 128)
    glob = gol.point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.MinFilter(9))
    mare = (H, L)
    plin = Image.alpha_composite(cer(*sursa.size), sursa).resize(mare, Image.Resampling.LANCZOS)
    sursa = sursa.resize(mare, Image.Resampling.LANCZOS)
    masca = glob.resize(mare, Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(2)).point(lambda v: 0 if v < 8 else v)
    # in glob ramane doar desenul original (sticla, fulgi); in afara lui totul e opac
    poza = plin.copy()
    poza.paste(sursa.convert("RGB"), mask=masca.point(lambda v: 255 if v > 127 else 0))
    poza.putalpha(ImageChops.lighter(ImageChops.invert(masca), sursa.getchannel("A")))
    return poza


@lru_cache(1)
def baza_colaj():
    sursa = Image.open(SURSA).convert("RGBA")
    plin = Image.alpha_composite(cer(*sursa.size), sursa)
    colaj = cer(L, H)
    d = ImageDraw.Draw(colaj)
    x, y, w, h = CASETA_TEXT
    colaj.paste(plin.crop((0, 583, 720, 1063)).resize((w, h), Image.Resampling.LANCZOS), (x, y))
    for fx, fy, fw, fh in [*FERESTRE_COLAJ, CASETA_TEXT]:
        d.rectangle((fx - 9, fy - 9, fx + fw + 8, fy + fh + 8), outline=(255, 255, 255, 255), width=9)
        d.rectangle((fx - 11, fy - 11, fx + fw + 10, fy + fh + 10), outline=(178, 34, 40, 255), width=2)
    for fx, fy, fw, fh in FERESTRE_COLAJ:
        d.rectangle((fx, fy, fx + fw - 1, fy + fh - 1), fill=(255, 255, 255, 0))
    return colaj


def scrie(img, centru, text, font, marime, latime, culoare, contur):
    d = ImageDraw.Draw(img)
    while marime > 16 and d.textlength(text, font=ImageFont.truetype(str(FONTURI / font), marime)) > latime:
        marime -= 2
    f = ImageFont.truetype(str(FONTURI / font), marime)
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f)
    d.text((centru[0] - (x0 + x1) / 2, centru[1] - (y0 + y1) / 2), text, font=f, fill=culoare, stroke_width=contur, stroke_fill="white")


def deseneaza(text1, text2, colaj):
    img = (baza_colaj() if colaj else baza_poza()).copy()
    if colaj:
        scrie(img, (1445, 672 if text2 else 695), text1, "Gabriola.ttf", 92, 370, ROSU, 3)
        scrie(img, (1445, 736), text2, "pala.ttf", 30, 330, ALBASTRU, 2)
    else:
        scrie(img, (655, 185 if text2 else 215), text1, "Gabriola.ttf", 170, 780, ROSU, 6)
        scrie(img, (655, 312), text2, "pala.ttf", 50, 620, ALBASTRU, 4)
    return img
