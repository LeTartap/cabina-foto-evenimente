"""Leaga photobooth-app de Nikon Z5 prin digiCamControl.

Se ruleaza din folderul foto\\cabina\\date. Schimba doar camera; restul setarilor raman.
"""

from photobooth.appconfig import appconfig
from photobooth.services.config.groups.cameras import GroupBackend, GroupCameraDigicamcontrol

appconfig.cameras.group_backends = [
    GroupBackend(description="Nikon Z5", backend_config=GroupCameraDigicamcontrol())
]
appconfig.cameras.index_backend_stills = 0
appconfig.cameras.index_backend_video = 0
appconfig.persist()
print("Salvat in", appconfig.model_config.get("json_file"))
