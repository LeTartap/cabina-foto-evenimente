"""Pune in cabina un singur buton, "Tipareste", legat de tipareste.ps1.

Se ruleaza din foto\\cabina\\date, cu cabina oprita. Inlocuieste cele trei butoane demo.
"""

import argparse
from pathlib import Path

from photobooth.appconfig import appconfig
from photobooth.services.config.groups.share import ShareConfigurationSet, ShareProcessing
from photobooth.services.config.models.trigger import KeyboardTrigger, Trigger, UiTrigger

p = argparse.ArgumentParser()
p.add_argument("--hartie", default="OtherPhotoPaper3")
p.add_argument("--pauza", type=int, default=20, help="secunde intre doua printuri")
a = p.parse_args()

# cu / in loc de \ : aplicatia ar sterge backslash-urile din comanda
script = (Path(__file__).resolve().parent / "tipareste.ps1").as_posix()
appconfig.share.actions = [
    ShareConfigurationSet(
        name="Print 10x15",
        handles_images_only=True,
        processing=ShareProcessing(
            share_command=f'powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "{script}" -Fisier "{{filename}}" -Hartie {a.hartie}',
            printer_name="Canon G600 series HTTP",
            share_blocked_time=a.pauza,
        ),
        trigger=Trigger(ui_trigger=UiTrigger(title="Tipărește", icon="print"), keyboard_trigger=KeyboardTrigger(keycode="p")),
    )
]
appconfig.persist()
print("Buton legat:", appconfig.share.actions[0].processing.share_command)
