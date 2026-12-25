"""Sabloane 10x15 (1800x1200 px) pentru nunti si botezuri, cu grafica vectoriala proprie.

Deseneaza SVG si il transforma in PNG transparent cu Microsoft Edge (fara fereastra).
Planse de proba:  python sabloane.py --planse DOSAR --poze poza1.jpg poza2.jpg poza3.jpg
In cabina se pun cu rama.py --stil NUME.
"""

import argparse
import math
import os
import random
import re
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

from PIL import Image, ImageOps

EDGE = next(
    (str(p) for v in ("ProgramFiles(x86)", "ProgramFiles") if (p := Path(os.environ.get(v, ""), r"Microsoft\Edge\Application\msedge.exe")).is_file()),
    "msedge.exe",
)
_EDGE_DEODATA = threading.BoundedSemaphore(3)  # pagina de pregatire cere toate modelele odata
L, H = 1800, 1200
FEREASTRA_POZA = (150, 55, 1500, 1000)
FERESTRE_COLAJ = [(70, 50, 795, 530), (935, 50, 795, 530), (70, 620, 795, 530)]
CX, CY = 1332, 885  # mijlocul casetei de text din colaj

SALVIE = ["#8fa68e", "#a9bba3", "#6f8a74", "#c0cdb9"]
MASLIN = ["#9aa37c", "#b7bd98", "#7d8763"]
AUR = "url(#aur)"


# ---------- piese de desen ----------
def frunza(x, y, unghi, lung, lat, culoare, opac=0.92):
    d = f"M0,0 C{lat},{-lung * .25} {lat},{-lung * .8} 0,{-lung} C{-lat},{-lung * .8} {-lat},{-lung * .25} 0,0Z"
    return (
        f'<g transform="translate({x:.1f},{y:.1f}) rotate({unghi:.1f})" opacity="{opac}"><path d="{d}" fill="{culoare}"/>'
        f'<path d="M0,0 L0,{-lung * .86:.1f}" stroke="#fff" stroke-opacity=".45" stroke-width="1.6" fill="none"/></g>'
    )


def ramura(x, y, unghi, lung, culori, seed, curba=0.25, lat=0.62, marime=1.0, tulpina="#8b9a83"):
    """Ramura curbata cu frunze perechi; lat mare = eucalipt, lat mic = maslin."""
    r = random.Random(seed)
    a = math.radians(unghi)
    p0 = (0, 0)
    p2 = (math.cos(a) * lung, math.sin(a) * lung)
    p1 = (p2[0] / 2 - math.sin(a) * lung * curba, p2[1] / 2 + math.cos(a) * lung * curba)
    n = max(4, int(lung / ((56 if lat > .55 else 34) * marime)))  # frunzele late se raresc
    s = f'<path d="M0,0 Q{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" stroke="{tulpina}" stroke-width="{3 * marime:.1f}" fill="none"/>'
    for i in range(1, n + 1):
        t = i / n
        px = 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        py = 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        dx = 2 * (1 - t) * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
        dy = 2 * (1 - t) * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
        tang = math.degrees(math.atan2(dy, dx)) + 90
        m = (74 - 34 * t) * marime
        for semn in (-1, 1):
            u = tang + semn * (58 - 18 * t + r.uniform(-9, 9))
            s += frunza(px, py, u, m * r.uniform(.88, 1.1), m * lat, r.choice(culori))
    s += frunza(p2[0], p2[1], tang, 42 * marime, 42 * marime * lat, r.choice(culori))
    return f'<g transform="translate({x},{y})">{s}</g>'


def rozeta(x, y, culori, seed, marime=78, lat=.5):
    """Frunze in evantai care acopera locul de unde pornesc tulpinile."""
    r = random.Random(seed)
    unghiuri = [-100, -62, -20, 20, 62, 100, 142, 180, 218]
    return "".join(frunza(x, y, u - 45, marime * r.uniform(.8, 1.1), marime * lat, r.choice(culori), 1) for u in unghiuri)


