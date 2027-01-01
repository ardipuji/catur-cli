import math
import os
import re
import select
import shutil
import sys
import time
import unicodedata
from types import SimpleNamespace

if os.name == 'nt':
    import ctypes
    from ctypes import wintypes
else:
    import tty
    import termios

from . import engine
from .i18n import atur_bahasa, bahasa_aktif, tr

if os.name == 'nt':
    class COORD(ctypes.Structure):
        _fields_ = [("X", wintypes.SHORT), ("Y", wintypes.SHORT)]

    class KEY_EVENT_RECORD(ctypes.Structure):
        class _UChar(ctypes.Union):
            _fields_ = [("UnicodeChar", wintypes.WCHAR), ("AsciiChar", ctypes.c_char)]
        _fields_ = [
            ("bKeyDown", wintypes.BOOL),
            ("wRepeatCount", wintypes.WORD),
            ("wVirtualKeyCode", wintypes.WORD),
            ("wVirtualScanCode", wintypes.WORD),
            ("uChar", _UChar),
            ("dwControlKeyState", wintypes.DWORD),
        ]

    class MOUSE_EVENT_RECORD(ctypes.Structure):
        _fields_ = [
            ("dwMousePosition", COORD),
            ("dwButtonState", wintypes.DWORD),
            ("dwControlKeyState", wintypes.DWORD),
            ("dwEventFlags", wintypes.DWORD),
        ]

    class WINDOW_BUFFER_SIZE_RECORD(ctypes.Structure):
        _fields_ = [("dwSize", COORD)]

    class MENU_EVENT_RECORD(ctypes.Structure):
        _fields_ = [("dwCommandId", wintypes.UINT)]

    class FOCUS_EVENT_RECORD(ctypes.Structure):
        _fields_ = [("bSetFocus", wintypes.BOOL)]

    class INPUT_RECORD(ctypes.Structure):
        class _Event(ctypes.Union):
            _fields_ = [
                ("KeyEvent", KEY_EVENT_RECORD),
                ("MouseEvent", MOUSE_EVENT_RECORD),
                ("WindowBufferSizeEvent", WINDOW_BUFFER_SIZE_RECORD),
                ("MenuEvent", MENU_EVENT_RECORD),
                ("FocusEvent", FOCUS_EVENT_RECORD),
            ]
        _fields_ = [("EventType", wintypes.WORD), ("Event", _Event)]

    _kernel32 = ctypes.windll.kernel32
    _hIn = _kernel32.GetStdHandle(-10)
    _hOut = _kernel32.GetStdHandle(-11)
    _old_in_mode = wintypes.DWORD()
    _old_out_mode = wintypes.DWORD()
else:
    _old_termios = None

_tui_aktif = False

_tui_in_mode = None

_tui_out_mode = None

def atur_mouse(aktif):
    if not _tui_aktif:
        return
    if aktif:
        sys.stdout.write("\033[?1000h\033[?1006h")
    else:
        sys.stdout.write("\033[?1006l\033[?1000l")
    sys.stdout.flush()

def aktifkan_tui():
    global _old_termios, _tui_aktif, _tui_in_mode, _tui_out_mode, _old_in_mode, _old_out_mode
    if os.name == 'nt':
        _kernel32.GetConsoleMode(_hOut, ctypes.byref(_old_out_mode))
        _old_out_mode = _old_out_mode
        _kernel32.SetConsoleMode(_hOut, _old_out_mode.value | 0x0004)
        _tui_out_mode = _old_out_mode.value | 0x0004

        _kernel32.GetConsoleMode(_hIn, ctypes.byref(_old_in_mode))

        new_in_mode = (_old_in_mode.value | 0x0010 | 0x0080) & ~0x0040
        _kernel32.SetConsoleMode(_hIn, new_in_mode)
        _tui_in_mode = new_in_mode
    else:
        fd = sys.stdin.fileno()
        _old_termios = termios.tcgetattr(fd)
        tty.setcbreak(fd)

    sys.stdout.write("\033[?1049h\033[?25l\033[?1000h\033[?1006h\033[?7l\033]0;Catur CLI\007")
    sys.stdout.flush()
    _tui_aktif = True

def nonaktifkan_tui():
    global _tui_aktif
    if not _tui_aktif:
        return
    _tui_aktif = False
    sys.stdout.write("\033[0m\033[?7h\033[?1006l\033[?1000l\033[?25h\033[?1049l")
    sys.stdout.flush()
    if os.name == 'nt':
        _kernel32.SetConsoleMode(_hIn, _old_in_mode.value)
        _kernel32.SetConsoleMode(_hOut, _old_out_mode.value)
    elif _old_termios is not None:
        termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, _old_termios)

def _baca_windows_siap(teks=False):
    rec = INPUT_RECORD()
    count = wintypes.DWORD()
    while True:
        if not _kernel32.GetNumberOfConsoleInputEvents(_hIn, ctypes.byref(count)):
            return None
        if count.value == 0:
            return None
        _kernel32.ReadConsoleInputW(_hIn, ctypes.byref(rec), 1, ctypes.byref(count))
        if rec.EventType == 0x0001:
            ke = rec.Event.KeyEvent
            if ke.bKeyDown:
                vk = ke.wVirtualKeyCode
                if vk == 0x26: return ('KEY', 'UP')
                if vk == 0x28: return ('KEY', 'DOWN')
                if vk == 0x25: return ('KEY', 'LEFT')
                if vk == 0x27: return ('KEY', 'RIGHT')
                if vk == 0x0D: return ('KEY', 'ENTER')
                if vk == 0x08: return ('KEY', 'BACKSPACE')
                if vk == 0x1B: return ('KEY', 'ESC')
                ch = ke.uChar.UnicodeChar
                if ch == '\x03': return ('KEY', 'QUIT')
                if ch and ch != '\x00':
                    return ('KEY', ch if teks else ch.lower())
        elif rec.EventType == 0x0002:
            me = rec.Event.MouseEvent
            if me.dwEventFlags == 0x0004:
                delta = ctypes.c_short((me.dwButtonState >> 16) & 0xFFFF).value
                if delta:
                    return ('WHEEL', 1 if delta > 0 else -1)
            elif me.dwEventFlags == 0 and (me.dwButtonState & 0x0001):
                return ('MOUSE', (me.dwMousePosition.X + 1, me.dwMousePosition.Y + 1))
        elif rec.EventType == 0x0004:
            return ('RESIZE', None)

def _baca_unix(timeout=None, teks=False):
    fd = sys.stdin.fileno()
    ukuran = shutil.get_terminal_size()
    batas = None if timeout is None else time.monotonic() + timeout
    peta_panah = {'[A': 'UP', '[B': 'DOWN', '[C': 'RIGHT', '[D': 'LEFT',
                  'OA': 'UP', 'OB': 'DOWN', 'OC': 'RIGHT', 'OD': 'LEFT'}
    while True:
        jeda = 0.1
        if batas is not None:
            jeda = max(0.0, min(jeda, batas - time.monotonic()))
        if not select.select([fd], [], [], jeda)[0]:
            if shutil.get_terminal_size() != ukuran:
                return ('RESIZE', None)
            if batas is not None and time.monotonic() >= batas:
                return ('TIMEOUT', None)
            continue
        data = os.read(fd, 1)
        if not data:
            return ('KEY', 'QUIT')
        ch = data.decode('latin-1')

        if ch == '\x1b':
            seq = ''
            while select.select([fd], [], [], 0.1)[0]:
                c = os.read(fd, 1).decode('latin-1')
                seq += c
                if seq == 'O':
                    continue
                if c.isalpha() or c == '~':
                    break
            if not seq:
                return ('KEY', 'ESC')
            if seq.startswith('[<') and seq[-1] in ('M', 'm'):
                if seq[-1] == 'M':
                    try:
                        tombol, x, y = seq[2:-1].split(';')
                        kode = int(tombol)
                        dasar = kode & ~28
                        if dasar == 0:
                            return ('MOUSE', (int(x), int(y)))
                        if dasar == 64:
                            return ('WHEEL', 1)
                        if dasar == 65:
                            return ('WHEEL', -1)
                    except ValueError:
                        pass
                continue
            if seq in peta_panah:
                return ('KEY', peta_panah[seq])
            continue

        if ch in ('\r', '\n'):
            return ('KEY', 'ENTER')
        if ch in ('\x7f', '\x08'):
            return ('KEY', 'BACKSPACE')
        if ch == '\x03':
            return ('KEY', 'QUIT')
        if ch.isprintable():
            return ('KEY', ch if teks else ch.lower())

