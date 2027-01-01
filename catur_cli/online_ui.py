from .i18n import tr
from .tui import pilih_opsi

def pilih_mode_online():
    return pilih_opsi(
        tr("Online 1 vs 1", "Online 1 vs 1"),
        tr("Play a friend with a 6-digit room code.",
           "Lawan teman dengan kode room 6 digit."), [
            ('buat_room', tr("CREATE ROOM", "BUAT ROOM"),
             tr("Create a room and share the code — you are WHITE",
                "Buat room dan bagikan kodenya — kamu PUTIH")),
            ('masuk_room', tr("JOIN ROOM", "MASUK ROOM"),
             tr("Join with a friend's code — you are BLACK",
                "Gabung pakai kode teman — kamu HITAM")),
        ])