def floare(x, y, raza, culori, seed):
    """Trandafir stilizat: cercuri de petale, de la deschis (afara) la inchis (mijloc)."""
    r = random.Random(seed)
    s = ""
    for k, (f, n) in enumerate([(1, 8), (.78, 7), (.56, 6), (.36, 5), (.2, 3)]):
        rot = r.uniform(0, 360)
        for i in range(n):
            u = rot + i * 360 / n
            pr = raza * f
            s += (
                f'<g transform="rotate({u:.1f})"><path d="M0,{-pr * .15:.1f} C{pr * .75:.1f},{-pr * .2:.1f} {pr * .62:.1f},{-pr * 1.02:.1f} 0,{-pr:.1f} '
                f'C{-pr * .62:.1f},{-pr * 1.02:.1f} {-pr * .75:.1f},{-pr * .2:.1f} 0,{-pr * .15:.1f}Z" fill="{culori[k]}" stroke="#fff" stroke-opacity=".35" stroke-width="1.4"/></g>'
            )
    return f'<g transform="translate({x},{y})">{s}</g>'


def boabe(x, y, seed, culoare, n=7, raza=70):
    r = random.Random(seed)
    s = ""
    for _ in range(n):
        u, d = r.uniform(0, 2 * math.pi), r.uniform(raza * .4, raza)
        px, py = x + math.cos(u) * d, y + math.sin(u) * d
        s += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r.uniform(3.5, 7):.1f}" fill="{culoare}"/>'
    return s


def stea(x, y, raza, culoare, rot=0, opac=1):
    p = " ".join(
        f"{math.sin(math.radians(i * 36)) * (raza if i % 2 == 0 else raza * .48):.1f},{-math.cos(math.radians(i * 36)) * (raza if i % 2 == 0 else raza * .48):.1f}"
        for i in range(10)
    )
    return (
        f'<polygon transform="translate({x},{y}) rotate({rot})" points="{p}" fill="{culoare}" stroke="{culoare}" '
        f'stroke-width="{raza * .22:.1f}" stroke-linejoin="round" opacity="{opac}"/>'
    )


def stelute(zone, n, culori, seed):
    r = random.Random(seed)
    s = ""
    for _ in range(n):
        x0, y0, x1, y1 = r.choice(zone)
        s += stea(round(r.uniform(x0, x1)), round(r.uniform(y0, y1)), r.uniform(5, 12), r.choice(culori), r.uniform(0, 70))
    return s


def nor(x, y, s=1.0, culoare="#ffffff", umbra="#d5e2ee"):
    forma = '<circle cx="-58" cy="6" r="34"/><circle cx="-18" cy="-20" r="46"/><circle cx="36" cy="-10" r="38"/><circle cx="72" cy="12" r="27"/><rect x="-92" y="0" width="191" height="40" rx="20"/>'
    return (
        f'<g transform="translate({x},{y}) scale({s})"><g fill="{umbra}" transform="translate(0,7)">{forma}</g>'
        f'<g fill="{culoare}">{forma}</g></g>'
    )


def balon(x, y, s, culoare, inchis, sfoara=150, unghi=0):
    return (
        f'<g transform="translate({x},{y}) rotate({unghi}) scale({s})">'
        f'<path d="M0,66 C14,{66 + sfoara * .35} -14,{66 + sfoara * .65} 0,{66 + sfoara}" stroke="{inchis}" stroke-width="2.4" fill="none"/>'
        f'<path d="M-8,70 L0,57 L8,70Z" fill="{inchis}"/><path d="M0,-62 C36,-62 52,-34 52,-8 C52,26 22,60 0,60 C-22,60 -52,26 -52,-8 C-52,-34 -36,-62 0,-62Z" fill="{culoare}"/>'
        f'<path d="M0,60 C22,60 52,26 52,-8 C52,-24 46,-42 33,-52 C42,-10 24,34 -14,54 C-9,58 -4,60 0,60Z" fill="{inchis}" opacity=".38"/>'
        f'<ellipse cx="-22" cy="-28" rx="9" ry="17" transform="rotate(24 -22 -28)" fill="#fff" opacity=".6"/></g>'
    )