def baca_input_event(timeout=None, teks=False):
    if os.name == 'nt':
        if _tui_aktif and _tui_in_mode is not None:
            try:
                _kernel32.SetConsoleMode(_hIn, _tui_in_mode)
            except Exception:
                pass
        batas = None if timeout is None else time.monotonic() + timeout
        while True:
            hasil = _baca_windows_siap(teks)
            if hasil is not None:
                return hasil
            if batas is not None and time.monotonic() >= batas:
                return ('TIMEOUT', None)
            time.sleep(0.01)
    return _baca_unix(timeout, teks)

def layar_sentuh():
    if os.environ.get("CATUR_CLI_TOUCH", "").strip().lower() in (
            "1", "true", "ya", "on"):
        return True
    if os.environ.get("TERMUX_VERSION"):
        return True
    if "com.termux" in os.environ.get("PREFIX", ""):
        return True
    return bool(os.environ.get("ANDROID_ROOT") or os.environ.get("ANDROID_DATA"))

def fg(c):
    return f"\033[38;2;{c[0]};{c[1]};{c[2]}m"

def bg(c):
    return f"\033[48;2;{c[0]};{c[1]};{c[2]}m"

def campur(a, b, t):
    return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))

BOLD = "\033[1m"

NOBOLD = "\033[22m"

VS15 = "\uFE0E"

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

APP_BG       = (11, 12, 15)

PANEL_BG     = (19, 21, 27)

PANEL_BG2    = (31, 35, 46)

PANEL_BORDER = (48, 56, 74)

TEKS         = (236, 240, 247)

TEKS_REDUP   = (138, 146, 162)

AKSEN        = (66, 165, 255)

AKSEN_TERANG = (146, 210, 255)

AKSEN_GELAP  = (38, 118, 214)

EMAS         = (250, 190, 60)

HIJAU        = (120, 220, 140)

RESET        = "\033[0m" + bg(APP_BG)

PUTIH_FG = (255, 255, 255)

HITAM_FG = (6, 6, 6)

TRACK_BAR = (58, 64, 80)

PANAH_WARNA = (159, 199, 91)

PANAH_SOROT = (60, 190, 170)

TEMA = [
    {"nama": "Slate", "terang": (118, 142, 158), "gelap": (80, 100, 118)},
    {"nama": "Kayu",  "terang": (158, 122, 90),  "gelap": (124, 87, 60)},
    {"nama": "Hijau", "terang": (118, 146, 82),  "gelap": (76, 104, 60)},
]

SEL_BG    = (160, 125, 30)

SERANG_BG = (184, 78, 52)

SKAK_BG   = (200, 50, 90)

JEJAK_MIX = ((150, 135, 30), 0.5)

TARGET_MIX = ((50, 170, 110), 0.5)

KURSOR_FG = (255, 255, 255)

GLYPH_PUTIH = {'k': '♔', 'q': '♕', 'r': '♖', 'b': '♗', 'n': '♘', 'p': '♙'}

GLYPH_HITAM = {'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♙'}

NAMA_IKON = ["Blok"]

PENGATURAN = {'tema': 0, 'ikon': 0, 'bahasa': 'en'}

STATUS_STYLE = {
    'info': ((31, 35, 46),  (228, 234, 244), '●'),
    'bot':  ((28, 78, 150), (255, 255, 255), '◆'),
    'warn': ((126, 88, 16), (255, 255, 255), '▲'),
    'bad':  ((136, 42, 42), (255, 255, 255), '■'),
    'ok':   ((28, 104, 64), (255, 255, 255), '★'),
}

def _rakit(n, **separuh):
    hasil = {k: [baris + baris[::-1] for baris in v] for k, v in separuh.items()}
    hasil['n'] = n
    return hasil

BIDAK_PIKSEL = [
    _rakit(
        p=["...........", "...........", "........###", "......#####",
           "......#####", "........###", "......#####", "........###",
           ".......####", "......#####", "...########", "...########"],
        r=["...........", "..###..####", "..###..####", "..#########",
           "...########", ".....######", ".....######", ".....######",
           ".....######", "....#######", "..#########", ".##########"],
        b=["..........#", ".........##", ".......####", "......####.",
           ".....#####.", "......#####", "........###", "......#####",
           "........###", ".......####", "..#########", ".##########"],
        q=["##...##...#", "##...##...#", "###..##..##", ".##.####.##",
           ".##########", "..#########", "....#######", ".....######",
           ".....######", "....#######", "..#########", ".##########"],
        k=[".........##", ".......####", ".........##", "..#####..##",
           ".#######.##", ".##########", "..#########", "....#######",
           ".....######", "....#######", "..#########", ".##########"],
        n=["..........##..##......", "........##########....",
           "......##############..", "....####..###########.",
           "..###################.", ".####################.",
           ".######...###########.", "..###....###########..",
           "........###########...", "......############....",
           "....###############...", "..##################.."]),
    _rakit(
        p=[".........", "......###", ".....####", ".....####", "......###",
           "....#####", "......###", ".....####", "..#######", "..#######"],
        r=[".........", ".###..###", ".###..###", ".########", "...######",
           "....#####", "....#####", "...######", ".########", ".########"],
        b=["........#", "......###", ".....###.", "....####.", ".....####",
           "......###", "....#####", "......###", "..#######", ".########"],
        q=["##..##..#", "##..##..#", "###.##.##", ".########", "..#######",
           "...######", "....#####", "...######", ".########", ".########"],
        k=[".......##", ".....####", ".......##", "..####.##", ".########",
           ".########", "...######", "....#####", "..#######", ".########"],
        n=["........##.##.....", "......########....",
           "....############..", "..####..#########.",
           ".################.", ".#####..#########.",
           "..##...#########..", "......########....",
           "....###########...", "..##############.."]),
    _rakit(
        p=[".......", "....###", "....###", ".....##",
           "...####", ".....##", "....###", "..#####"],
        r=[".##..##", ".##..##", ".######", "...####",
           "...####", "...####", "..#####", ".######"],
        b=["......#", "....###", "...###.", "...####",
           ".....##", "...####", "..#####", ".######"],
        q=["#..#..#", "#..#..#", "##.##.#", ".######",
           "..#####", "...####", "..#####", ".######"],
        k=["......#", "....###", "......#", ".###..#",
           ".######", "..#####", "...####", ".######"],
        n=[".....##.##....", "....########..",
           "...#..#######.", ".############.",
           "###..########.", "....########..",
           "...########...", ".###########.."]),
    _rakit(
        p=[".....", "...##", "..###", "...##", "..###", ".####"],
        r=["##.##", "#####", "..###", "..###", ".####", "#####"],
        b=["....#", "..##.", "..###", "...##", "..###", "#####"],
        q=["#.#.#", "#####", ".####", "..###", ".####", "#####"],
        k=["....#", "..###", "....#", "#####", "..###", "#####"],
        n=["...##.#...", "..######..", "##.######.",
           "#########.", "...#####..", ".########."]),
    _rakit(
        p=[".....", "...##", "....#", "..###"],
        r=["##.##", "..###", "..###", ".####"],
        b=["....#", "...#.", "...##", "..###"],
        q=["#.#.#", "#####", "..###", ".####"],
        k=["....#", "..###", "....#", ".####"],
        n=["...##.#...", ".########.", "##..#####.", "...######."]),
    _rakit(
        p=["....", "..##", "...#", ".###"],
        r=["##.#", ".###", ".###", ".###"],
        b=["...#", "..#.", "..##", ".###"],
        q=["#.#.", "####", "..##", "####"],
        k=["...#", ".###", "...#", ".###"],
        n=["..##.#..", ".######.", "##.####.", "..#####."]),
    _rakit(
        p=["...", "..#", ".##"],
        r=["##.", "###", ".##"],
        b=["..#", ".#.", ".##"],
        q=["#.#", ".##", "###"],
        k=["..#", "###", ".##"],
        n=[".##...", "####..", ".####."]),
]

