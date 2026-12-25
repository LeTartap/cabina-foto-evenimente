"""Pune in cabina un singur buton, "Tipareste", legat de tipareste.ps1.

Se ruleaza din foto\\cabina\\date, cu cabina oprita. Inlocuieste cele trei butoane demo.
"""

import argparse
import re
from pathlib import Path

from photobooth.appconfig import appconfig
from photobooth.services.config.groups.share import ShareConfigurationSet, ShareProcessing
from photobooth.services.config.models.trigger import KeyboardTrigger, Trigger, UiTrigger

# ce nu e cerut acum ramane cum a fost setat data trecuta
vechi = next((x.processing for x in appconfig.share.actions if "tipareste.ps1" in x.processing.share_command), None)
hartie = re.search(r"-Hartie (\w+)", vechi.share_command) if vechi else None

p = argparse.ArgumentParser()
p.add_argument("--imprimanta", default=vechi.printer_name if vechi else "Canon G600 series HTTP", help="numele din Windows")
p.add_argument("--hartie", default=hartie[1] if hartie else "OtherPhotoPaper3")
p.add_argument("--pauza", type=int, help="secunde intre doua printuri")
a = p.parse_args()
if a.pauza is None:
    if vechi and vechi.printer_name == a.imprimanta:
        a.pauza = vechi.share_blocked_time
    else:
        a.pauza = 60 if "selphy" in a.imprimanta.lower() else 20  # SELPHY scoate o foaie in aproape un minut

# cu / in loc de \ : aplicatia ar sterge backslash-urile din comanda
script = (Path(__file__).resolve().parent / "tipareste.ps1").as_posix()
appconfig.share.actions = [
    ShareConfigurationSet(
        name="Print 10x15",
        handles_images_only=True,
        processing=ShareProcessing(
            share_command=f'powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "{script}" -Fisier "{{filename}}" -Hartie {a.hartie} -Imprimanta "{a.imprimanta}"',
            printer_name=a.imprimanta,
            share_blocked_time=a.pauza,
        ),
        trigger=Trigger(ui_trigger=UiTrigger(title="Tipărește", icon="print"), keyboard_trigger=KeyboardTrigger(keycode="p")),
    )
]
appconfig.persist()
print("Buton legat:", appconfig.share.actions[0].processing.share_command)