def ursulet(x, y, s, funda="#c8a878"):
    b, i, m = "#c9a582", "#e6cfb6", "#6b5140"
    return (
        f'<g transform="translate({x},{y}) scale({s})">'
        f'<circle cx="-52" cy="-52" r="27" fill="{b}"/><circle cx="52" cy="-52" r="27" fill="{b}"/><circle cx="-52" cy="-52" r="15" fill="{i}"/><circle cx="52" cy="-52" r="15" fill="{i}"/>'
        f'<ellipse cx="0" cy="0" rx="76" ry="69" fill="{b}"/><ellipse cx="0" cy="24" rx="36" ry="28" fill="{i}"/>'
        f'<circle cx="-29" cy="-10" r="7.5" fill="{m}"/><circle cx="29" cy="-10" r="7.5" fill="{m}"/><circle cx="-26.5" cy="-12.5" r="2.4" fill="#fff"/><circle cx="31.5" cy="-12.5" r="2.4" fill="#fff"/>'
        f'<ellipse cx="0" cy="13" rx="10.5" ry="7.5" fill="{m}"/><path d="M0,20 V29 M-12,31 Q-5,38 0,29 Q5,38 12,31" stroke="{m}" stroke-width="3.2" fill="none" stroke-linecap="round"/>'
        f'<ellipse cx="-46" cy="15" rx="11" ry="7" fill="#e3a797" opacity=".55"/><ellipse cx="46" cy="15" rx="11" ry="7" fill="#e3a797" opacity=".55"/>'
        f'<g transform="translate(0,76)" fill="{funda}"><path d="M0,0 C-16,-22 -46,-24 -46,-2 C-46,20 -16,18 0,0Z"/><path d="M0,0 C16,-22 46,-24 46,-2 C46,20 16,18 0,0Z"/><circle r="9.5" stroke="#fff" stroke-opacity=".5" stroke-width="2"/></g></g>'
    )


def porumbel(x, y, s, oglinda=False):
    sx = -s if oglinda else s
    c, u = "#ffffff", "#c9b184"
    st = f'fill="{c}" stroke="{u}" stroke-width="2.6" stroke-linejoin="round"'
    return (
        f'<g transform="translate({x},{y}) scale({sx},{s})">'
        f'<path d="M36,-8 C44,-44 38,-84 10,-118 C6,-98 0,-86 -6,-70 C-10,-50 0,-20 16,2Z" {st}/>'
        f'<path d="M-108,22 C-74,24 -46,20 -14,6 C14,-6 38,-20 56,-24 C64,-36 84,-36 90,-22 L104,-14 L90,-9 C84,16 56,40 18,43 C-14,46 -44,42 -70,48 C-84,52 -98,58 -112,60 C-104,50 -100,46 -92,42 C-100,42 -108,42 -118,40 C-112,34 -110,30 -108,22Z" {st}/>'
        f'<path d="M24,2 C14,-38 -16,-74 -66,-96 C-62,-80 -58,-72 -50,-62 C-62,-62 -72,-64 -82,-66 C-74,-50 -62,-40 -48,-32 C-58,-30 -66,-30 -74,-32 C-54,-4 -16,18 14,18 C22,14 25,10 24,2Z" {st}/>'
        f'<circle cx="76" cy="-21" r="3.2" fill="#6b5a3c"/></g>'
    )


def cruce(x, y, s, culoare=AUR):
    return (
        f'<g transform="translate({x},{y}) scale({s})" fill="{culoare}"><path d="M-7,-62 L7,-62 L5.5,-27 L36,-29 L36,-15 L5.5,-17 L8,62 L-8,62 L-5.5,-17 L-36,-15 L-36,-29 L-5.5,-27Z" '
        f'stroke="{culoare}" stroke-width="3" stroke-linejoin="round"/></g>'
    )


def linie_ornament(y, culoare, lat=150, x=CX):
    return (
        f'<g stroke="{culoare}" stroke-width="2.6" fill="{culoare}"><path d="M{x - lat},{y} H{x - 18} M{x + 18},{y} H{x + lat}"/>'
        f'<path d="M{x},{y - 7} L{x + 7},{y} L{x},{y + 7} L{x - 7},{y}Z"/></g>'
    )