KUADRAN = " ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"

TITIK_KECIL = ["####", "####"]

TITIK_BESAR = ["..####..", "########", "########", "..####.."]

def lebar_glyph(g):
    for ch in g:
        if ch == VS15:
            continue
        return 2 if unicodedata.east_asian_width(ch) in ('W', 'F') else 1
    return 0

def tema_aktif():
    return TEMA[PENGATURAN['tema']]

def nama_tema():
    nama = tema_aktif()['nama']
    return tr({'Kayu': 'Wood', 'Hijau': 'Green'}.get(nama, nama), nama)

def kode_bahasa():
    kode = 'id' if bahasa_aktif() == 'id' else 'en'
    PENGATURAN['bahasa'] = kode
    return kode

def simpan_bahasa(kode):
    kode = atur_bahasa(kode)
    PENGATURAN['bahasa'] = kode
    try:
        from .config import simpan_konfig
        simpan_konfig(bahasa=kode)
    except Exception:
        pass
    return kode

def panjang_terlihat(s):
    bersih = ANSI_RE.sub("", s).replace(VS15, "")
    return sum(2 if unicodedata.east_asian_width(ch) in ('W', 'F') else 1
               for ch in bersih)

def isi_ke(s, lebar):
    return s + " " * max(0, lebar - panjang_terlihat(s))

def potong(teks, lebar):
    return teks if len(teks) <= lebar else teks[:max(0, lebar - 1)] + "…"

def potong_ansi(teks, lebar):
    if panjang_terlihat(teks) <= lebar:
        return teks
    if lebar <= 1:
        return "…"
    hasil = []
    lebar_sekarang = 0
    i = 0
    while i < len(teks) and lebar_sekarang < lebar - 1:
        if teks[i] == '\x1b':
            cocok = ANSI_RE.match(teks, i)
            if cocok:
                hasil.append(cocok.group(0))
                i = cocok.end()
                continue
            i += 1
            continue
        ch = teks[i]
        if ch == VS15:
            hasil.append(ch)
            i += 1
            continue
        w = 2 if unicodedata.east_asian_width(ch) in ('W', 'F') else 1
        if lebar_sekarang + w > lebar - 1:
            break
        hasil.append(ch)
        lebar_sekarang += w
        i += 1
    hasil.append("…" + RESET)
    return "".join(hasil)

def bungkus_teks(teks, lebar):
    lebar = max(8, int(lebar))
    hasil = []
    for paragraf in str(teks).splitlines() or [""]:
        kata = paragraf.split()
        if not kata:
            hasil.append("")
            continue
        baris = ""
        for k in kata:
            if len(k) > lebar:
                if baris:
                    hasil.append(baris)
                    baris = ""
                while len(k) > lebar:
                    hasil.append(k[:lebar])
                    k = k[lebar:]
                baris = k
            elif not baris:
                baris = k
            elif len(baris) + 1 + len(k) <= lebar:
                baris += " " + k
            else:
                hasil.append(baris)
                baris = k
        if baris:
            hasil.append(baris)
    return hasil or [""]

def lebar_ui(maks=66, minimum=24):
    kol, _ = shutil.get_terminal_size((100, 35))
    return max(minimum, min(maks, kol - 6))

def papan_terbalik(sesi):
    return getattr(sesi, 'warna_kamu', 'putih') == 'hitam'

def ke_tampilan(sesi, r, c):
    return (7 - r, 7 - c) if papan_terbalik(sesi) else (r, c)

def ke_papan(sesi, r_t, c_t):
    return (7 - r_t, 7 - c_t) if papan_terbalik(sesi) else (r_t, c_t)

def glyph(b):
    tabel = GLYPH_PUTIH if b.isupper() else GLYPH_HITAM
    return tabel[b.lower()]

