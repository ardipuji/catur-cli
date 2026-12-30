import shutil
import time
from types import SimpleNamespace

from .config import VERSI
from .i18n import tr

from .tui import (
    AKSEN, AKSEN_GELAP, AKSEN_TERANG, APP_BG, BOLD, NOBOLD, PANEL_BG,
    PANEL_BG2, PENGATURAN, RESET, TEKS, TEKS_REDUP, TEMA, _baris_tombol,
    baca_input_event, bangun_header_dasar, bangun_papan, baris_huruf, bungkus_teks,
    campur, cek_tombol, fg, isi_panel, kode_bahasa, layar_sentuh, nama_tema,
    panjang_terlihat, papan_contoh, pilih_bahasa, pilih_sel, tampilkan_pintasan,
    tema_aktif, tengah, tulis_frame,
)

from .update import tampilkan_popup_update

from . import tui

HURUF_BESAR = {
    'C': [" ██████╗", "██╔════╝", "██║     ", "██║     ", "╚██████╗", " ╚═════╝"],
    'A': [" █████╗ ", "██╔══██╗", "███████║", "██╔══██║", "██║  ██║", "╚═╝  ╚═╝"],
    'T': ["████████╗", "╚══██╔══╝", "   ██║   ", "   ██║   ", "   ██║   ", "   ╚═╝   "],
    'U': ["██╗   ██╗", "██║   ██║", "██║   ██║", "██║   ██║", "╚██████╔╝", " ╚═════╝ "],
    'R': ["██████╗ ", "██╔══██╗", "██████╔╝", "██╔══██╗", "██║  ██║", "╚═╝  ╚═╝"],
    'L': ["██╗     ", "██║     ", "██║     ", "██║     ", "███████╗", "╚══════╝"],
    'I': ["██╗", "██║", "██║", "██║", "██║", "╚═╝"],
    ' ': ["   "] * 6,
}

HURUF_KECIL = {
    'C': ".#### ##... ##... ##... ##... .####",
    'A': ".###. ##.## ##.## ##### ##.## ##.##",
    'T': "###### ..##.. ..##.. ..##.. ..##.. ..##..",
    'U': "##.## ##.## ##.## ##.## ##.## .###.",
    'R': "####. ##.## ##.## ####. ##.## ##.##",
    'L': "##... ##... ##... ##... ##... #####",
    'I': "## ## ## ## ## ##",
}

def susun_judul(kata):
    hasil = [""] * 6
    for huruf in kata:
        pola = HURUF_BESAR[huruf]
        lebar = max(len(p) for p in pola)
        for i in range(6):
            hasil[i] += pola[i].ljust(lebar)
    return hasil

def _judul_kecil(kata):
    huruf = [HURUF_KECIL[h].split() for h in kata]
    px = [" ".join(h[i] for h in huruf).replace('.', ' ') for i in range(6)]
    peta = {(True, True): '█', (True, False): '▀', (False, True): '▄',
            (False, False): ' '}
    return ["".join(peta[(a == '#', b == '#')] for a, b in zip(px[j], px[j + 1]))
            for j in (0, 2, 4)]

def warnai_judul(baris):
    atas, bawah = (156, 218, 255), (38, 116, 224)
    bayangan = (34, 98, 178)
    hasil = []
    for i, b in enumerate(baris):
        isi = campur(atas, bawah, i / max(1, len(baris) - 1))
        s = BOLD
        kini = None
        for ch in b:
            w = isi if ch == '█' else bayangan
            if w != kini:
                s += fg(w)
                kini = w
            s += ch
        hasil.append(s + RESET)
    return hasil