def colturi_deco(x, y, w, h, c):
    """Chenar dublu cu colturi in trepte, stil art deco."""
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{c}" stroke-width="3"/>'
    for sx, sy, px, py in ((1, 1, x, y), (-1, 1, x + w, y), (1, -1, x, y + h), (-1, -1, x + w, y + h)):
        s += (
            f'<g transform="translate({px},{py}) scale({sx},{sy})" fill="none" stroke="{c}" stroke-width="3">'
            f'<path d="M0,74 H22 V48 H48 V22 H74 V0"/><path d="M0,54 H12 V36 H36 V12 H54 V0" stroke-width="2"/></g>'
        )
    return s


def manunchi(x, y, oglinda, desen):
    return f'<g transform="translate({x},{y}) scale({-1 if oglinda else 1},{-1 if oglinda else 1})">{desen}</g>'


# ---------- decorul fiecarui stil: (peste poza simpla, peste colaj) ----------
def d_eucalipt(info):
    colt = (
        ramura(0, 0, 8, 430, SALVIE, 1, .10) + ramura(0, 0, 82, 360, SALVIE, 2, -.12)
        + ramura(10, 10, 32, 210, MASLIN, 3, .12, .3, .8) + ramura(10, 10, 62, 190, SALVIE, 4, -.1, .5, .8)
        + rozeta(10, 10, SALVIE, 6) + boabe(60, 60, 5, "#c9b184", 8, 80)
    )
    poza = manunchi(62, 40, False, colt) + manunchi(1738, 1118, True, colt)
    c = ramura(CX, 742, 184, 270, SALVIE, 11, .14, .6, .8) + ramura(CX, 742, -4, 270, SALVIE, 12, -.14, .6, .8) + rozeta(CX, 742, SALVIE, 14, 46) + boabe(CX, 736, 13, "#c9b184", 6, 40)
    c += manunchi(30, 24, False, f'<g transform="scale(.55)">{colt}</g>')
    return poza, c


def d_trandafiri(info):
    roz = ["#f3dcd6", "#ecc9c1", "#e2b1a8", "#d3968d", "#bd7a73"]
    crem = ["#fbf1e6", "#f5e4d3", "#ecd2bb", "#dfbd9f", "#cda684"]
    colt = (
        ramura(40, 40, 6, 400, SALVIE, 21, .08, .42, .85) + ramura(40, 40, 84, 330, SALVIE, 22, -.1, .42, .85) + ramura(60, 60, 40, 170, MASLIN, 23, .1, .32, .8)
        + floare(168, 40, 58, crem, 24) + floare(44, 158, 54, crem, 25) + floare(62, 56, 88, roz, 26) + floare(246, 34, 34, roz, 27) + floare(34, 236, 32, roz, 28)
    )
    poza = manunchi(70, 44, False, colt) + manunchi(1730, 1112, True, colt)
    c = (
        ramura(CX, 738, 180, 240, SALVIE, 31, .1, .42, .75) + ramura(CX, 738, 0, 240, SALVIE, 32, -.1, .42, .75)
        + floare(CX - 74, 738, 42, crem, 33) + floare(CX + 74, 738, 42, crem, 34) + floare(CX, 732, 62, roz, 35)
    )
    return poza, c + manunchi(40, 28, False, f'<g transform="scale(.52)">{colt}</g>')


def d_deco(info):
    x, y, w, h = FEREASTRA_POZA
    poza = colturi_deco(x - 22, y - 22, w + 44, h + 44, AUR)
    c = colturi_deco(CX - 385, 632, 770, 506, AUR)
    raze = "".join(f'<path d="M0,-26 V-{70 if i % 2 == 0 else 54}" transform="rotate({-75 + i * 15})"/>' for i in range(11))
    c += f'<g transform="translate({CX},776)" stroke="{AUR}" stroke-width="3" fill="none"><path d="M-26,0 A26,26 0 0 1 26,0"/>{raze}<path d="M-92,8 H92"/></g>'
    return poza, c


def d_monogram(info):
    c = (
        f'<circle cx="{CX}" cy="748" r="72" fill="none" stroke="#1f1f1f" stroke-width="2.4"/>'
        f'<text x="{CX}" y="769" text-anchor="middle" font-family="Palatino Linotype" font-size="58" letter-spacing="3" fill="#1f1f1f" data-max="116">{escape(info["initiale"])}</text>'
    )
    return "", c


