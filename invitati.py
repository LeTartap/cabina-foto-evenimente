"""Pune cabina in modul pentru invitati: Poza, Colaj, Bumerang, Galerie si Tipareste.

Se ruleaza din foto\\cabina\\date, cu cabina oprita. Nu atinge ramele, printul sau parola.
"""

from photobooth.appconfig import appconfig
from photobooth.services.config.models.frameoverlay import FrameOverlay

STIL = 'class="fixed-center text-h2 text-weight-bold text-center text-white" style="text-shadow: 3px 3px 6px #333;"'

a, ui = appconfig.actions, appconfig.uisettings

# efectele demo: ascunse, inclusiv de pe tastatura
for grup in (a.animation, a.multicamera):
    for actiune in grup:
        actiune.trigger.ui_trigger.show_button = False
        actiune.trigger.keyboard_trigger.keycode = ""

bumerang = a.video[0]
bumerang.trigger.ui_trigger.title = "Bumerang"
bumerang.jobcontrol.countdown_capture = 3.0
bumerang.processing.video_duration = 3

ui.gallery_show_delete = False
ui.gallery_show_download = False  # descarcarea ar scoate invitatii din cabina
ui.gallery_show_filter = False
ui.gallery_show_qrcode = False  # cabina nu e accesibila de pe telefoane
ui.gallery_show_shareprint = True
ui.show_admin_on_frontpage = True
ui.admin_button_invisible = True  # 5 clicuri rapide in coltul din dreapta sus
ui.livestream_frameoverlay = FrameOverlay(enable=False)  # sigla demo peste imaginea live
ui.show_frontpage_timeout = 1
ui.TAKEPIC_MSG_TEXT = "Zâmbiți! 😃"
ui.GALLERY_EMPTY_MSG = f"<div {STIL}>Încă nu sunt poze.<br>Fiți primii! 📷</div>"

appconfig.persist()
print("Mod invitati: setari salvate")