def bangun_splash(nyala=True):
    tui.TOMBOL_LAYAR = []
    kol, baris = shutil.get_terminal_size((100, 35))
    W = max(30, min(kol - 2, 76))
    dalam = W - 2

    if dalam >= 66 and baris >= 19:
        judul = warnai_judul(susun_judul("CATUR CLI"))
    elif dalam >= 44 and baris >= 26:
        judul = (warnai_judul(susun_judul("CATUR")) + [""]
                 + warnai_judul(susun_judul("CLI")))
    elif kol >= 56 and baris >= 15:
        judul = warnai_judul([a + "    " + b for a, b in
                              zip(_judul_kecil("CATUR"), _judul_kecil("CLI"))])
    elif kol >= 36 and baris >= 17:
        judul = warnai_judul(_judul_kecil("CATUR") + [""] + _judul_kecil("CLI"))
    else:
        judul = [f"{BOLD}{fg(AKSEN_TERANG)}♞ CATUR CLI{RESET}",
                 f"{fg(AKSEN_GELAP)}{'━' * 11}{RESET}"]

    if dalam >= 46:
        tagline = tr("Play chess right from your terminal",
                     "Catur tanpa ribet, langsung dari terminalmu")
        mulai = tr("Press [ENTER] or tap to start playing",
                   "Tekan [ENTER] atau ketuk layar untuk mulai bermain")
    else:
        tagline = tr("Chess right in your terminal",
                     "Catur langsung dari terminalmu")
        mulai = tr("Tap / [ENTER] to start", "Ketuk layar / [ENTER] untuk mulai")
    if len(mulai) > dalam - 2:
        mulai = tr("Tap the screen to start", "Ketuk layar untuk mulai")
    teks_bantuan = f"{BOLD}{fg(TEKS)}?{NOBOLD}  {fg(TEKS_REDUP)}{tr('view all shortcuts', 'lihat semua pintasan')}{RESET}"

    isi = [""] + judul + ["",
           f"{BOLD}{fg(TEKS)}{tagline}{RESET}", "",
           teks_bantuan, "",
           f"{BOLD}{fg(AKSEN if nyala else campur(AKSEN, APP_BG, 0.55))}{mulai}{RESET}", ""]

    B = fg(AKSEN)
    judul_atas = " ● CaturCLI "
    sisa = dalam - len(judul_atas)
    kiri = sisa // 2
    atas = (f"{B}╭{'─' * kiri}{BOLD}{judul_atas}{NOBOLD}{B}{'─' * (sisa - kiri)}╮{RESET}")
    label = f" v{VERSI} • Python CLI "
    sisa = dalam - len(label)
    kiri = sisa // 2
    bawah = (f"{B}╰{'─' * kiri}{RESET}{fg(TEKS_REDUP)}{label}{RESET}"
             f"{B}{'─' * (sisa - kiri)}╯{RESET}")
    kotak = [atas]
    for s in isi:
        kotak.append(f"{B}│{RESET}{tengah(s, dalam)}{B}│{RESET}")
    kotak.append(bawah)

    x0 = (kol - W) // 2 + 1
    y0 = max(1, (baris - len(kotak)) // 2)
    lines = [""] * (y0 - 1)
    pad = " " * (x0 - 1)
    for s in kotak:
        lines.append(pad + s)

    idx = isi.index(teks_bantuan)
    y = y0 + 1 + idx
    tui.TOMBOL_LAYAR.append((x0, y, x0 + W - 1, y, 'bantuan'))
    return lines

def tampilkan_splash():
    nyala = True
    while True:
        tulis_frame(bangun_splash(nyala))
        tipe, nilai = baca_input_event(timeout=0.6)
        if tipe == 'TIMEOUT':
            nyala = not nyala
            continue
        if tipe == 'RESIZE':
            continue
        if tipe == 'KEY':
            if nilai in ('q', 'QUIT'):
                return False
            if nilai == '?':
                tampilkan_pintasan()
                continue
            return True
        if tipe == 'MOUSE':
            if cek_tombol(*nilai) == 'bantuan':
                tampilkan_pintasan()
                continue
            return True

def menu_items():
    return [
        ("1", "EASY",
         tr("Casual — offbeat openings and the occasional slip",
            "Santai — pembuka offbeat & sesekali lengah"), 1),
        ("2", "MEDIUM",
         tr("Classic — solid openings and rare blunders",
            "Klasik — pembuka solid & jarang blunder"), 2),
        ("3", "HARD",
         tr("Tactical — sharp openings, aggressive and ML-adaptive",
            "Taktis — pembuka tajam, agresif & adaptif ML"), 3),
        ("4", tr("CREATE ROOM", "BUAT ROOM"),
         tr("Create a 6-digit room — you are WHITE",
            "Buat room 6 digit — kamu PUTIH"), 'buat_room'),
        ("5", tr("JOIN ROOM", "MASUK ROOM"),
         tr("Join with a code — you are BLACK",
            "Gabung pakai kode — kamu HITAM"), 'masuk_room'),
        ("T", tr("THEME", "TEMA"), None, 'tema'),
        ("Q", tr("QUIT", "KELUAR"),
         tr("Close the terminal chess app", "Tutup aplikasi catur terminal"), None),
    ]

URUTAN_MENU = [0, 1, 2, 3, 4, 6]

def detail_menu():
    return {
        0: (tr("Casual Bot", "Bot Santai"), tr("Play a bot", "Lawan bot"),
            tr("Offbeat openings and the occasional slip. Great for a warm-up or for new players.",
               "Pembuka offbeat dan sesekali lengah. Cocok untuk pemanasan atau yang baru belajar.")),
        1: (tr("Classic Bot", "Bot Klasik"), tr("Play a bot", "Lawan bot"),
            tr("Solid openings and rare blunders. A balanced opponent for practice.",
               "Pembuka solid dan jarang blunder. Lawan yang seimbang untuk latihan.")),
        2: (tr("Tactical Bot", "Bot Taktis"), tr("Play a bot", "Lawan bot"),
            tr("Sharp openings, aggressive play, and adaptation from the ML model trained on your games.",
               "Pembuka tajam, bermain agresif, dan beradaptasi dengan model ML dari permainanmu.")),
        3: (tr("Create Online Room", "Buat Room Online"), tr("Online 1 vs 1", "Online 1 vs 1"),
            tr("Create a 6-digit room and share the code with a friend. You play WHITE.",
               "Buat room 6 digit lalu bagikan kodenya ke teman. Kamu bermain PUTIH.")),
        4: (tr("Join Online Room", "Masuk Room Online"), tr("Online 1 vs 1", "Online 1 vs 1"),
            tr("Enter the 6-digit code from your friend. You play BLACK.",
               "Masukkan kode 6 digit dari temanmu. Kamu bermain HITAM.")),
        6: (tr("Quit", "Keluar"), tr("Application", "Aplikasi"),
            tr("Close the terminal chess app.", "Tutup aplikasi catur terminal.")),
    }

_GESER = {'mulai': 0.0, 'aktif': False}

def teks_jalan(teks, lebar):
    lebar = max(1, lebar)
    if len(teks) <= lebar:
        return teks
    _GESER['aktif'] = True
    lebih = len(teks) - lebar
    langkah = int((time.monotonic() - _GESER['mulai']) / 0.25) % (lebih + 12)
    awal = max(0, min(lebih, langkah - 6))
    return teks[awal:awal + lebar]

def baris_item_menu(idx, aktif, lebar, tinggi):
    kode, judul, desk, jenis = menu_items()[idx]
    pilih = (idx == aktif)
    latar = PANEL_BG2 if pilih else PANEL_BG
    tanda = f"{BOLD}{fg(AKSEN)}▌{NOBOLD}" if pilih else " "
    warna_judul = AKSEN if pilih else TEKS
    r1 = (f"{tanda} {fg(TEKS_REDUP)}{kode}{RESET}  "
          f"{BOLD}{fg(warna_judul)}{judul}{NOBOLD}{RESET}")
    if tinggi == 1 and desk:
        sisa = lebar - panjang_terlihat(r1) - 3
        if sisa >= 8:
            r1 += f"  {fg(TEKS_REDUP)}{teks_jalan(desk, sisa)}{RESET}"
    rows = [r1]
    if tinggi > 1:
        rows += [f"     {fg(TEKS_REDUP)}{teks_jalan(desk or '', max(4, lebar - 7))}{RESET}", ""]
    return [isi_panel(r, lebar, latar) for r in rows[:tinggi]]

def aktifkan_item(idx):
    jenis = menu_items()[idx][3]
    if isinstance(jenis, int):
        return jenis
    if jenis in ('buat_room', 'masuk_room'):
        return jenis
    if jenis == 'tema':
        PENGATURAN['tema'] = (PENGATURAN['tema'] + 1) % len(TEMA)
        return 'tetap'
    return None

def _bar_bawah_menu(kol, y):
    kiri = f" {fg(TEKS_REDUP)}v{VERSI} · Python CLI{RESET}"
    kode = kode_bahasa().upper()
    label_bahasa = tr("language", "bahasa")
    label_bantu = tr("shortcuts", "pintasan")
    label_keluar = tr("quit", "keluar")
    kanan_teks = f"{kode}  {label_bahasa}    ?  {label_bantu}    Q  {label_keluar} "
    x_awal = kol - len(kanan_teks) + 1
    lebar_bahasa = len(kode) + 2 + len(label_bahasa)
    lebar_bantu = 1 + 2 + len(label_bantu)
    x_bahasa = x_awal
    x_bantu = x_bahasa + lebar_bahasa + 4
    x_keluar = x_bantu + lebar_bantu + 4
    kanan = (f"{BOLD}{fg(AKSEN)}{kode}{NOBOLD}{fg(TEKS_REDUP)}  {label_bahasa}    "
             f"{BOLD}{fg(AKSEN)}?{NOBOLD}{fg(TEKS_REDUP)}  {label_bantu}    "
             f"{BOLD}{fg(AKSEN)}Q{NOBOLD}{fg(TEKS_REDUP)}  {label_keluar} {RESET}")
    tui.TOMBOL_LAYAR.append((x_bahasa, y, x_bahasa + lebar_bahasa - 1, y, 'm_bahasa'))
    tui.TOMBOL_LAYAR.append((x_bantu, y, x_bantu + lebar_bantu - 1, y, 'm_bantu'))
    tui.TOMBOL_LAYAR.append((x_keluar, y, x_keluar + len('Q  ') + len(label_keluar) - 1, y, 'm_keluar'))
    spasi = max(1, kol - panjang_terlihat(kiri) - len(kanan_teks))
    return isi_panel(kiri + " " * spasi + kanan, kol, PANEL_BG)

def _stub_pratinjau():
    return SimpleNamespace(langkah_valid=set(), terpilih=None, skak_pos=set(),
                           jejak=set(), pakai_kursor=False, kursor=(0, 0),
                           warna_kamu='putih')

def bangun_menu_lebar(aktif, kol, baris):
    sbw = 34 if kol >= 110 else 30
    mw = kol - 2 - sbw - 1
    ph = baris - 4
    x_side, x_main = 2, 2 + sbw + 1
    kotak = []

    kepala = [isi_panel("", sbw),
              isi_panel(f"  {BOLD}{fg(AKSEN)}●{NOBOLD}{RESET} {BOLD}{fg(TEKS)}CaturCLI{RESET}", sbw),
              isi_panel("", sbw),
              isi_panel(f"  {BOLD}{fg(TEKS)}{tr('Game Modes', 'Mode Permainan')}{RESET}", sbw),
              isi_panel(f"  {fg(TEKS_REDUP)}{tr('Play bots • online 1 vs 1', 'Lawan bot • online 1 vs 1')}{RESET}", sbw),
              isi_panel("", sbw)]
    n = len(URUTAN_MENU)
    ih = max(1, min(3, (ph - len(kepala) - 3) // n))
    side = list(kepala)
    for idx in URUTAN_MENU:
        y1 = 2 + len(side)
        side += baris_item_menu(idx, aktif, sbw, ih)
        kotak.append((x_side, x_side + sbw - 1, y1, 2 + len(side) - 1, idx))
    while len(side) < ph - 1:
        side.append(isi_panel("", sbw))
    side.append(isi_panel(f"  {fg(TEKS_REDUP)}{tr('Theme', 'Tema')}  {fg(TEKS)}{nama_tema()}{RESET}", sbw))
    side = side[:ph]

    judul, kategori, desk = detail_menu()[aktif]
    atas = [isi_panel("", mw),
            isi_panel(f"  {BOLD}{fg(AKSEN)}{judul}{RESET}", mw),
            isi_panel(f"  {fg(TEKS_REDUP)}{kategori}{RESET}", mw)]
    baris_desk = bungkus_teks(desk, mw - 6)[:2]
    for b in baris_desk:
        atas.append(isi_panel(f"  {fg(TEKS)}{b}{RESET}", mw))
    for _ in range(2 - len(baris_desk)):
        atas.append(isi_panel("", mw))
    atas.append(isi_panel("", mw))
    y_tombol = 2 + ph - 2
    bawah = [isi_panel("", mw), None, isi_panel("", mw)]
    sisa = ph - len(atas) - len(bawah)
    tengah_baris = []
    sel = pilih_sel(mw - 4, sisa - 1) if sisa >= 9 else None
    if sel is not None:
        L = SimpleNamespace(cw=sel[0], ch=sel[1])
        papan_p = bangun_papan(_stub_pratinjau(), kisi=papan_contoh(), tata=L)
        papan_p.append(baris_huruf(False, L))
        lebar_p = 2 + 8 * L.cw
        kiri_p = (mw - lebar_p) // 2
        atas_p = (sisa - len(papan_p)) // 2
        tengah_baris = [isi_panel("", mw)] * atas_p
        for b in papan_p:
            tengah_baris.append(isi_panel(" " * kiri_p + b, mw))
    else:
        tengah_baris = [isi_panel("", mw)] * max(0, sisa // 2 - 1)
        tengah_baris.append(isi_panel(tengah(f"{fg(AKSEN)}♞{RESET}", mw), mw))
        tengah_baris.append(isi_panel(tengah(f"{fg(TEKS_REDUP)}{tr('Choose a game mode on the left', 'Pilih mode permainan di sebelah kiri')}{RESET}", mw), mw))
    while len(tengah_baris) < sisa:
        tengah_baris.append(isi_panel("", mw))
    tengah_baris = tengah_baris[:sisa]

    pilihan_tombol = [
        [(tr("▶ Start (Enter)", "▶ Mulai (Enter)"), 'm_mulai', AKSEN),
         (tr(f"Theme: {nama_tema()} (T)", f"Tema: {nama_tema()} (T)"), 'm_tema', PANEL_BG2)],
        [(tr("▶ Start", "▶ Mulai"), 'm_mulai', AKSEN),
         (tr(f"Theme: {nama_tema()}", f"Tema: {nama_tema()}"), 'm_tema', PANEL_BG2)],
        [("▶", 'm_mulai', AKSEN), (tr("Theme", "Tema"), 'm_tema', PANEL_BG2)],
    ]
    for daftar in pilihan_tombol:
        lebar_tombol = sum(len(t) + 2 for t, _, _ in daftar) + len(daftar) - 1
        if lebar_tombol <= mw - 2:
            break
    tombol = _baris_tombol(daftar, x_main + 2, y_tombol)
    bawah[1] = isi_panel("  " + tombol, mw)
    utama = atas + tengah_baris + bawah
    utama = utama[:ph]

    lines = [""]
    for a, b in zip(side, utama):
        lines.append(" " + a + " " + b)
    while len(lines) < baris - 2:
        lines.append("")
    lines.append(_bar_bawah_menu(kol, baris - 1))
    if layar_sentuh():
        petunjuk = tr('↑↓ choose · tap to start · Q to quit', '↑↓ pilih · ketuk langsung jalan · Q keluar')
    else:
        petunjuk = tr('↑↓ / click to choose · Enter / Start to play', '↑↓ / klik pilih · Enter / Mulai jalankan')
    lines.append(f" {fg(TEKS_REDUP)}{teks_jalan(petunjuk, kol - 2)}{RESET}")
    return lines, kotak

def bangun_menu_sempit(aktif, kol, baris):
    kotak = []
    lebar = kol - 2
    lines = [bangun_header_dasar(kol, tr("terminal chess", "catur terminal")),
             "",
             f" {fg(TEKS_REDUP)}{tr('Choose a game mode', 'Pilih mode permainan')}{RESET}"]
    n = len(URUTAN_MENU)
    bebas = baris - 6
    ih = max(1, min(3, bebas // n))
    for idx in URUTAN_MENU:
        y1 = len(lines) + 1
        for b in baris_item_menu(idx, aktif, lebar, ih):
            lines.append(" " + b)
        kotak.append((1, kol, y1, len(lines), idx))

    while len(lines) < baris - 2:
        lines.append("")
    y = len(lines) + 1
    label_bahasa = f"{tr('LANG', 'BAHASA')}: {kode_bahasa().upper()}"
    if kol >= 38:
        daftar = [(tr(f"THEME: {nama_tema()}", f"TEMA: {nama_tema()}"), 'm_tema', PANEL_BG2),
                  (label_bahasa, 'm_bahasa', PANEL_BG2),
                  ("?", 'm_bantu', AKSEN)]
    else:
        daftar = [(tr("THEME", "TEMA"), 'm_tema', PANEL_BG2),
                  (kode_bahasa().upper(), 'm_bahasa', PANEL_BG2),
                  ("?", 'm_bantu', AKSEN)]
    lines.append(" " + _baris_tombol(daftar, 2, y))
    if layar_sentuh():
        petunjuk = tr('Tap an option · Q to quit', 'Ketuk pilihan · Q keluar')
    else:
        petunjuk = tr('↑↓ / click to choose · Enter to play', '↑↓ / klik pilih · Enter jalankan')
    lines.append(f" {fg(TEKS_REDUP)}{teks_jalan(petunjuk, kol - 2)}{RESET}")
    return lines, kotak

def bangun_menu(aktif):
    tui.TOMBOL_LAYAR = []
    _GESER['aktif'] = False
    kol, baris = shutil.get_terminal_size((100, 35))
    if kol >= 84 and baris >= 22:
        return bangun_menu_lebar(aktif, kol, baris)
    return bangun_menu_sempit(aktif, kol, baris)

def tampilkan_menu(cek_update=None):
    aktif = 0
    cek = cek_update
    gambar = True
    terpilih = None
    while True:
        if terpilih != aktif:
            terpilih = aktif
            _GESER['mulai'] = time.monotonic()
        if gambar:
            lines, kotak = bangun_menu(aktif)
            tulis_frame(lines)
        batas = None
        if cek is not None:
            t, hasil = cek
            if hasil.get('ditangani'):
                cek = None
            elif not t.is_alive():
                hasil['ditangani'] = True
                info = hasil.get('info')
                cek = None
                if info:
                    keputusan = tampilkan_popup_update(info)
                    if keputusan == 'restart':
                        return 'restart'
                gambar = True
                continue
            else:
                batas = 0.2
        if _GESER['aktif']:
            batas = 0.2
        tipe, nilai = baca_input_event(timeout=batas)
        if tipe == 'TIMEOUT':
            gambar = _GESER['aktif']
            continue
        if tipe == 'RESIZE':
            gambar = True
            continue
        gambar = True

        if tipe == 'KEY':
            pos = URUTAN_MENU.index(aktif)
            if nilai in ('UP', 'w'):
                aktif = URUTAN_MENU[(pos - 1) % len(URUTAN_MENU)]
            elif nilai in ('DOWN', 's'):
                aktif = URUTAN_MENU[(pos + 1) % len(URUTAN_MENU)]
            elif nilai == 'ENTER':
                hasil = aktifkan_item(aktif)
                if hasil != 'tetap':
                    return hasil
            elif nilai in ('1', '2', '3'):
                return int(nilai)
            elif nilai == '4':
                return 'buat_room'
            elif nilai == '5':
                return 'masuk_room'
            elif nilai == 't':
                aktifkan_item(5)
            elif nilai == 'l':
                pilih_bahasa()
            elif nilai == '?':
                tampilkan_pintasan()
            elif nilai in ('q', 'QUIT'):
                return None
        elif tipe == 'MOUSE':
            mx, my = nilai
            aksi = cek_tombol(mx, my)
            if aksi == 'm_mulai':
                hasil = aktifkan_item(aktif)
                if hasil != 'tetap':
                    return hasil
            elif aksi == 'm_tema':
                aktifkan_item(5)
            elif aksi == 'm_bahasa':
                pilih_bahasa()
            elif aksi == 'm_bantu':
                tampilkan_pintasan()
            elif aksi == 'm_keluar':
                return None
            else:
                for xa, xb, ya, yb, idx in kotak:
                    if xa <= mx <= xb and ya <= my <= yb:
                        aktif = idx
                        if layar_sentuh():
                            hasil = aktifkan_item(idx)
                            if hasil != 'tetap':
                                return hasil
                        break