def terang(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

def teks_kontras(c):
    return (10, 14, 22) if terang(c) > 140 else (244, 247, 252)

def isi_panel(s, lebar, warna=PANEL_BG):
    if panjang_terlihat(s) > lebar:
        s = potong_ansi(s, lebar)

    s = s.replace(RESET, RESET + bg(warna))
    pad = " " * max(0, lebar - panjang_terlihat(s))
    return f"{bg(warna)}{fg(TEKS)}{s}{pad}{RESET}"

def tempel_pola(pola, cw, ch):
    ph, pw = 2 * ch, 2 * cw
    m = [[0] * pw for _ in range(ph)]
    oy = (ph - len(pola) + 1) // 2
    ox = (pw - len(pola[0])) // 2
    for y, baris in enumerate(pola):
        for x, c in enumerate(baris):
            if c == '#':
                m[oy + y][ox + x] = 1
    return m

def pola_bidak(jenis, cw, ch):
    if ch < 2:
        return None
    sisa = 2 if ch >= 3 else 1
    for kumpulan in BIDAK_PIKSEL:
        pola = kumpulan[jenis]
        if len(pola[0]) <= 2 * cw - 2 and len(pola) <= 2 * ch - sisa:
            return pola
    return None

def _campur_panah(dasar, kena, kuat):
    return campur(dasar, PANAH_WARNA, min(1.0, kena * 1.25) * kuat)

def baris_sel(b, warna_bg, titik, kursor, cw, ch, panah=None, lencana=None,
              asal=(0, 0)):
    if kursor:
        warna_bg = campur(warna_bg, (255, 255, 255), 0.22)
    isi = [[" "] * cw for _ in range(ch)]
    bentuk = [[0] * cw for _ in range(ch)]
    warna = [[None] * cw for _ in range(ch)]
    warna_bidak = PUTIH_FG
    pola = None
    simbol = None
    if b != '.':
        warna_bidak = PUTIH_FG if b.isupper() else HITAM_FG
        pola = pola_bidak(b.lower(), cw, ch)
        simbol = glyph(b)
    elif titik:
        if cw >= 8 and ch >= 4:
            pola = TITIK_BESAR
        elif cw >= 4 and ch >= 2:
            pola = TITIK_KECIL
        simbol = "●"

    if pola:
        m = tempel_pola(pola, cw, ch)
        for sub in range(ch):
            atas, bawah = m[2 * sub], m[2 * sub + 1]
            for x in range(cw):
                nilai = (atas[2 * x] + 2 * atas[2 * x + 1]
                         + 4 * bawah[2 * x] + 8 * bawah[2 * x + 1])
                bentuk[sub][x] = nilai
                isi[sub][x] = KUADRAN[nilai]
    elif simbol:
        g = lebar_glyph(simbol)
        kiri = max(0, (cw - g) // 2)
        isi[ch // 2][kiri] = simbol
        if g == 2 and kiri + 1 < cw:
            isi[ch // 2][kiri + 1] = ""

    if kursor:
        if ch == 1:
            sudut = [(0, 0, "["), (0, cw - 1, "]")]
        else:
            sudut = [(0, 0, "┌"), (0, cw - 1, "┐"), (ch - 1, 0, "└"), (ch - 1, cw - 1, "┘")]
        for r_, x_, c_ in sudut:
            if isi[r_][x_] == " ":
                isi[r_][x_] = c_
                warna[r_][x_] = KURSOR_FG

    hasil = []
    for sub in range(ch):
        s = f"{bg(warna_bg)}{BOLD}"
        sekarang = None
        latar = warna_bg
        for x in range(cw):
            huruf = isi[sub][x]
            w = warna[sub][x] or warna_bidak
            latar_sel = warna_bg
            if panah:
                kena_atas, kena_bawah = panah[2 * sub][x], panah[2 * sub + 1][x]
                if kena_atas or kena_bawah:
                    nilai = bentuk[sub][x]
                    if nilai not in (0, 15):
                        rata = (kena_atas + kena_bawah) / 2
                        w = _campur_panah(warna_bidak, rata, 0.7)
                        latar_sel = _campur_panah(warna_bg, rata, 0.9)
                    elif huruf in (" ", "█"):
                        dasar, kuat = (warna_bidak, 0.7) if nilai else (warna_bg, 0.9)
                        w = _campur_panah(dasar, kena_atas, kuat)
                        latar_sel = _campur_panah(dasar, kena_bawah, kuat)
                        huruf = " " if w == latar_sel else "▀"
                        if huruf == " ":
                            w = sekarang or warna_bidak
                    else:
                        latar_sel = campur(warna_bg, PANAH_WARNA,
                                           (kena_atas + kena_bawah) * 0.3)
            if lencana:
                tanda = lencana.get((asal[0] + sub, asal[1] + x))
                if tanda:
                    huruf, w, latar_tanda = tanda
                    latar_sel = latar_tanda or warna_bg
            if latar_sel != latar:
                s += bg(latar_sel)
                latar = latar_sel
            if w != sekarang:
                s += fg(w)
                sekarang = w
            s += huruf
        hasil.append(s + RESET)
    return hasil

IKON_KECIL = {
    'brilliant': '‼\ufe0e', 'great': '!', 'best': '★', 'excellent': '+',
    'good': '✓', 'book': 'B', 'inaccuracy': '⁈', 'mistake': '?', 'blunder': '⁇',
}
IKON_BESAR = {
    'brilliant':  '.##..##./.##..##./......../.##..##.',
    'great':      '...##.../...##.../......../...##...',
    'best':       '...##.../########/..####../.##..##.',
    'excellent':  '......../...##.../.######./...##...',
    'good':       '......../.....###/##.###../.####...',
    'book':       '..###.../..#.#.../..#..#../..####..',
    'inaccuracy': '###..##./.##..##./......../.#...##.',
    'mistake':    '..####../....##../......../...##...',
    'blunder':    '###..###/.##...##/......../.#....#.',
}

OKTAN = (" \U0001cea8\U0001ceab\U0001fb82\U0001cd00\U00002598\U0001cd01\U0001cd02\U0001cd03\U0001cd04\U0000259d\U0001cd05\U0001cd06\U0001cd07\U0001cd08\U00002580\U0001cd09\U0001cd0a\U0001cd0b\U0001cd0c\U0001fbe6\U0001cd0d\U0001cd0e\U0001cd0f\U0001cd10\U0001cd11\U0001cd12\U0001cd13\U0001cd14\U0001cd15\U0001cd16\U0001cd17\U0001cd18\U0001cd19\U0001cd1a\U0001cd1b\U0001cd1c\U0001cd1d\U0001cd1e\U0001cd1f\U0001fbe7\U0001cd20\U0001cd21\U0001cd22\U0001cd23\U0001cd24\U0001cd25\U0001cd26\U0001cd27\U0001cd28\U0001cd29\U0001cd2a\U0001cd2b\U0001cd2c\U0001cd2d\U0001cd2e\U0001cd2f\U0001cd30\U0001cd31\U0001cd32\U0001cd33\U0001cd34\U0001cd35\U0001fb85\U0001cea3\U0001cd36\U0001cd37\U0001cd38\U0001cd39\U0001cd3a\U0001cd3b\U0001cd3c\U0001cd3d\U0001cd3e\U0001cd3f\U0001cd40\U0001cd41\U0001cd42\U0001cd43\U0001cd44\U00002596\U0001cd45\U0001cd46\U0001cd47\U0001cd48\U0000258c\U0001cd49\U0001cd4a\U0001cd4b\U0001cd4c\U0000259e\U0001cd4d\U0001cd4e\U0001cd4f\U0001cd50\U0000259b\U0001cd51\U0001cd52\U0001cd53\U0001cd54\U0001cd55\U0001cd56\U0001cd57\U0001cd58\U0001cd59\U0001cd5a\U0001cd5b\U0001cd5c\U0001cd5d\U0001cd5e\U0001cd5f\U0001cd60\U0001cd61\U0001cd62\U0001cd63\U0001cd64\U0001cd65\U0001cd66\U0001cd67\U0001cd68\U0001cd69\U0001cd6a\U0001cd6b\U0001cd6c\U0001cd6d\U0001cd6e\U0001cd6f\U0001cd70\U0001cea0\U0001cd71\U0001cd72\U0001cd73\U0001cd74\U0001cd75\U0001cd76\U0001cd77\U0001cd78\U0001cd79\U0001cd7a\U0001cd7b\U0001cd7c\U0001cd7d\U0001cd7e\U0001cd7f\U0001cd80\U0001cd81\U0001cd82\U0001cd83\U0001cd84\U0001cd85\U0001cd86\U0001cd87\U0001cd88\U0001cd89\U0001cd8a\U0001cd8b\U0001cd8c\U0001cd8d\U0001cd8e\U0001cd8f\U00002597\U0001cd90\U0001cd91\U0001cd92\U0001cd93\U0000259a\U0001cd94\U0001cd95\U0001cd96\U0001cd97\U00002590\U0001cd98\U0001cd99\U0001cd9a\U0001cd9b\U0000259c\U0001cd9c\U0001cd9d\U0001cd9e\U0001cd9f\U0001cda0\U0001cda1\U0001cda2\U0001cda3\U0001cda4\U0001cda5\U0001cda6\U0001cda7\U0001cda8\U0001cda9\U0001cdaa\U0001cdab\U00002582\U0001cdac\U0001cdad\U0001cdae\U0001cdaf\U0001cdb0\U0001cdb1\U0001cdb2\U0001cdb3\U0001cdb4\U0001cdb5\U0001cdb6\U0001cdb7\U0001cdb8\U0001cdb9\U0001cdba\U0001cdbb\U0001cdbc\U0001cdbd\U0001cdbe\U0001cdbf\U0001cdc0\U0001cdc1\U0001cdc2\U0001cdc3\U0001cdc4\U0001cdc5\U0001cdc6\U0001cdc7\U0001cdc8\U0001cdc9\U0001cdca\U0001cdcb\U0001cdcc\U0001cdcd\U0001cdce\U0001cdcf\U0001cdd0\U0001cdd1\U0001cdd2\U0001cdd3\U0001cdd4\U0001cdd5\U0001cdd6\U0001cdd7\U0001cdd8\U0001cdd9\U0001cdda\U00002584\U0001cddb\U0001cddc\U0001cddd\U0001cdde\U00002599\U0001cddf\U0001cde0\U0001cde1\U0001cde2\U0000259f\U0001cde3\U00002586\U0001cde4\U0001cde5\U00002588")

IKON_HALUS = {
    'brilliant':  '##..##/##..##/##..##/....../##..##/##..##',
    'great':      '..##../..##../..##../....../..##../..##..',
    'best':       '..##../..##../######/.####./.####./##..##',
    'excellent':  '..##../..##../######/######/..##../..##..',
    'good':       '....../.....#/....##/#..##./####../.##...',
    'book':       '####../##.##./####../##.##./##.##./####..',
    'inaccuracy': '###..##./..#..##./.##..##./.#...##./......../.#...##.',
    'mistake':    '.####./##..##/...##./..##../....../..##..',
    'blunder':    '###..###/..#....#/.##...##/.#....#./......../.#....#.',
}

def ikon_halus_didukung():
    pilihan = os.environ.get('CATUR_IKON', '')
    if pilihan:
        return pilihan == 'halus'
    return 'WT_SESSION' in os.environ

def _gambar_piksel(pola, tinggi_sel, huruf):
    hasil = []
    for y in range(0, len(pola), tinggi_sel):
        teks = ''
        for x in range(0, 8, 2):
            n = 0
            for j in range(tinggi_sel):
                for i in range(2):
                    if pola[y + j][x + i] == '#':
                        n += 1 << (2 * j + i)
            teks += huruf[n]
        hasil.append(teks)
    return hasil

def ikon_piksel(kode, cw=0, ch=0):
    halus = ikon_halus_didukung()
    if cw >= 6 and ch >= 3:
        if halus:
            baris = IKON_HALUS.get(kode, IKON_HALUS['good']).split('/')
            pola = ['.' * 8] + [b.center(8, '.') for b in baris] + ['.' * 8]
            return _gambar_piksel(pola, 4, OKTAN)
        pola = IKON_BESAR.get(kode, IKON_BESAR['good']).split('/')
        return _gambar_piksel(pola, 2, KUADRAN)
    return [f" {IKON_KECIL.get(kode, IKON_KECIL['good'])} "]

def _peta_lencana(sesi, lencana, cw, ch):
    r, c, kode, warna = lencana
    r_t, c_t = ke_tampilan(sesi, r, c)
    baris = ikon_piksel(kode, cw, ch)
    baris = [[h for h in b if h != VS15] for b in baris]
    lebar, tinggi = len(baris[0]), len(baris)
    x0 = min(8 * cw - lebar, max(0, (c_t + 1) * cw - lebar // 2))
    y0 = min(8 * ch - tinggi, max(0, r_t * ch - tinggi // 2))
    return {(y0 + y, x0 + x): (h, PUTIH_FG, warna)
            for y, deret in enumerate(baris) for x, h in enumerate(deret)}

def baris_huruf(terbalik=False, tata=None):
    L = tata or LAYOUT
    kolom = range(7, -1, -1) if terbalik else range(8)
    isi = "".join(f"{chr(97 + c):^{L.cw}}" for c in kolom)
    return f"  {fg(TEKS_REDUP)}{isi}{RESET}"

def _bentuk_panah(a, b, cw, ch):
    x1, y1 = a[1] + 0.5, a[0] + 0.5
    x2, y2 = b[1] + 0.5, b[0] + 0.5
    titik = [(x1, y1), (x2, y2)]
    dx, dy = abs(b[1] - a[1]), abs(b[0] - a[0])
    if {dx, dy} == {1, 2}:
        titik.insert(1, (x2, y1) if dx == 2 else (x1, y2))

    piksel = min(cw, 2 * ch)
    tebal = max(0.26, 1.5 / piksel) / 2
    sayap = max(0.8, 3.8 / piksel) / 2
    panjang_kepala = max(0.52, 2.6 / piksel)

    bentuk = []
    for i in range(len(titik) - 1):
        (px, py), (qx, qy) = titik[i], titik[i + 1]
        jarak = math.hypot(qx - px, qy - py)
        ux, uy = (qx - px) / jarak, (qy - py) / jarak
        nx, ny = -uy * tebal, ux * tebal
        awal = 0.36 if i == 0 else -tebal
        akhir = jarak - panjang_kepala if i == len(titik) - 2 else jarak + tebal
        if akhir > awal:
            sx, sy = px + ux * awal, py + uy * awal
            tx, ty = px + ux * akhir, py + uy * akhir
            bentuk.append([(sx + nx, sy + ny), (tx + nx, ty + ny),
                           (tx - nx, ty - ny), (sx - nx, sy - ny)])

    pangkal_x, pangkal_y = x2 - ux * panjang_kepala, y2 - uy * panjang_kepala
    bentuk.append([(x2, y2),
                   (pangkal_x - uy * sayap, pangkal_y + ux * sayap),
                   (pangkal_x + uy * sayap, pangkal_y - ux * sayap)])
    return bentuk

def _di_dalam(x, y, poligon):
    tanda = 0
    for i, (ax, ay) in enumerate(poligon):
        bx, by = poligon[i - 1]
        silang = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
        if silang:
            if tanda and (silang > 0) != (tanda > 0):
                return False
            tanda = silang
    return True

def _jalur_panah(sesi, panah, cw, ch):
    r1, c1, r2, c2 = panah[:4]
    a = ke_tampilan(sesi, r1, c1)
    b = ke_tampilan(sesi, r2, c2)
    if a == b:
        return {}
    bentuk = _bentuk_panah(a, b, cw, ch)
    contoh = (1 / 6, 1 / 2, 5 / 6)
    peta = {}
    for r in range(8):
        for c in range(8):
            tutup = [[sum(any(_di_dalam(c + (x + i) / cw, r + (y + j) / (2 * ch), p)
                              for p in bentuk)
                          for i in contoh for j in contoh) / 9
                      for x in range(cw)] for y in range(2 * ch)]
            if any(map(any, tutup)):
                peta[(r, c)] = tutup
    return peta

def bangun_papan(sesi, sembunyi=None, kisi=None, tata=None, panah=None,
                 lencana=None):
    L = tata or LAYOUT
    tema = tema_aktif()
    kotak = engine.papan if kisi is None else kisi
    terbalik = papan_terbalik(sesi)
    peta_panah = _jalur_panah(sesi, panah, L.cw, L.ch) if panah else {}
    ujung_panah = ({tuple(panah[0:2]), tuple(panah[2:4])} if panah else set())
    peta_tanda = _peta_lencana(sesi, lencana, L.cw, L.ch) if lencana else None
    warna_jejak = getattr(sesi, 'warna_jejak', None) or JEJAK_MIX[0]
    out = []
    for r_t in range(8):
        r = 7 - r_t if terbalik else r_t
        sel = []
        for c_t in range(8):
            c = 7 - c_t if terbalik else c_t
            pos = (r, c)
            b = kotak[r][c]
            if sembunyi and (sembunyi == pos or pos in sembunyi):
                b = '.'
            dasar = tema['terang'] if (r + c) % 2 == 0 else tema['gelap']
            valid = pos in sesi.langkah_valid

            if pos == sesi.terpilih:
                warna = SEL_BG
            elif pos in sesi.skak_pos:
                warna = SKAK_BG
            elif valid and b != '.':
                warna = SERANG_BG
            elif valid:
                warna = campur(dasar, TARGET_MIX[0], TARGET_MIX[1])
            elif pos in sesi.jejak:
                warna = campur(dasar, warna_jejak, JEJAK_MIX[1])
            else:
                warna = dasar
            if pos in ujung_panah:
                warna = campur(warna, PANAH_SOROT, 0.5)
            ada_kursor = sesi.pakai_kursor and sesi.kursor == pos
            sel.append(baris_sel(b, warna, valid and b == '.', ada_kursor,
                                 L.cw, L.ch,
                                 peta_panah.get((r_t, c_t)),
                                 peta_tanda, (r_t * L.ch, c_t * L.cw)))
        for sub in range(L.ch):
            if sub == L.ch // 2:
                kiri = f"{fg(TEKS_REDUP)}{8 - r}{RESET} "
            else:
                kiri = "  "
            out.append(kiri + "".join(s[sub] for s in sel))
    return out

def papan_contoh():
    return ([list("rnbqkbnr"), list("pppppppp")]
            + [list("........") for _ in range(4)]
            + [list("PPPPPPPP"), list("RNBQKBNR")])

LAYOUT = None

_cache_layout = {}

TOMBOL_LAYAR = []

_ukuran_terakhir = None

def cek_tombol(x, y):
    for x1, y1, x2, y2, aksi in TOMBOL_LAYAR:
        if x1 <= x <= x2 and y1 <= y <= y2:
            return aksi
    return None

def pilih_sel(lebar_ada, tinggi_ada):
    for cw in range(13, 3, -1):
        for ch in sorted({(cw + 1) // 2, cw // 2}, reverse=True):
            if 8 * cw <= lebar_ada and 8 * ch <= tinggi_ada:
                return cw, ch
    if tinggi_ada >= 8 and lebar_ada >= 24:
        return max(3, min(6, lebar_ada // 8)), 1
    return None

def hitung_layout(baris_tetap=6):
    kol, baris = shutil.get_terminal_size((100, 35))
    kunci = (kol, baris, int(baris_tetap))
    if kunci in _cache_layout:
        return _cache_layout[kunci]
    if kol < 36 or baris < max(15, baris_tetap + 8):
        _cache_layout[kunci] = None
        return None
    tinggi_ada = baris - baris_tetap
    gap, pw_min = 2, 28
    sel_t = pilih_sel(kol - 2, tinggi_ada)
    sel_l = pilih_sel(kol - 4 - gap - pw_min, tinggi_ada) if kol >= 70 else None
    if sel_t is None and sel_l is None:
        return None
    pakai_lebar = (sel_l is not None
                   and (sel_t is None or sel_l[0] * sel_l[1] >= sel_t[0] * sel_t[1]))
    if pakai_lebar:
        cw, ch = sel_l
        bw = 2 + 8 * cw
        pw = min(56, kol - 2 - bw - gap)
        total = bw + gap + pw
        x0 = (kol - total) // 2 + 1
        hasil = SimpleNamespace(nama='lebar', cw=cw, ch=ch, x0=x0, bw=bw, bx=x0 + 2,
                               by=3, px=x0 + bw + gap, pw=pw, gap=gap)
        _cache_layout[kunci] = hasil
        if len(_cache_layout) > 128:
            _cache_layout.clear()
        return hasil
    cw, ch = sel_t
    bw = 2 + 8 * cw
    x0 = (kol - bw) // 2 + 1
    hasil = SimpleNamespace(nama='tegak', cw=cw, ch=ch, x0=x0, bw=bw, bx=x0 + 2,
                           by=3, px=0, pw=0, gap=0)
    _cache_layout[kunci] = hasil
    if len(_cache_layout) > 128:
        _cache_layout.clear()
    return hasil

def tulis_frame(lines, overlay=None):
    global _ukuran_terakhir
    kol, baris = shutil.get_terminal_size((100, 35))
    buf = []
    if _ukuran_terakhir != (kol, baris):
        buf.append(bg(APP_BG) + "\033[2J")
        _ukuran_terakhir = (kol, baris)
    for i, ln in enumerate(lines[:baris], 1):
        sisa = "\033[K" if panjang_terlihat(ln) < kol else ""
        buf.append(f"\033[{i};1H{bg(APP_BG)}{ln}{RESET}{sisa}")
    if len(lines) < baris:
        buf.append(f"\033[{len(lines) + 1};1H\033[J")
    for (y, x, teks) in (overlay or []):
        buf.append(f"\033[{y};{x}H{teks}{RESET}")
    sys.stdout.write("".join(buf))
    sys.stdout.flush()

def _susun_tombol(kunci, lebar):
    baris, kini, lebar_kini = [], [], 0
    for item in kunci:
        w = panjang_terlihat(f" {item[0]} ")
        tambahan = w + (1 if kini else 0)
        if kini and lebar_kini + tambahan > lebar:
            baris.append(kini)
            kini, lebar_kini = [], 0
            tambahan = w
        kini.append(item)
        lebar_kini += tambahan
    if kini:
        baris.append(kini)
    return baris

def terjemahkan_input(tipe, nilai):
    if tipe == 'MOUSE':
        aksi = cek_tombol(*nilai)
        if isinstance(aksi, str) and aksi.startswith('tombol:'):
            tipe, nilai = 'KEY', aksi[7:]
    if tipe == 'KEY' and nilai == '?':
        tampilkan_pintasan()
        return 'RESIZE', None
    return tipe, nilai

def minta_teks(judul, petunjuk, panjang_maks=200, nilai_awal='',
               hanya_angka=False, validasi=None, boleh_kosong=False):
    global TOMBOL_LAYAR
    try:
        return _minta_teks_inti(judul, petunjuk, panjang_maks, nilai_awal,
                                hanya_angka, validasi, boleh_kosong)
    finally:
        TOMBOL_LAYAR = []

def _minta_teks_inti(judul, petunjuk, panjang_maks=200, nilai_awal='',
                     hanya_angka=False, validasi=None, boleh_kosong=False):
    global TOMBOL_LAYAR
    teks = str(nilai_awal or '')
    pesan = ""
    while True:
        TOMBOL_LAYAR = []
        kol, baris_layar = shutil.get_terminal_size((100, 35))
        W = max(22, min(68, kol - 4))
        lines = [
            "",
            f"  {BOLD}{fg(AKSEN)}●{NOBOLD} {BOLD}{fg(TEKS)}CaturCLI{NOBOLD}{RESET} {fg(TEKS_REDUP)}· {judul}{RESET}",
        ]
        baris_petunjuk = bungkus_teks(petunjuk, W)
        if baris_layar <= 18:
            baris_petunjuk = baris_petunjuk[:1]
        for b in baris_petunjuk:
            lines.append(f"  {fg(TEKS)}{b}{RESET}")
        lines += [
            f"  {fg(PANEL_BORDER)}{'─' * W}{RESET}",
        ]
        tampil = teks
        maks_tampil = max(8, W - 4)
        if len(tampil) > maks_tampil:
            tampil = "…" + tampil[-maks_tampil:]
        lines.append(f"  {BOLD}{fg(TEKS)}> {tampil}█{RESET}")
        lines.append(f"  {fg(PANEL_BORDER)}{'─' * W}{RESET}")
        if pesan:
            lines.append(f"  {fg((255, 120, 120))}{potong(pesan, W)}{RESET}")
        else:
            info = (tr("Type digits · Enter to save · Esc to cancel",
                       "Ketik angka · Enter simpan · Esc batal") if hanya_angka
                    else tr("Type text · Enter to save · Esc to cancel",
                            "Ketik teks · Enter simpan · Esc batal"))
            lines.append(f"  {fg(TEKS_REDUP)}{potong(info, W)}{RESET}")
        tulis_frame(lines[:max(6, baris_layar)])

        tipe, nilai = baca_input_event(teks=True)
        if tipe == 'RESIZE' or tipe != 'KEY':
            continue
        if nilai == 'QUIT':
            raise KeyboardInterrupt
        if nilai == 'ESC':
            return None
        if nilai == 'ENTER':
            hasil = teks.strip()
            if not hasil and boleh_kosong:
                return ''
            if not hasil:
                pesan = tr("Text cannot be empty.", "Teks tidak boleh kosong.")
                continue
            if validasi is not None:
                galat = validasi(hasil)
                if galat:
                    pesan = galat
                    continue
            return hasil
        if nilai == 'BACKSPACE':
            teks = teks[:-1]
            pesan = ""
            continue
        if isinstance(nilai, str) and len(nilai) == 1 and nilai.isprintable():
            if hanya_angka and not nilai.isdigit():
                pesan = tr("Only digits are allowed.", "Hanya angka yang diperbolehkan.")
                continue
            if len(teks) >= panjang_maks:
                pesan = tr(f"Maximum {panjang_maks} characters.",
                           f"Maksimal {panjang_maks} karakter.")
                continue
            teks += nilai
            pesan = ""

ARAH = {'UP': (-1, 0), 'DOWN': (1, 0), 'LEFT': (0, -1), 'RIGHT': (0, 1)}

def _baris_tombol(daftar, x0, y):
    bagian = []
    x = x0
    for teks, aksi, warna_bg in daftar:
        chip = f"{bg(warna_bg)}{BOLD}{fg(teks_kontras(warna_bg))} {teks} {NOBOLD}{RESET}"
        bagian.append(chip)
        lebar = panjang_terlihat(chip)
        TOMBOL_LAYAR.append((x, y, x + lebar - 1, y, aksi))
        x += lebar + 1
    return " ".join(bagian)

def _layar_analisis():
    global TOMBOL_LAYAR
    mesin = tr("built-in Python engine", "mesin Python bawaan")
    TOMBOL_LAYAR = []
    tulis_frame(layar_kartu([
        f"{BOLD}{fg(EMAS)}{tr('Analyzing game...', 'Menganalisis permainan...')}{RESET}",
        "",
        f"{fg(TEKS)}{tr('Rating every move like a top chess app.', 'Menilai setiap langkah seperti aplikasi catur besar.')}{RESET}",
        f"{fg(TEKS_REDUP)}{tr('Engine', 'Mesin')}: {mesin}. {tr('Please wait a moment.', 'Mohon tunggu sebentar.')}{RESET}",
    ], tr("Review", "Ulasan")))

def bangun_header_dasar(kol, judul=""):
    kiri = f" {BOLD}{fg(AKSEN)}●{NOBOLD}{RESET} {BOLD}{fg(TEKS)}CaturCLI{NOBOLD}{RESET}"
    if judul:
        kiri += f"  {fg(TEKS_REDUP)}{judul}{RESET}"
    return isi_panel(kiri, kol, PANEL_BG)

def lebar_kartu(lebar_maks=62):
    kol, _ = shutil.get_terminal_size((100, 35))
    W = max(26, min(lebar_maks, kol - 2))
    return W, (kol - W) // 2 + 1

def layar_kartu(konten, judul="", lebar_maks=62):
    kol, _ = shutil.get_terminal_size((100, 35))
    W, x0 = lebar_kartu(lebar_maks)
    pad = " " * (x0 - 1)
    lines = [bangun_header_dasar(kol, judul), "", pad + isi_panel("", W)]
    for k in konten:
        lines.append(pad + isi_panel("  " + k, W))
    lines.append(pad + isi_panel("", W))
    return lines

def pesan_sementara(judul, isi, tipe='warn'):
    global TOMBOL_LAYAR
    warna = {'warn': EMAS, 'bad': (255, 120, 120), 'ok': HIJAU,
             'info': AKSEN}.get(tipe, EMAS)
    W, x0 = lebar_kartu(62)
    konten = [f"{BOLD}{fg(warna)}{judul}{RESET}", ""]
    for b in bungkus_teks(isi, W - 4):
        konten.append(f"{fg(TEKS)}{b}{RESET}")
    konten += ["", f"{fg(TEKS_REDUP)}{tr('Tap the screen or press any key to go back', 'Ketuk layar atau tekan tombol apa saja untuk kembali')}{RESET}"]
    TOMBOL_LAYAR = []
    tulis_frame(layar_kartu(konten, tr("Info", "Info")))
    baca_input_event()

def pilih_opsi(judul, ket, opsi, aktif=0, petunjuk=""):
    global TOMBOL_LAYAR
    while True:
        TOMBOL_LAYAR = []
        kol, baris = shutil.get_terminal_size((100, 35))
        W, x0 = lebar_kartu(64)
        pad = " " * (x0 - 1)
        n = len(opsi)
        bebas = baris - 9
        ih = 3 if bebas >= 3 * n else (2 if bebas >= 2 * n else 1)
        lines = [bangun_header_dasar(kol, judul), "",
                 pad + isi_panel(f"  {BOLD}{fg(TEKS)}{judul}{NOBOLD}", W),
                 pad + isi_panel(f"  {fg(TEKS_REDUP)}{potong(ket, W - 4)}{RESET}", W),
                 ""]
        kotak = []
        for i, (_, label, kt) in enumerate(opsi):
            pilih = (i == aktif)
            latar = PANEL_BG2 if pilih else PANEL_BG
            tanda = f"{BOLD}{fg(AKSEN)}▌{NOBOLD}" if pilih else " "
            warna_label = AKSEN if pilih else TEKS
            r1 = f"{tanda} {fg(TEKS_REDUP)}{i + 1}{RESET}  {BOLD}{fg(warna_label)}{label}{NOBOLD}{RESET}"
            if ih == 1:
                r1 += f"  {fg(TEKS_REDUP)}{potong(kt, max(0, W - 12 - len(label)))}{RESET}"
            rows = [r1, f"     {fg(TEKS_REDUP)}{potong(kt, W - 7)}{RESET}", ""][:ih]
            y1 = len(lines) + 1
            for rr in rows:
                lines.append(pad + isi_panel(rr, W, latar))
            kotak.append((x0, x0 + W - 1, y1, len(lines), i))
        lines.append("")
        y = len(lines) + 1
        lines.append(pad + _baris_tombol([(tr("BACK", "KEMBALI"), 'kembali', PANEL_BG2)], x0, y))
        baku = tr('Tap an option, or use ↑↓ + Enter / a number. Esc to go back.',
                  'Ketuk pilihan, atau ↑↓ + Enter / angka. Esc kembali.')
        pendek = tr('↑↓ choose · Enter pick · Esc back',
                    '↑↓ pilih · Enter pilih · Esc kembali')
        hint = petunjuk or (pendek if W < 56 else baku)
        lines.append(pad + f"{fg(TEKS_REDUP)}{potong(hint, W)}{RESET}")
        tulis_frame(lines)
        tipe, nilai = baca_input_event()

        if tipe == 'KEY':
            if nilai in ('UP', 'w'):
                aktif = (aktif - 1) % n
            elif nilai in ('DOWN', 's'):
                aktif = (aktif + 1) % n
            elif nilai == 'ENTER':
                return opsi[aktif][0]
            elif nilai.isdigit() and 1 <= int(nilai) <= n:
                return opsi[int(nilai) - 1][0]
            elif nilai == 'ESC':
                return None
            elif nilai == 'QUIT':
                raise KeyboardInterrupt
        elif tipe == 'MOUSE':
            mx, my = nilai
            if cek_tombol(mx, my) == 'kembali':
                return None
            for xa, xb, ya, yb, i in kotak:
                if xa <= mx <= xb and ya <= my <= yb:
                    return opsi[i][0]

def pilih_warna():
    return pilih_opsi(
        tr("Piece Color", "Warna Bidak"),
        tr("Choose the side you want to play.", "Pilih sisi yang ingin kamu mainkan."), [
        ('putih', tr("WHITE", "PUTIH"),
         tr("You move first — white pieces are at the bottom",
            "Kamu melangkah dulu — bidak putih di bawah")),
        ('hitam', tr("BLACK", "HITAM"),
         tr("Opponent moves first — the board is flipped",
            "Lawan melangkah dulu — papan diputar")),
        ('acak', tr("RANDOM", "ACAK"),
         tr("Fair and random — white or black is chosen for you",
            "Adil & acak — putih atau hitam dipilih untukmu")),
    ])

def pilih_waktu_room():
    return pilih_opsi(
        tr("Online Time Control", "Waktu Online"),
        tr("The clock only runs on your turn.", "Jam hanya berjalan saat giliranmu."), [
        (3, tr("3 MINUTES", "3 MENIT"),
         tr("Blitz — fast and tense", "Blitz — cepat dan menegangkan")),
        (5, tr("5 MINUTES", "5 MENIT"),
         tr("Balanced — the most popular choice", "Seimbang — pilihan paling umum")),
        (10, tr("10 MINUTES", "10 MENIT"),
         tr("Classical — plenty of time to think", "Klasik — cukup waktu untuk berpikir")),
    ], aktif=1)

def pilih_bahasa():
    hasil = pilih_opsi(
        tr("Language", "Bahasa"),
        tr("Choose the display language for the app.",
           "Pilih bahasa tampilan aplikasi."), [
        ('en', "English",
         tr("Default language", "Bahasa bawaan")),
        ('id', "Bahasa Indonesia",
         tr("Indonesian language", "Bahasa Indonesia")),
    ], aktif=0 if kode_bahasa() == 'en' else 1)
    if hasil:
        simpan_bahasa(hasil)
    return hasil

def tengah(s, lebar):
    sisa = max(0, lebar - panjang_terlihat(s))
    kiri = sisa // 2
    return " " * kiri + s + " " * (sisa - kiri)

def halaman_pintasan():
    return [
        (tr("Gameplay", "Permainan"), [
            (tr("Click / Enter", "Klik / Enter"), tr("select a piece, then a destination square", "pilih bidak lalu kotak tujuan")),
            ("← ↑ ↓ →", tr("move the board cursor", "gerak kursor papan")),
            ("U", tr("undo (vs bot / coach)", "undo (lawan bot / pelatih)")),
            ("R", tr("restart · review after the game", "ulang · ulasan setelah selesai")),
            ("N", tr("play again (after the game)", "main lagi (setelah selesai)")),
            ("C", tr("ask the coach for an opinion (coach mode)", "tanya pendapat pelatih (mode pelatih)")),
            ("L", tr("change language", "ganti bahasa")),
            ("M / Q", tr("back to menu / quit", "kembali ke menu / keluar")),
        ]),
        (tr("Menu", "Menu"), [
            ("↑ ↓ / W S", tr("choose a mode", "pilih mode")),
            ("Enter", tr("start (or press Start)", "jalankan (atau Mulai)")),
            ("1", tr("play bot gallery", "galeri lawan bot")),
            ("2", tr("online 1 vs 1", "online 1 vs 1")),
            ("3", tr("play with coach", "bermain dengan pelatih")),
            ("T", tr("change theme", "ganti tema")),
            ("L", tr("change language", "ganti bahasa")),
            ("Q", tr("quit", "keluar")),
        ]),
        (tr("Review", "Ulasan"), [
            ("←/→ / A/D", tr("step through moves", "putar langkah")),
            ("R", tr("jump back to the start", "kembali ke awal")),
            (tr("Green arrow", "Panah hijau"), tr("best move suggestion", "saran langkah terbaik")),
            ("M / Esc", tr("go back", "kembali")),
        ]),
        (tr("Touchscreen", "Layar sentuh"), [
            (tr("Tap", "Ketuk"), tr("board, menu, buttons", "papan, menu, tombol")),
            ("Keyboard", tr("type names and room codes", "ketik nama & kode")),
            ("", tr("no on-screen keyboard", "tanpa keyboard layar")),
            (tr("Theme", "Tema"), tr("THEME button on the main menu", "tombol TEMA di menu utama")),
        ]),
    ]

def tampilkan_pintasan():
    global TOMBOL_LAYAR
    i = 0
    halaman = halaman_pintasan()
    n = len(halaman)
    while True:
        TOMBOL_LAYAR = []
        kol, baris = shutil.get_terminal_size((100, 35))
        W, x0 = lebar_kartu(66)
        pad = " " * (x0 - 1)
        judul, daftar = halaman[i]
        lines = [bangun_header_dasar(kol, tr(f"Shortcuts · {i + 1}/{n}", f"Pintasan · {i + 1}/{n}")), "",
                 pad + isi_panel(f"  {BOLD}{fg(AKSEN)}{judul.upper()}{NOBOLD}", W),
                 pad + isi_panel("", W)]
        lebar_kunci = min(18, max(len(k) for k, _ in daftar) + 2)
        for k, d in daftar:
            lines.append(pad + isi_panel(
                f"  {BOLD}{fg(TEKS)}{k:<{lebar_kunci}}{NOBOLD}{fg(TEKS_REDUP)}{d}{RESET}", W))
        lines.append(pad + isi_panel("", W))
        lines.append("")
        y = len(lines) + 1
        lines.append(pad + _baris_tombol([("◀", 'p_sebelum', PANEL_BG2),
                                          ("▶", 'p_sesudah', AKSEN),
                                          (tr("CLOSE", "TUTUP"), 'p_tutup', PANEL_BG2)], x0, y))
        lines.append(pad + f"{fg(TEKS_REDUP)}{potong(tr('←/→ change page · Esc or tap CLOSE', '←/→ ganti halaman · Esc atau ketuk TUTUP'), W)}{RESET}")
        tulis_frame(lines)
        tipe, nilai = baca_input_event()
        aksi = cek_tombol(*nilai) if tipe == 'MOUSE' else None
        if tipe == 'KEY':
            if nilai in ('ESC', 'q', 'm'):
                return
            if nilai == 'QUIT':
                raise KeyboardInterrupt
            if nilai in ('RIGHT', 'd', 'ENTER', ' '):
                i = (i + 1) % n
            elif nilai in ('LEFT', 'a'):
                i = (i - 1) % n
        elif aksi == 'p_tutup':
            return
        elif aksi == 'p_sesudah':
            i = (i + 1) % n
        elif aksi == 'p_sebelum':
            i = (i - 1) % n

def _bar_progres(persen, lebar):
    lebar = max(4, lebar)
    n = max(0, min(lebar, int(round(persen / 100.0 * lebar))))
    return (f"{fg(AKSEN)}{'█' * n}{fg(TRACK_BAR)}"
            f"{'░' * (lebar - n)}{RESET}")

def _set_progres(progres, persen, status):
    progres['persen'] = max(0, min(100, int(persen)))
    progres['status'] = status
