import shutil

from .i18n import tr
from .tui import (
    AKSEN, BOLD, EMAS, NOBOLD, PANEL_BG, PANEL_BG2, PANEL_BORDER, RESET, TEKS,
    TEKS_REDUP, _baris_tombol, baca_input_event, bangun_header_dasar, cek_tombol,
    fg, isi_panel, potong, tulis_frame,
)
from . import bots as bots_mod
from . import tui

def _kartu_bot(bdata, card_w, pilih):
    latar = PANEL_BG2 if pilih else PANEL_BG
    nama = bots_mod.nama_bot(bdata)
    elo = bots_mod.elo_bot(bdata)
    desk = bots_mod.deskripsi_bot(bdata)
    ikon = bdata.get('ikon', '♟')
    tanda = f"{BOLD}{fg(AKSEN)}▌{NOBOLD}" if pilih else " "
    warna_nama = AKSEN if pilih else TEKS
    r1 = (f"{tanda} {fg(AKSEN)}{ikon}{RESET} "
          f"{BOLD}{fg(warna_nama)}{nama}{NOBOLD}{RESET}")
    r2 = f"   {BOLD}{fg(EMAS)}ELO {elo}{NOBOLD}"
    r3 = f"   {fg(TEKS_REDUP)}{potong(desk, max(4, card_w - 4))}{RESET}"
    return [isi_panel(r, card_w, latar) for r in (r1, r2, r3)]

def _batas_geser(geser, total_baris, vis_rows):
    return max(0, min(geser, max(0, total_baris - vis_rows)))

def _jaga_terlihat(aktif, cols, geser, vis_rows, total_baris):
    baris_aktif = aktif // cols
    if baris_aktif < geser:
        geser = baris_aktif
    elif baris_aktif >= geser + vis_rows:
        geser = baris_aktif - vis_rows + 1
    return _batas_geser(geser, total_baris, vis_rows)

def _tata_grid(grid_w, vis_rows, jumlah):
    inner_w = grid_w
    cols = 2
    total_baris = 0
    scroll = False
    for _ in range(4):
        cols = 3 if inner_w >= 120 else (2 if inner_w >= 64 else 1)
        total_baris = (jumlah + cols - 1) // cols
        scroll = total_baris > vis_rows
        target = grid_w - 2 if scroll else grid_w
        if target == inner_w:
            break
        inner_w = target
    cols = 3 if inner_w >= 120 else (2 if inner_w >= 64 else 1)
    total_baris = (jumlah + cols - 1) // cols
    scroll = total_baris > vis_rows
    return cols, total_baris, scroll, inner_w

def _pasang_bilah_scroll(galeri, geser, vis_rows, total_baris, kolom_bar):
    area = len(galeri)
    if area <= 0:
        return
    thumb_len = max(1, min(area, int(round(vis_rows / total_baris * area))))
    max_geser = max(0, total_baris - vis_rows)
    if max_geser > 0:
        thumb_start = int(round(geser / max_geser * (area - thumb_len)))
    else:
        thumb_start = 0
    thumb = f"{fg(AKSEN)}█{RESET}"
    track = f"{fg(PANEL_BORDER)}│{RESET}"
    for i in range(area):
        isi = galeri[i]
        kurang = kolom_bar - tui.panjang_terlihat(isi)
        if kurang > 0:
            isi += " " * kurang
        galeri[i] = isi + (thumb if thumb_start <= i < thumb_start + thumb_len else track)