def d_baloane(culori):
    def f(info):
        (a, ai), (b, bi), (c1, ci) = culori["baloane"]
        n = culori["umbra"]
        poza = (
            balon(108, 210, 1.15, a, ai, 230, -6) + balon(196, 150, 1.0, c1, ci, 250, 7) + balon(84, 372, .85, b, bi, 190, -4)
            + nor(116, 1066, 1.05, umbra=n) + nor(1662, 1068, 1.05, umbra=n) + nor(1672, 100, .85, umbra=n)
            + stelute([(1668, 170, 1765, 560), (1668, 560, 1765, 940), (20, 520, 130, 960)], 26, culori["stele"], 41)
        )
        c = (
            balon(CX - 74, 716, .82, a, ai, 90, -8) + balon(CX + 74, 716, .82, b, bi, 90, 8) + balon(CX, 698, .95, c1, ci, 50, 0)
            + nor(CX, 806, .86, umbra=n) + nor(1000, 1104, .7, umbra=n) + nor(1668, 1104, .7, umbra=n)
            + stelute([(955, 640, 1150, 800), (1510, 640, 1715, 800)], 16, culori["stele"], 42)
            + nor(108, 60, .6, umbra=n)
        )
        return poza, c
    return f


def d_ursulet(info):
    stele = ["#d9bd8b", "#e8d5b0", "#cbb08a"]
    poza = (
        ursulet(128, 1030, 1.12) + nor(1682, 1068, 1.05, "#fffdf9", "#e6d9c8") + nor(118, 92, .85, "#fffdf9", "#e6d9c8")
        + stea(1690, 120, 44, "#e3c994", 12) + stea(1628, 66, 20, "#d9bd8b", -10) + stea(1740, 206, 17, "#d9bd8b", 20)
        + stelute([(1672, 250, 1780, 960), (20, 190, 130, 880)], 24, stele, 51)
    )
    c = (
        ursulet(CX, 738, .95) + stea(CX - 170, 730, 24, "#e3c994", -12) + stea(CX + 170, 730, 24, "#e3c994", 12)
        + stelute([(955, 640, 1120, 830), (1545, 640, 1715, 830)], 16, stele, 52) + nor(1004, 1106, .68, "#fffdf9", "#e6d9c8") + nor(1664, 1106, .68, "#fffdf9", "#e6d9c8")
    )
    return poza, c


def d_porumbel(info):
    colt = ramura(0, 0, 6, 380, MASLIN, 61, .09, .27, .85) + ramura(0, 0, 84, 310, MASLIN, 62, -.1, .27, .85) + rozeta(4, 4, MASLIN, 66, 62, .3) + boabe(50, 50, 63, "#d6c39a", 7, 70)
    poza = manunchi(66, 42, False, colt) + manunchi(1734, 1116, True, colt) + porumbel(1652, 122, .82, True)
    c = (
        ramura(CX, 790, 192, 230, MASLIN, 64, .12, .27, .75) + ramura(CX, 790, -12, 230, MASLIN, 65, -.12, .27, .75)
        + cruce(CX, 726, 1.0) + porumbel(CX - 196, 718, .62) + porumbel(CX + 196, 718, .62, True)
    )
    return poza, c


BLEU = dict(baloane=[("#a9c8e4", "#7fa6c9"), ("#d3e4f2", "#a5c0d8"), ("#7fa9cf", "#5b87b0")], stele=["#d9c08c", "#a9c8e4", "#c9dced"], umbra="#cbdcea")
ROZ = dict(baloane=[("#f2c4cb", "#d99aa5"), ("#fae2e0", "#e2b9b8"), ("#e5a3af", "#c47d8b")], stele=["#d9c08c", "#f2c4cb", "#eed3d3"], umbra="#f0d9da")

