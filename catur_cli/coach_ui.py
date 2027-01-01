from .i18n import tr
from .tui import (
    AKSEN, BOLD, NOBOLD, PANEL_BG2, RESET, TEKS, bungkus_teks, fg, isi_panel,
    panjang_terlihat, pilih_opsi, potong,
)
from . import coach as coach_mod

def pilih_pelatih():
    opsi = []
    for t in coach_mod.daftar_tingkat():
        opsi.append((t['id'], coach_mod.nama_tingkat(t).upper(),
                     coach_mod.deskripsi_tingkat(t)))
    hasil = pilih_opsi(
        tr("Play with Coach", "Bermain dengan Pelatih"),
        tr("Choose a difficulty. Press C in-game to ask the coach.",
           "Pilih kesulitan. Tekan C saat bermain untuk tanya pelatih."),
        opsi)
    if hasil is None:
        return None
    return coach_mod.tingkat_dari_id(hasil)

def baris_pesan_pelatih(sesi, lebar, maks=3):
    pesan = getattr(sesi, 'pesan_coach', None)
    if getattr(sesi, 'mode', None) != 'coach' or not pesan or maks <= 0:
        return []
    label = tr("COACH", "PELATIH")
    awalan = f" {BOLD}{fg(AKSEN)}{label}{NOBOLD}{RESET}  "
    isi_lebar = max(8, lebar - panjang_terlihat(awalan) - 2)
    potongan = bungkus_teks(str(pesan), isi_lebar)
    if len(potongan) > maks:
        potongan = potongan[:maks]
        potongan[-1] = potong(potongan[-1] + "…", isi_lebar)
    jarak = " " * panjang_terlihat(awalan)
    baris = []
    for i, p in enumerate(potongan):
        awal = awalan if i == 0 else jarak
        baris.append(isi_panel(f"{awal}{fg(TEKS)}{p}{RESET}", lebar, PANEL_BG2))
    return baris
