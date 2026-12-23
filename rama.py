"""Deseneaza ramele 10x15 (1800x1200 px, 300 dpi) si le pune in cabina.

Se ruleaza din foto\\cabina\\date, cu cabina oprita:
    ..\\venv\\Scripts\\python.exe ..\\rama.py --nume "Ana & Mihai" --data "24.10.2026"
"""

import argparse
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import sabloane

L, H = 1800, 1200
ALB = (255, 255, 255, 255)
FONTURI = Path(r"C:\Windows\Fonts")
# "album" = acelasi aspect ca albumele simple din foto\album.ps1
STILURI = {
    "auriu": dict(text=(70, 64, 58, 255), linie=(190, 165, 120, 255), nume="Gabriola.ttf", data="georgia.ttf"),
    "album": dict(text=(60, 58, 66, 255), linie=(200, 200, 200, 255), nume="palai.ttf", data="pala.ttf"),
}
TEXT = LINIE = FONT_NUME = FONT_DATA = None  # se aleg din stil


def alege_stil(nume):
    global TEXT, LINIE, FONT_NUME, FONT_DATA
    s = STILURI[nume]
    TEXT, LINIE = s["text"], s["linie"]
    FONT_NUME, FONT_DATA = str(FONTURI / s["nume"]), str(FONTURI / s["data"])


# ferestre 3:2, ca pozele de la aparat sa nu fie taiate
FEREASTRA_POZA = (120, 45, 1560, 1040)
FERESTRE_COLAJ = [(70, 50, 795, 530), (935, 50, 795, 530), (70, 620, 795, 530)]
CASETA_TEXT = (935, 620, 795, 530)


def font_potrivit(d, text, cale, marime, latime):
    while marime > 20:
        f = ImageFont.truetype(cale, marime)
        if d.textlength(text, font=f) <= latime:
            break
        marime -= 4
    return f


def scrie(d, centru, text, font):
    """Centreaza dupa forma vizibila a literelor, nu dupa spatiul fontului."""
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=font)
    d.text((centru[0] - (x0 + x1) / 2, centru[1] - (y0 + y1) / 2), text, font=font, fill=TEXT)


def foaie(ferestre):
    img = Image.new("RGBA", (L, H), ALB)
    d = ImageDraw.Draw(img)
    for x, y, w, h in ferestre:
        d.rectangle((x - 5, y - 5, x + w + 4, y + h + 4), outline=LINIE, width=2)
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=(255, 255, 255, 0))
    return img, d


def deseneaza(nume, data, dosar):
    dosar.mkdir(parents=True, exist_ok=True)

    img, d = foaie([FEREASTRA_POZA])
    x, _, w, _ = FEREASTRA_POZA
    scrie_y = 1132
    f_data = ImageFont.truetype(FONT_DATA, 34)
    f_nume = font_potrivit(d, nume, FONT_NUME, 62, w - 420)
    scrie(d, (L / 2, scrie_y), nume, f_nume)
    lat = d.textlength(data, font=f_data)
    scrie(d, (x + w - lat / 2, scrie_y), data, f_data)
    img.save(dosar / "rama_poza.png", dpi=(300, 300))

    img, d = foaie(FERESTRE_COLAJ)
    x, y, w, h = CASETA_TEXT
    cx, cy = x + w / 2, y + h / 2
    scrie(d, (cx, cy - 45), nume, font_potrivit(d, nume, FONT_NUME, 170, w - 60))
    d.line((cx - 90, cy + 55, cx + 90, cy + 55), fill=LINIE, width=3)
    scrie(d, (cx, cy + 115), data, ImageFont.truetype(FONT_DATA, 46))
    img.save(dosar / "rama_colaj.png", dpi=(300, 300))


def configureaza(dosar, nume):
    from photobooth.appconfig import appconfig
    from photobooth.services.config.groups.actions import CollageProcessing, SingleImageProcessing
    from photobooth.services.config.models.frameoverlay import FrameOverlay
    from photobooth.services.config.models.models import CollageMergeDefinition

    poza, colaj = appconfig.actions.image[0], appconfig.actions.collage[0]
    poza.processing = SingleImageProcessing(img_frame=FrameOverlay(enable=True, image=dosar / "rama_poza.png"))
    poza.jobcontrol.countdown_capture = 3.0
    poza.trigger.ui_trigger.title = "Poză"

    colaj.processing = CollageProcessing(
        canvas_width=L,
        canvas_height=H,
        merge_definition=[
            CollageMergeDefinition(description=f"poza {i}", pos_x=x, pos_y=y, width=w, height=h)
            for i, (x, y, w, h) in enumerate(FERESTRE_COLAJ, 1)
        ],
        canvas_img_front_enable=True,
        canvas_img_front_file=dosar / "rama_colaj.png",
    )
    colaj.jobcontrol.countdown_capture = 3.0
    colaj.jobcontrol.countdown_capture_second_following = 3.0
    colaj.jobcontrol.ask_approval_each_capture = False
    colaj.jobcontrol.show_individual_captures_in_gallery = False
    colaj.trigger.ui_trigger.title = "Colaj"

    appconfig.mediaprocessing.full_still_length = L
    appconfig.uisettings.FRONTPAGE_TEXT = (
        '<div class="fixed-center text-center text-white" style="text-shadow: 3px 3px 6px #333;">'
        f'<div class="text-h2 text-weight-bold">{escape(nume)}</div><div class="text-h4">Haideți la poză! 📷</div></div>'
    )
    appconfig.persist()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--nume", default="Numele vostru")
    p.add_argument("--data", default="22.12.2026")
    p.add_argument("--stil", choices=[*STILURI, *sabloane.STILURI], default="auriu")
    a = p.parse_args()
    dosar = Path("userdata/rame")
    if a.stil in STILURI:
        alege_stil(a.stil)
        deseneaza(a.nume, a.data, dosar)
    else:
        sabloane.genereaza(a.stil, a.nume, a.data, dosar)
    configureaza(dosar, a.nume)
    print("Rame si setari salvate:", dosar.resolve())
