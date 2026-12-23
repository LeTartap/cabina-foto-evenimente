"""Pregateste cabina din linia de comanda; acelasi lucru ca pagina "Pregateste evenimentul".

Se ruleaza din foto\\cabina\\date, cu cabina oprita:
    ..\\venv\\Scripts\\python.exe ..\\alegere.py --nume "Ana & Mihai" --data "24.10.2026" --stiluri nunta_eucalipt nunta_deco
Primul stil e cel pus daca invitatul nu alege nimic. Un singur stil = fara ecranul de alegere.
"""

import argparse

import eveniment

p = argparse.ArgumentParser()
p.add_argument("--din-nou", action="store_true", help="aplica iar evenimentul salvat, de exemplu dupa mutarea pe alt calculator")
p.add_argument("--nume", help="textul mare")
p.add_argument("--data", default="", help="al doilea rand, orice text")
p.add_argument("--stiluri", nargs="+", help="stil cunoscut sau un folder din userdata/rame")
a = p.parse_args()
if a.din_nou:
    ev = eveniment.stare()
    modele = [{**m, "altfel": ev["altfel"].get(m["stil"])} for m in ev["modele"] if m["ales"]]
    eveniment.salveaza(ev["tip"], ev["text1"], ev["text2"], ev["indemn"], modele)
    print("Eveniment aplicat din nou:", ev["text1"])
    raise SystemExit
if not (a.nume and a.stiluri):
    p.error("lipsesc --nume si --stiluri")
stiluri = list(dict.fromkeys(a.stiluri))
for s in stiluri:
    if s not in eveniment.toate():
        p.error(f"{s}: nu e un stil cunoscut si nici un folder cu rama_poza.png si rama_colaj.png")
tip = "botez" if all(s.startswith("botez") for s in stiluri) else "nunta" if all(s.startswith("nunta") for s in stiluri) else "alt"
eveniment.salveaza(tip, a.nume, a.data, eveniment.INDEMN, [{"stil": s, "eticheta": eveniment.ETICHETE.get(s, s)} for s in stiluri])
print("Modele:", ", ".join(stiluri))