STILURI = {
    "nunta_eucalipt": dict(titlu="Eucalipt", fond="#fffefb", text="#4b584d", linie="#c9b184", font="Gabriola", ss="ss05", decor=d_eucalipt),
    "nunta_trandafiri": dict(titlu="Trandafiri", fond="#fffcfa", text="#6e4f4b", linie="#d9b3a9", font="Gabriola", ss="ss05", decor=d_trandafiri),
    "nunta_deco": dict(titlu="Auriu art deco", fond="#1f2a37", text="#ecd9ae", linie=AUR, font="Palatino Linotype", decor=d_deco),
    "nunta_monogram": dict(titlu="Monogram alb-negru", fond="#ffffff", text="#1f1f1f", linie="#1f1f1f", font="Palatino Linotype", decor=d_monogram),
    "botez_bleu": dict(titlu="Baloane bleu", fond="#eaf3fa", text="#47698a", linie="#a9c8e4", font="Gabriola", ss="ss04", decor=d_baloane(BLEU)),
    "botez_roz": dict(titlu="Baloane roz", fond="#fdf1f1", text="#9a5d68", linie="#e9b8bf", font="Gabriola", ss="ss04", decor=d_baloane(ROZ)),
    "botez_ursulet": dict(titlu="Ursuleț", fond="#faf4ea", text="#7a5f49", linie="#d9bd8b", font="Gabriola", ss="ss04", decor=d_ursulet),
    "botez_porumbel": dict(titlu="Porumbel și cruce", fond="#fffefa", text="#77683f", linie="#d6c39a", font="Gabriola", ss="ss05", decor=d_porumbel),
}


def pagina_html(stil, nume, data, colaj, eticheta=None):
    s = STILURI[stil]
    botez = stil.startswith("botez")
    parti = [p.strip() for p in re.split(r"&|\+|\s(?:și|şi|si)\s", nume) if p.strip()]
    info = {"initiale": "&".join(p[0].upper() for p in parti[:2])}
    decor = s["decor"](info)[1 if colaj else 0]
    ferestre = FERESTRE_COLAJ if colaj else [FEREASTRA_POZA]
    gauri = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#000"/>' for x, y, w, h in ferestre)
    chenare = "".join(
        f'<rect x="{x - 7}" y="{y - 7}" width="{w + 14}" height="{h + 14}" fill="none" stroke="{s["linie"]}" stroke-width="2.4"/>' for x, y, w, h in ferestre
    )
    fnt = f'font-family="{s["font"]}" fill="{s["text"]}"'
    gab = s["font"] == "Gabriola"
    ornam = f"font-feature-settings:'{s['ss']}'" if s.get("ss") else ""
    n, d = escape(nume), escape(data)
    if eticheta is None:
        eticheta = "Botezul meu" if botez else ""
    if colaj:
        t = f'<text x="{CX}" y="{960 if gab else 948}" text-anchor="middle" {fnt} font-size="{138 if gab else 88}" style="{ornam}" data-max="640">{n}</text>'
        rand = f"{eticheta} · {d}" if eticheta else d
        t += linie_ornament(1010, s["linie"]) if rand else ""
        t += f'<text x="{CX}" y="1072" text-anchor="middle" font-family="Palatino Linotype" fill="{s["text"]}" font-size="40" letter-spacing="2" data-max="470">{rand}</text>'
    else:
        rand = f"{eticheta} · {d}" if eticheta else d
        t = (
            f'<text x="900" y="{1142 if gab else 1138}" text-anchor="middle" {fnt} font-size="{88 if gab else 58}" data-max="960">{n}'
            f'<tspan font-family="Palatino Linotype" font-size="34" letter-spacing="1.5" dx="34" dy="-4">{rand}</tspan></text>'
        )
    return f"""<!doctype html><meta charset="utf-8"><style>html,body{{margin:0;background:transparent;overflow:hidden}}svg{{display:block}}</style>
<svg xmlns="http://www.w3.org/2000/svg" width="{L}" height="{H}" viewBox="0 0 {L} {H}"><defs>
<linearGradient id="aur" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{L}" y2="{H}"><stop offset="0" stop-color="#b8924f"/><stop offset=".25" stop-color="#ecd39b"/><stop offset=".5" stop-color="#bd9650"/><stop offset=".75" stop-color="#ecd39b"/><stop offset="1" stop-color="#a87f3e"/></linearGradient>
<mask id="m"><rect width="{L}" height="{H}" fill="#fff"/>{gauri}</mask></defs>
<rect width="{L}" height="{H}" fill="{s['fond']}" mask="url(#m)"/>{chenare}{decor}{t}</svg>
<script>document.querySelectorAll('[data-max]').forEach(e=>{{const m=+e.dataset.max,w=e.getBBox().width;if(w>m){{const f=m/w;
[e,...e.querySelectorAll('tspan')].forEach(q=>q.setAttribute('font-size',q.getAttribute('font-size')*f))}}}})</script>"""