def pilih_bot():
    daftar = bots_mod.semua_bot()
    if not daftar:
        return None
    aktif = 0
    geser = 0
    while True:
        tui.TOMBOL_LAYAR = []
        kol, baris = shutil.get_terminal_size((100, 35))
        grid_w = max(30, min(kol - 2, 122))
        x0 = max(1, (kol - grid_w) // 2 + 1)
        pad = " " * (x0 - 1)
        tinggi_card = 3
        ruang_atas = 6
        ruang_bawah = 4
        vis_rows = max(1, (baris - ruang_atas - ruang_bawah) // (tinggi_card + 1))
        cols, total_baris, scroll, inner_w = _tata_grid(grid_w, vis_rows, len(daftar))
        card_w = max(18, (inner_w - (cols - 1)) // cols)
        geser = _jaga_terlihat(aktif, cols, geser, vis_rows, total_baris)
        akhir = min(total_baris, geser + vis_rows)

        lines = [bangun_header_dasar(kol, tr("Play Bot", "Lawan Bot")), ""]
        lines.append(pad + isi_panel(
            f"  {BOLD}{fg(TEKS)}{tr('Bot Gallery', 'Galeri Bot')}{NOBOLD}", grid_w))
        info_kiri = tr("Pick a bot — strength follows its Elo rating.",
                       "Pilih bot — kekuatannya mengikuti rating Elo.")
        indikator = f"{geser * cols + 1}-{min(len(daftar), akhir * cols)}/{len(daftar)}"
        if scroll:
            panah = f"{'▲' if geser > 0 else ' '}{'▼' if akhir < total_baris else ' '} "
        else:
            panah = ""
        sisa_info = max(8, grid_w - 5 - len(indikator) - len(panah))
        lines.append(pad + isi_panel(
            f"  {fg(TEKS_REDUP)}{potong(info_kiri, sisa_info)}{RESET}"
            f"{fg(TEKS_REDUP)}  {panah}{indikator}{RESET}", grid_w))
        lines.append("")

        galeri = []
        kotak = []
        for rr in range(geser, akhir):
            y1 = len(lines) + len(galeri) + 1
            kartu = []
            for cc in range(cols):
                idx = rr * cols + cc
                if idx >= len(daftar):
                    kartu.append([isi_panel("", card_w) for _ in range(tinggi_card)])
                    continue
                kartu.append(_kartu_bot(daftar[idx], card_w, idx == aktif))
            for sub in range(tinggi_card):
                galeri.append(pad + " ".join(c[sub] for c in kartu))
            for cc in range(cols):
                idx = rr * cols + cc
                if idx < len(daftar):
                    xa = x0 + cc * (card_w + 1)
                    kotak.append((xa, xa + card_w - 1, y1, y1 + tinggi_card - 1, idx))
            galeri.append("")

        bar_y0 = len(lines) + 1
        bar_y1 = bar_y0 + len(galeri) - 1
        bar_x = x0 + grid_w - 1
        if scroll:
            _pasang_bilah_scroll(galeri, geser, vis_rows, total_baris, bar_x - 1)
        lines.extend(galeri)

        target = baris - 3
        while len(lines) < target:
            lines.append("")
        y_tombol = len(lines) + 1
        lines.append(pad + _baris_tombol(
            [(tr("BACK", "KEMBALI"), 'kembali', PANEL_BG2)], x0, y_tombol))
        if scroll:
            petunjuk = tr('Arrows / WASD / wheel choose · Enter select · Esc back',
                          'Panah / WASD / roda pilih · Enter pilih · Esc kembali')
            pendek = tr('↑↓ / wheel choose · Enter · Esc back',
                        '↑↓ / roda pilih · Enter · Esc kembali')
        else:
            petunjuk = tr('Arrows / WASD choose · Enter select · Esc back',
                          'Panah / WASD pilih · Enter pilih · Esc kembali')
            pendek = tr('↑↓ choose · Enter · Esc back', '↑↓ pilih · Enter · Esc kembali')
        if grid_w < 60:
            petunjuk = pendek
        lines.append(pad + f"{fg(TEKS_REDUP)}{potong(petunjuk, grid_w)}{RESET}")
        tulis_frame(lines[:baris])
        tipe, nilai = baca_input_event()
        if tipe == 'RESIZE':
            continue
        if tipe == 'KEY':
            if nilai in ('ESC', 'q', 'm'):
                return None
            if nilai == 'QUIT':
                raise KeyboardInterrupt
            if nilai in ('LEFT', 'a'):
                if aktif > 0:
                    aktif -= 1
            elif nilai in ('RIGHT', 'd'):
                if aktif + 1 < len(daftar):
                    aktif += 1
            elif nilai in ('UP', 'w'):
                if aktif - cols >= 0:
                    aktif -= cols
            elif nilai in ('DOWN', 's'):
                if aktif + cols < len(daftar):
                    aktif += cols
            elif nilai in ('ENTER', ' '):
                return daftar[aktif]
            elif nilai.isdigit() and 1 <= int(nilai) <= len(daftar):
                return daftar[int(nilai) - 1]
            geser = _jaga_terlihat(aktif, cols, geser, vis_rows, total_baris)
        elif tipe == 'WHEEL':
            if scroll:
                baris_aktif = aktif // cols + (-1 if nilai > 0 else 1)
                if 0 <= baris_aktif < total_baris:
                    target_idx = baris_aktif * cols + (aktif % cols)
                    aktif = min(len(daftar) - 1, target_idx)
                    geser = _jaga_terlihat(aktif, cols, geser, vis_rows, total_baris)
        elif tipe == 'MOUSE':
            mx, my = nilai
            if cek_tombol(mx, my) == 'kembali':
                return None
            if scroll and mx == bar_x and bar_y0 <= my <= bar_y1:
                max_geser = max(0, total_baris - vis_rows)
                prop = (my - bar_y0) / max(1, bar_y1 - bar_y0)
                geser = max(0, min(max_geser, int(round(prop * max_geser))))
                aktif = min(len(daftar) - 1, geser * cols + (aktif % cols))
                continue
            for xa, xb, ya, yb, idx in kotak:
                if xa <= mx <= xb and ya <= my <= yb:
                    return daftar[idx]