def _png_gata(cale):
    """Imaginea, daca Edge a terminat de scris fisierul; altfel None."""
    try:
        with Image.open(cale) as im:
            return im.convert("RGBA")
    except (OSError, SyntaxError):  # lipseste sau e scris pe jumatate
        return None


def randeaza(html, iesire, limita=40):
    with _EDGE_DEODATA, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        f, brut = Path(t, "p.html"), Path(t, "p.png")
        f.write_text(html, encoding="utf-8")
        # Se asteapta imaginea, nu iesirea din Edge: pe unele calculatoare un proces copil ramane deschis mult dupa ce ea e gata.
        # Fereastra e mai inalta decat plansa, fiindca Edge scade din ea bara de titlu.
        edge = subprocess.Popen(
            [EDGE, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars", f"--user-data-dir={Path(t, 'profil')}",
             "--default-background-color=00000000", "--force-device-scale-factor=1", f"--window-size={L},{H + 200}", f"--screenshot={brut}", f.as_uri()],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            sfarsit = time.monotonic() + limita
            while (im := _png_gata(brut)) is None:
                if edge.poll():
                    raise RuntimeError(f"Edge s-a oprit cu codul {edge.returncode}")
                if time.monotonic() > sfarsit:
                    raise TimeoutError(f"Edge nu a desenat rama in {limita} secunde")
                time.sleep(0.1)
        finally:
            # doar Edge-ul pornit aici, cu procesele lui copil
            subprocess.run(["taskkill", "/PID", str(edge.pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            edge.wait(10)
        im.crop((0, 0, L, H)).save(iesire, dpi=(300, 300))

def genereaza(stil, nume, data, dosar):
    dosar = Path(dosar)
    dosar.mkdir(parents=True, exist_ok=True)
    for colaj, f in ((False, "rama_poza.png"), (True, "rama_colaj.png")):
        randeaza(pagina_html(stil, nume, data, colaj), dosar / f)


def cu_poze(rama, ferestre, poze):
    fond = Image.new("RGBA", (L, H), "white")
    for (x, y, w, h), p in zip(ferestre, poze):
        fond.paste(ImageOps.fit(p, (w, h)), (x, y))
    return Image.alpha_composite(fond, Image.open(rama)).convert("RGB")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--planse", required=True)
    p.add_argument("--poze", nargs=3, required=True)
    p.add_argument("--stiluri", nargs="*", default=list(STILURI))
    p.add_argument("--nunta", default="Ana și Mihai")
    p.add_argument("--botez", default="Maria")
    p.add_argument("--data", default="24.10.2026")
    a = p.parse_args()
    dosar = Path(a.planse)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda s: genereaza(s, a.botez if s.startswith("botez") else a.nunta, a.data, dosar / s), a.stiluri))
    poze = [ImageOps.exif_transpose(Image.open(f)).convert("RGB") for f in a.poze]
    for s in a.stiluri:
        cu_poze(dosar / s / "rama_poza.png", [FEREASTRA_POZA], poze).save(dosar / s / "proba_poza.jpg", quality=92)
        cu_poze(dosar / s / "rama_colaj.png", FERESTRE_COLAJ, poze).save(dosar / s / "proba_colaj.jpg", quality=92)
    for grup in ("nunta", "botez"):
        lista = [s for s in a.stiluri if s.startswith(grup)]
        if lista:
            w, h = 900, 600
            pl = Image.new("RGB", (2 * w + 60, len(lista) * (h + 20) + 20), "#8a8a8a")
            for i, s in enumerate(lista):
                for j, f in enumerate(("proba_poza.jpg", "proba_colaj.jpg")):
                    pl.paste(Image.open(dosar / s / f).resize((w, h), Image.LANCZOS), (20 + j * (w + 20), 20 + i * (h + 20)))
            pl.save(dosar / f"plansa_{grup}.jpg", quality=90)
    print("gata:", ", ".join(a.stiluri))
