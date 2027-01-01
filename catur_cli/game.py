import shutil
import time

from .engine import (
    NAMA_BIDAK, NAMA_LEVEL, NILAI_MATERIAL, _urai_notasi, dapatkan_langkah_bidak,
    dapatkan_semua_langkah_sah, eksekusi_langkah, langkah_sah, nama_kotak, notasi_dasar,
    pilih_langkah_bot, posisi_raja, pulihkan_state, reset_papan, sedang_skak,
    simpan_state,
)

from .tui import (
    AKSEN, ARAH, BOLD, EMAS, HIJAU, HITAM_FG, NOBOLD, PANEL_BG, PANEL_BG2,
    PUTIH_FG, RESET, SEL_BG, STATUS_STYLE, TEKS, TEKS_REDUP,
    _baris_tombol, _susun_tombol, baca_input_event, bangun_papan, baris_huruf,
    baris_sel, bg, bungkus_teks, cek_tombol, fg, glyph, hitung_layout, isi_ke,
    isi_panel, ke_papan, ke_tampilan, panjang_terlihat, papan_terbalik, potong,
    tema_aktif, terjemahkan_input, tulis_frame,
)

from .i18n import nama_bidak, tr

from . import opening as opening_mod
from . import bots as bots_mod
from . import coach as coach_mod
from . import coach_analysis as coach_ai_mod
from . import coach_ui

from . import engine
from . import tui

def mode_lokal(sesi):
    return getattr(sesi, 'mode', 'bot') in ('bot', 'coach')

class Sesi:
    def __init__(self, level=1, mode='bot', warna_kamu='putih', kode_room=None,
                 nama_lawan='Bot', id_pemain=None, bot=None, coach=None):
        if isinstance(bot, dict):
            mode = 'bot'
            level = bots_mod.level_bot(bot)
        elif isinstance(coach, dict):
            mode = 'coach'
            level = int(coach.get('level', 2) or 2)
        self.level = level
        self.bot = bot if isinstance(bot, dict) else None
        self.coach = coach if isinstance(coach, dict) else None
        self.nama_level = ("ONLINE" if mode == 'online'
                           else NAMA_LEVEL.get(level, "EASY"))
        self.mode = mode
        self.warna_kamu = 'hitam' if warna_kamu == 'hitam' else 'putih'
        self.kode_room = kode_room
        self.id_pemain = id_pemain
        self.revisi = -1

        if self.bot is not None:
            self.nama_bot = bots_mod.nama_bot(self.bot)
            self.elo_bot = bots_mod.elo_bot(self.bot)
        elif mode == 'coach':
            self.nama_bot = coach_mod.nama_pelatih()
            self.elo_bot = None
        else:
            self.nama_bot = NAMA_LEVEL.get(level, "EASY")
            self.elo_bot = None

        if mode == 'coach':
            self.nama_lawan = (nama_lawan if nama_lawan and nama_lawan != 'Bot'
                               else self.nama_bot)
        elif self.bot is not None:
            self.nama_lawan = self.nama_bot
        else:
            self.nama_lawan = nama_lawan

        self.batas_menit = 0
        self.sisa_putih = 0.0
        self.sisa_hitam = 0.0
        self.jalan_sejak = time.time()
        self.terpilih = None
        self.langkah_valid = set()
        self.jejak = set()
        self.skak_pos = set()
        self.selesai = False
        self.giliran = 'putih'
        self.pemenang = None
        self.kursor = (6, 4) if warna_kamu == 'putih' else (1, 4)
        self.pakai_kursor = False
        self.riwayat = []
        self.tangkap_putih = []
        self.tangkap_hitam = []
        self.undo = []
        self.tertunda = None
        self.pesan_coach = (coach_mod.pesan_awal_pelatih()
                            if mode == 'coach' else None)

        self.gaya_bot = (opening_mod.nama_gaya(level)
                         if mode in ('bot', 'coach') else None)
        self.pembukaan_bot = None
        self._buka_id = None
        self._buka_nama_diumumkan = None
        self._info_buku = None
        self._ml_tercatat = False
        if mode == 'online':
            warna = tr("WHITE", "PUTIH") if self.warna_kamu == 'putih' else tr("BLACK", "HITAM")
            self.status = (tr(f"Room {kode_room} — you are {warna}. Waiting for moves.",
                              f"Room {kode_room} — kamu {warna}. Menunggu langkah."), 'info')
        elif self.warna_kamu == 'putih':
            self.status = (tr("Your turn (WHITE). Click one of your pieces to see its moves.",
                              "Giliranmu (PUTIH). Klik bidakmu untuk melihat langkah."), 'info')
        elif mode == 'coach':
            self.status = (tr("You are BLACK — the Coach (WHITE) moves first.",
                              "Kamu HITAM — Pelatih (PUTIH) melangkah lebih dulu."), 'info')
        elif self.bot is not None:
            self.status = (tr(f"You are BLACK — {self.nama_bot} (WHITE) moves first.",
                              f"Kamu HITAM — {self.nama_bot} (PUTIH) melangkah lebih dulu."), 'info')
        else:
            self.status = (tr("You are BLACK — the WHITE bot moves first.",
                              "Kamu HITAM — bot PUTIH melangkah lebih dulu."), 'info')
        self.status_sebelum = self.status

    def set(self, teks, tipe='info'):
        self.status = (teks, tipe)

def hitung_skak_pos():
    hasil = set()
    for putih in (True, False):
        if sedang_skak(putih):
            pos = posisi_raja(putih)
            if pos:
                hasil.add(pos)
    return hasil

def nilai_material_papan():
    total = 0
    for baris in engine.papan:
        for b in baris:
            if b == '.':
                continue
            nilai = NILAI_MATERIAL[b.lower()]
            total += nilai if b.isupper() else -nilai
    return total

def format_detik(detik):
    detik = max(0, int(detik))
    return f"{detik // 60:02d}:{detik % 60:02d}"

def sisa_waktu(sesi, warna, sekarang=None):
    sekarang = time.time() if sekarang is None else sekarang
    dasar = sesi.sisa_putih if warna == 'putih' else sesi.sisa_hitam
    if (sesi.mode == 'online' and not sesi.selesai and sesi.giliran == warna
            and sesi.jalan_sejak):
        dasar -= max(0.0, sekarang - sesi.jalan_sejak)
    return max(0.0, dasar)

def baris_waktu(sesi):
    sekarang = time.time()
    p = sisa_waktu(sesi, 'putih', sekarang)
    h = sisa_waktu(sesi, 'hitam', sekarang)

    def satu(warna, nilai):
        aktif = (sesi.giliran == warna and not sesi.selesai)
        if nilai <= 30:
            warna_fg = (255, 96, 96)
        elif aktif:
            warna_fg = EMAS
        else:
            warna_fg = TEKS_REDUP
        awalan = tr("W", "P") if warna == 'putih' else tr("B", "H")
        gaya = BOLD if aktif else ""
        return f"{gaya}{fg(warna_fg)}{awalan} {format_detik(nilai)}{NOBOLD}{RESET}"

    return (f" {fg(TEKS_REDUP)}{tr('Time      ', 'Waktu     ')}{RESET}"
            f"{satu('putih', p)}  {fg(TEKS_REDUP)}·  {RESET}{satu('hitam', h)}")

def chip_giliran(putih):
    t = tema_aktif()
    return f"{bg(t['terang'])}{BOLD}{fg(PUTIH_FG if putih else HITAM_FG)} {glyph('P' if putih else 'p')} {RESET}"

def baris_tangkap(label, daftar, warna_fg, unggul):
    urut = sorted(daftar, key=lambda x: -NILAI_MATERIAL[x.lower()])
    gl = "".join(glyph(x) for x in urut)
    pad = " " * max(0, 15 - len(urut))
    tray = f"{bg(tema_aktif()['terang'])}{BOLD}{fg(warna_fg)} {gl}{pad} {RESET}"
    tambah = f" {BOLD}{fg(HIJAU)}+{unggul}{RESET}" if unggul > 0 else ""
    return f" {fg(TEKS_REDUP)}{label:<5}{RESET}{tray}{tambah}"

def baris_riwayat(sesi, jumlah):
    if jumlah <= 0:
        return []
    r = sesi.riwayat
    if not r:
        return [f" {fg(TEKS_REDUP)}{tr('(no moves yet)', '(belum ada langkah)')}{RESET}"] + [""] * (jumlah - 1)
    terakhir = len(r) - 1
    out = []
    for i in range(0, len(r), 2):
        putih = r[i]
        hitam = r[i + 1] if i + 1 < len(r) else ""
        gaya_w = (BOLD + fg(EMAS)) if i == terakhir else fg(TEKS)
        gaya_h = (BOLD + fg(EMAS)) if i + 1 == terakhir else fg(TEKS)
        out.append(f" {fg(TEKS_REDUP)}{i // 2 + 1:>2}.{RESET} "
                   f"{gaya_w}{putih:<10}{RESET} {gaya_h}{hitam:<10}{RESET}")
    out = out[-jumlah:]
    return out + [""] * (jumlah - len(out))

def _baris_tangkapan(sesi):
    selisih = nilai_material_papan()
    if sesi.mode == 'online':
        return (baris_tangkap(tr("White", "Putih"), sesi.tangkap_hitam, PUTIH_FG, selisih),
                baris_tangkap(tr("Black", "Hitam"), sesi.tangkap_putih, HITAM_FG, -selisih))
    lawan = (tr("Coach", "Pelatih") if sesi.mode == 'coach'
             else potong(str(getattr(sesi, 'nama_bot', 'Bot')), 5))
    if sesi.warna_kamu == 'putih':
        return (baris_tangkap(tr("You", "Kamu"), sesi.tangkap_hitam, PUTIH_FG, selisih),
                baris_tangkap(lawan, sesi.tangkap_putih, HITAM_FG, -selisih))

    return (baris_tangkap(tr("You", "Kamu"), sesi.tangkap_putih, HITAM_FG, -selisih),
            baris_tangkap(lawan, sesi.tangkap_hitam, PUTIH_FG, selisih))

def pilihan_promosi():
    return [('Q', nama_bidak('q')), ('R', nama_bidak('r')),
            ('B', nama_bidak('b')), ('N', nama_bidak('n'))]

def bangun_dialog_promosi(putih=True):
    assert tui.LAYOUT is not None
    L = tui.LAYOUT
    dlg_bg = (24, 28, 38)
    btn_bg = (34, 96, 190)
    warna_bidak = PUTIH_FG if putih else HITAM_FG
    dasar = bg(dlg_bg) + fg(AKSEN)

    pilihan = pilihan_promosi()
    if L.cw < 5 or L.ch < 2:
        lebar, tinggi = 22, 6
        x0 = max(1, L.bx + (8 * L.cw - lebar) // 2)
        y0 = max(1, L.by + (8 * L.ch - tinggi) // 2)
        judul_t = tr(" PROMOTION ", " PROMOSI ")
        n = max(0, lebar - 3 - len(judul_t))
        dalam = lebar - 2
        baris = [f"{dasar}╭─{BOLD}{judul_t}{NOBOLD}{'─' * n}╮{RESET}"]
        hitbox = []
        for i, (kode, nama) in enumerate(pilihan):
            teks = f" [{kode}] {nama}"
            baris.append(f"{dasar}│{bg(btn_bg)}{BOLD}{fg(PUTIH_FG)}"
                         f"{isi_ke(teks, dalam)}{NOBOLD}{dasar}│{RESET}")
            hitbox.append((kode, x0 + 1, x0 + lebar - 2,
                           y0 + 1 + i, y0 + 1 + i))
        baris.append(f"{dasar}╰{'─' * dalam}╯{RESET}")
        overlay = [(y0 + i, x0, ln) for i, ln in enumerate(baris)]
        return overlay, hitbox

    lebar, tinggi = 37, 10
    x0 = L.bx + (8 * L.cw - lebar) // 2
    y0 = L.by + (8 * L.ch - tinggi) // 2

    judul_t = tr(" PAWN PROMOTION ", " PROMOSI PION ")
    baris = [f"{dasar}╭─{BOLD}{judul_t}{NOBOLD}{'─' * (35 - 1 - len(judul_t))}╮"]
    hitbox = []

    def tombol(i, sub):
        kode, nama = pilihan[i]
        if sub == 1:
            kode_tampil = kode if putih else kode.lower()
            glyph_t = f"{fg(PUTIH_FG)}{glyph(kode_tampil)}"
            if not putih:
                glyph_t = f"{bg((224, 230, 240))}{fg(warna_bidak)}{glyph(kode_tampil)}{bg(btn_bg)}"
            teks = f" [{kode}] {glyph_t} {nama}"
        else:
            teks = ""

        return f"{bg(btn_bg)}{BOLD}{fg(PUTIH_FG)}{isi_ke(teks, 16)}{NOBOLD}"

    for pasangan, (i1, i2) in enumerate([(0, 1), (2, 3)]):
        for sub in range(3):
            t1, t2 = tombol(i1, sub), tombol(i2, sub)
            baris.append(f"{dasar}│{bg(dlg_bg)} {t1}{bg(dlg_bg)} {t2}{bg(dlg_bg)} {dasar}│")
        y_awal = y0 + len(baris) - 3
        hitbox.append((pilihan[i1][0], x0 + 2, x0 + 17, y_awal, y_awal + 2))
        hitbox.append((pilihan[i2][0], x0 + 19, x0 + 34, y_awal, y_awal + 2))
        if pasangan == 0:
            baris.append(f"{dasar}│{' ' * 35}│")
    hint_promosi = tr(' Press a letter or click · Esc to cancel',
                      ' Tekan huruf atau klik · Esc batal')
    baris.append(f"{dasar}│{fg(TEKS_REDUP)}{hint_promosi:<35}{dasar}│")
    baris.append(f"{dasar}╰{'─' * 35}╯")

    overlay = [(y0 + i, x0, ln) for i, ln in enumerate(baris)]
    return overlay, hitbox

def minta_promosi(sesi, putih=True):
    while True:
        tui.LAYOUT = layout_permainan(sesi)
        if tui.LAYOUT is not None:
            overlay, hitbox = bangun_dialog_promosi(putih)
            tulis_frame(bangun_frame(sesi), overlay)
        else:
            hitbox = []
            tulis_frame(frame_terlalu_kecil())
        tipe, nilai = baca_input_event()
        if tipe == 'KEY':
            if nilai in ('q', 'r', 'b', 'n'):
                return nilai.upper()
            if nilai == 'ESC':
                return None
            if nilai == 'QUIT':
                raise KeyboardInterrupt
        elif tipe == 'MOUSE':
            mx, my = nilai
            for kode, xa, xb, ya, yb in hitbox:
                if xa <= mx <= xb and ya <= my <= yb:
                    return kode

def kerjakan_langkah(sesi, r1, c1, r2, c2, promosi='Q', animasi=True):
    bidak = engine.papan[r1][c1]
    tangkap = engine.papan[r2][c2]
    if bidak.lower() == 'p' and c1 != c2 and tangkap == '.':
        tangkap = engine.papan[r1][c2]
    notasi = notasi_dasar(r1, c1, r2, c2, bidak, tangkap, promosi)

    if animasi:
        animasikan(sesi, r1, c1, r2, c2, bidak)
    eksekusi_langkah(r1, c1, r2, c2, promosi)

    sesi.jejak = {(r1, c1), (r2, c2)}
    sesi.riwayat.append(notasi)
    if tangkap != '.':
        (sesi.tangkap_putih if bidak.isupper() else sesi.tangkap_hitam).append(tangkap)
    return tangkap, notasi

def lakukan_langkah_pemain(sesi, asal, tujuan):
    from .online import lakukan_langkah_online
    r1, c1 = asal
    r2, c2 = tujuan
    bidak = engine.papan[r1][c1]

    promosi = 'Q'
    perlu_promosi = (bidak == 'P' and r2 == 0) or (bidak == 'p' and r2 == 7)
    if perlu_promosi:
        sesi.set(tr("Pawn reached the end of the board — choose a promotion piece!",
                    "Pion mencapai ujung papan — pilih bidak promosi!"), 'warn')
        promosi = minta_promosi(sesi, putih=(bidak == 'P'))
        if promosi is None:
            sesi.set(tr("Promotion cancelled. Choose your move again.",
                        "Promosi dibatalkan. Pilih langkahmu lagi."), 'info')
            return

    if sesi.mode == 'online':
        lakukan_langkah_online(sesi, r1, c1, r2, c2, promosi)
        return

    sesi.undo.append({
        'state': simpan_state(), 'riwayat': sesi.riwayat[:], 'tp': sesi.tangkap_putih[:],
        'tb': sesi.tangkap_hitam[:], 'jejak': set(sesi.jejak),
    })
    sesi.terpilih = None
    sesi.langkah_valid = set()
    sesi.skak_pos = set()

    analisis = None
    if sesi.mode == 'coach':
        try:
            analisis = coach_ai_mod.analisis_langkah(
                r1, c1, r2, c2, sesi.warna_kamu == 'putih', promosi)
        except Exception:
            analisis = None

    kerjakan_langkah(sesi, r1, c1, r2, c2, promosi)
    if analisis:
        sesi.pesan_coach = analisis.get('pesan')

    lawan_putih = (sesi.warna_kamu != 'putih')
    lawan_ada_langkah = bool(dapatkan_semua_langkah_sah(lawan_putih))
    lawan_skak = sedang_skak(lawan_putih)
    sesi.skak_pos = hitung_skak_pos()
    nama_lawan = _nama_lawan_permainan(sesi)

    if not lawan_ada_langkah:
        sesi.selesai = True
        sesi.giliran = 'selesai'
        if lawan_skak:
            sesi.riwayat[-1] += '#'
            sesi.pemenang = sesi.warna_kamu
            sesi.set(tr(f"CHECKMATE! Congratulations, you defeated {nama_lawan}!",
                        f"SKAKMAT! Selamat, kamu mengalahkan {nama_lawan}!"), 'ok')
        else:
            sesi.pemenang = None
            sesi.set(tr(f"DRAW (stalemate) — {nama_lawan} has no legal moves.",
                        f"REMIS (stalemate) — {nama_lawan} tidak punya langkah sah."), 'warn')
        return

    if lawan_skak:
        sesi.riwayat[-1] += '+'
    giliran_bot(sesi)

def _warna_bot(sesi):
    return 'putih' if sesi.warna_kamu == 'hitam' else 'hitam'

def _nama_lawan_permainan(sesi):
    if sesi.mode == 'coach':
        return coach_mod.nama_pelatih()
    if getattr(sesi, 'bot', None) is not None:
        return sesi.nama_bot
    return f"Bot {sesi.nama_level}"

def _label_bot(sesi):
    if sesi.mode == 'coach':
        tingkat = coach_mod.nama_tingkat(getattr(sesi, 'coach', None))
        return f"{coach_mod.nama_pelatih()} ({tingkat})"
    if getattr(sesi, 'bot', None) is not None:
        elo = getattr(sesi, 'elo_bot', None)
        return f"{sesi.nama_bot} ({elo})" if elo else sesi.nama_bot
    return f"Bot ({sesi.nama_level} · {sesi.gaya_bot})"

def giliran_bot(sesi):
    warna_bot = _warna_bot(sesi)
    putih_bot = (warna_bot == 'putih')
    sesi.giliran = warna_bot
    label = _label_bot(sesi)
    sesi.set(tr(f"{label} is thinking...", f"{label} sedang berpikir..."), 'bot')
    render(sesi)

    sesi._info_buku = None
    t0 = time.time()
    langkah = pilih_langkah_bot(sesi.level, sesi.riwayat, sesi=sesi)
    info_buku = getattr(sesi, '_info_buku', None)
    sesi._info_buku = None
    sisa = 0.15 - (time.time() - t0)
    if sisa > 0:
        time.sleep(sisa)

    sesi.giliran = sesi.warna_kamu
    nama_lawan = _nama_lawan_permainan(sesi)
    if not langkah:
        sesi.selesai = True
        sesi.giliran = 'selesai'
        if sedang_skak(putih_bot):
            sesi.pemenang = sesi.warna_kamu
            sesi.set(tr(f"CHECKMATE! {nama_lawan} has no legal moves — you win!",
                        f"SKAKMAT! {nama_lawan} tidak punya langkah sah — kamu menang!"), 'ok')
        else:
            sesi.pemenang = None
            sesi.set(tr(f"DRAW (stalemate) — {nama_lawan} has no legal moves.",
                        f"REMIS (stalemate) — {nama_lawan} tidak punya langkah sah."), 'warn')
        return

    br1, bc1, br2, bc2 = langkah
    tangkap, notasi = kerjakan_langkah(sesi, br1, bc1, br2, bc2)

    pemain_putih = (sesi.warna_kamu == 'putih')
    pemain_ada_langkah = bool(dapatkan_semua_langkah_sah(pemain_putih))
    pemain_skak = sedang_skak(pemain_putih)
    sesi.skak_pos = hitung_skak_pos()
    info_makan = (tr(f" (captured {glyph(tangkap)})", f" (memakan {glyph(tangkap)})")
                  if tangkap != '.' else "")
    if sesi.mode == 'coach':
        awalan_buku = ((tr(f"Coach opens {info_buku}: ", f"Pelatih membuka {info_buku}: ")
                        if info_buku else tr("Coach plays ", "Pelatih melangkah ")))
    elif getattr(sesi, 'bot', None) is not None:
        awalan_buku = ((tr(f"{sesi.nama_bot} opens {info_buku}: ",
                           f"{sesi.nama_bot} membuka {info_buku}: ")
                        if info_buku else tr(f"{sesi.nama_bot} plays ",
                                             f"{sesi.nama_bot} melangkah ")))
    else:
        awalan_buku = ((tr(f"Bot plays {info_buku}: ", f"Bot membuka {info_buku}: ")
                        if info_buku else tr("Bot plays ", "Bot melangkah ")))

    if not pemain_ada_langkah:
        sesi.selesai = True
        sesi.giliran = 'selesai'
        if pemain_skak:
            sesi.riwayat[-1] += '#'
            sesi.pemenang = warna_bot
            sesi.set(tr(f"CHECKMATE! {nama_lawan} wins with {notasi}.",
                        f"SKAKMAT! {nama_lawan} menang dengan {notasi}."), 'bad')
        else:
            sesi.pemenang = None
            sesi.set(tr("DRAW (stalemate) — you have no legal moves.",
                        "REMIS (stalemate) — kamu tidak punya langkah sah."), 'warn')
        return

    komentar = (coach_ai_mod.komentar_langkah_pelatih(notasi, tangkap, pemain_skak, sesi)
                if sesi.mode == 'coach' else "")
    if pemain_skak:
        sesi.riwayat[-1] += '+'
        if komentar:
            sesi.set(tr(f"{awalan_buku}{notasi}{info_makan} — CHECK! {komentar}",
                        f"{awalan_buku}{notasi}{info_makan} — SKAK! {komentar}"), 'warn')
        else:
            sesi.set(tr(f"{awalan_buku}{notasi}{info_makan} — CHECK! Protect your king.",
                        f"{awalan_buku}{notasi}{info_makan} — SKAK! Lindungi rajamu."), 'warn')
    elif komentar:
        sesi.set(tr(f"{awalan_buku}{notasi}{info_makan}. {komentar} Your turn!",
                    f"{awalan_buku}{notasi}{info_makan}. {komentar} Giliranmu!"), 'info')
    else:
        sesi.set(tr(f"{awalan_buku}{notasi}{info_makan}. Your turn!",
                    f"{awalan_buku}{notasi}{info_makan}. Giliranmu!"), 'info')

def buat_snapshot_riwayat(riwayat):
    cadangan = simpan_state()
    snapshots = []
    try:
        reset_papan()
        snapshots.append({
            'state': simpan_state(), 'tp': [], 'th': [],
            'urai': None, 'oleh': None,
        })
        for i, nota in enumerate(riwayat):
            putih = (i % 2 == 0)
            urai = _urai_notasi(nota, putih)
            if not urai:
                break
            r1, c1, r2, c2, promosi = urai
            if not (0 <= r1 <= 7 and 0 <= c1 <= 7 and 0 <= r2 <= 7
                    and 0 <= c2 <= 7):
                break
            if engine.papan[r1][c1] == '.':
                break
            if not langkah_sah(r1, c1, r2, c2, putih):
                break

            bidak = engine.papan[r1][c1]
            tangkap = engine.papan[r2][c2]
            if bidak.lower() == 'p' and c1 != c2 and tangkap == '.':
                tangkap = engine.papan[r1][c2]
            eksekusi_langkah(r1, c1, r2, c2, promosi)

            tp = list(snapshots[-1]['tp'])
            th = list(snapshots[-1]['th'])
            if tangkap != '.':
                (tp if bidak.isupper() else th).append(tangkap)
            snapshots.append({
                'state': simpan_state(), 'tp': tp, 'th': th,
                'urai': urai, 'oleh': 'putih' if putih else 'hitam',
                'nota': str(nota),
            })
    finally:
        pulihkan_state(cadangan)
    return snapshots

def klik_kotak(sesi, r, c):
    if sesi.selesai:
        return
    if sesi.mode == 'online' and sesi.giliran != sesi.warna_kamu:
        sesi.set(tr("It is not your turn — wait for your opponent's move.",
                    "Bukan giliranmu — tunggu langkah lawan."), 'warn')
        return
    if mode_lokal(sesi) and sesi.giliran != sesi.warna_kamu:
        sesi.set(tr("Wait for the opponent to move.",
                    "Tunggu lawan melangkah dulu."), 'warn')
        return

    putih_kamu = (sesi.warna_kamu == 'putih')
    pos = (r, c)
    if sesi.terpilih is not None and pos in sesi.langkah_valid:
        lakukan_langkah_pemain(sesi, sesi.terpilih, pos)
        return

    b = engine.papan[r][c]
    milik_kamu = (b != '.' and (b.isupper() if putih_kamu else b.islower()))
    if milik_kamu:
        if sesi.terpilih == pos:
            sesi.terpilih = None
            sesi.langkah_valid = set()
            sesi.set(tr("Selection cancelled. Click one of your pieces to move.",
                        "Pilihan dibatalkan. Klik bidakmu untuk melangkah."), 'info')
        else:
            sesi.terpilih = pos
            sesi.langkah_valid = set(dapatkan_langkah_bidak(r, c, putih_kamu))
            nama = nama_bidak(b.lower())
            asal = nama_kotak(r, c)
            if sesi.langkah_valid:
                sesi.set(tr(f"Selected {nama} ({asal}) — {len(sesi.langkah_valid)} moves available.",
                            f"Memilih {nama} ({asal}) — {len(sesi.langkah_valid)} langkah tersedia."), 'info')
            else:
                sesi.set(tr(f"{nama} ({asal}) has no legal moves. Try another piece.",
                            f"{nama} ({asal}) tidak punya langkah sah. Coba bidak lain."), 'warn')
    else:
        sesi.terpilih = None
        sesi.langkah_valid = set()
        warna = tr("WHITE", "PUTIH") if putih_kamu else tr("BLACK", "HITAM")
        sesi.set(tr(f"Click one of your {warna} pieces to select it.",
                    f"Klik salah satu bidak {warna} milikmu untuk memilih."), 'info')

def batalkan_langkah(sesi):
    if not sesi.undo:
        sesi.set(tr("No moves to undo yet.", "Belum ada langkah yang bisa di-undo."), 'warn')
        return
    s = sesi.undo.pop()
    pulihkan_state(s['state'])
    sesi.riwayat = s['riwayat']
    sesi.tangkap_putih = s['tp']
    sesi.tangkap_hitam = s['tb']
    sesi.jejak = s['jejak']
    sesi.terpilih = None
    sesi.langkah_valid = set()
    sesi.selesai = False
    sesi.pemenang = None
    sesi.giliran = sesi.warna_kamu
    sesi.skak_pos = hitung_skak_pos()
    sesi.pesan_coach = None
    sesi.set(tr("Last move undone. It is your turn again.",
                "Langkah terakhir dibatalkan. Giliranmu lagi."), 'info')

def perlu_konfirmasi(sesi, tombol, pesan):
    if sesi.riwayat and not sesi.selesai and sesi.tertunda != tombol:
        sesi.status_sebelum = sesi.status
        sesi.tertunda = tombol
        petunjuk = {'m': tr("the MENU button", "tombol MENU"),
                    'r': tr("[R] / Restart button", "[R] / tombol Ulang"),
                    'q': "[Q]"}.get(tombol, f"[{tombol.upper()}]")
        sesi.set(tr(f"{pesan} Press {petunjuk} again to confirm.",
                    f"{pesan} Tekan {petunjuk} sekali lagi untuk konfirmasi."), 'warn')
        return False
    return True

def _pesan_giliran_awal(sesi):
    if sesi.warna_kamu == 'putih':
        return tr("Your turn (WHITE). Click one of your pieces to see its moves.",
                  "Giliranmu (PUTIH). Klik bidakmu untuk melihat langkah.")
    if sesi.mode == 'coach':
        return tr("You are BLACK — the Coach (WHITE) moves first.",
                  "Kamu HITAM — Pelatih (PUTIH) melangkah lebih dulu.")
    if getattr(sesi, 'bot', None) is not None:
        return tr(f"You are BLACK — {sesi.nama_bot} (WHITE) moves first.",
                  f"Kamu HITAM — {sesi.nama_bot} (PUTIH) melangkah lebih dulu.")
    return tr("You are BLACK — the WHITE bot moves first.",
              "Kamu HITAM — bot PUTIH melangkah lebih dulu.")

def _tanya_pelatih(sesi):
    if sesi.mode != 'coach':
        return
    sesi.pesan_coach = coach_ai_mod.komentar_posisi(sesi)
    sesi.set(sesi.pesan_coach, 'info')

def mainkan(level, warna_kamu='putih', bot=None, coach=None):
    from .ml_cloud import _ml_catat_permainan
    from .review_ui import mainkan_ulasan
    warna_kamu = 'hitam' if warna_kamu == 'hitam' else 'putih'

    def mulai_sesi(awalan=None):
        reset_papan()
        s = Sesi(level, warna_kamu=warna_kamu, bot=bot, coach=coach)
        pesan = _pesan_giliran_awal(s)
        if awalan:
            pesan = awalan + pesan
        s.set(pesan, 'info')
        if warna_kamu == 'hitam':
            giliran_bot(s)
        return s

    sesi = mulai_sesi()

    while True:
        if (sesi.selesai and sesi.riwayat
                and not getattr(sesi, '_ml_tercatat', False)):
            _ml_catat_permainan(sesi)
        render(sesi)
        tipe, nilai = terjemahkan_input(*baca_input_event())
        if tipe == 'RESIZE':
            continue

        aksi_tombol = cek_tombol(*nilai) if tipe == 'MOUSE' else None

        peta_tombol = {'undo': 'u', 'ulang': 'r', 'baru': 'n', 'coach': 'c'}
        if aksi_tombol in peta_tombol:
            tipe, nilai = 'KEY', peta_tombol[aksi_tombol]
        if sesi.tertunda and not ((tipe == 'KEY' and nilai == sesi.tertunda)
                                  or (aksi_tombol == 'menu' and sesi.tertunda == 'm')):
            sesi.tertunda = None
            sesi.status = sesi.status_sebelum

        if tipe == 'KEY':
            if nilai == 'QUIT':
                if not sesi.selesai and sesi.riwayat:
                    sesi.pemenang = _warna_bot(sesi)
                    _ml_catat_permainan(sesi)
                return 'keluar'
            elif nilai == 'q':
                if perlu_konfirmasi(sesi, 'q', tr("The game is still in progress.",
                                                   "Permainan sedang berjalan.")):
                    if not sesi.selesai and sesi.riwayat:
                        sesi.pemenang = _warna_bot(sesi)
                        _ml_catat_permainan(sesi)
                    return 'keluar'
            elif nilai == 'm':
                if perlu_konfirmasi(sesi, 'm', tr("Going back to the menu will end the game.",
                                                   "Kembali ke menu akan menghentikan permainan.")):
                    if not sesi.selesai and sesi.riwayat:
                        sesi.pemenang = _warna_bot(sesi)
                        _ml_catat_permainan(sesi)
                    return 'menu'
            elif nilai == 'r':
                if sesi.selesai:
                    if sesi.riwayat:
                        mainkan_ulasan(sesi)
                    else:
                        sesi.set(tr("No moves to review yet.",
                                    "Belum ada langkah yang bisa diulas."), 'warn')
                elif perlu_konfirmasi(sesi, 'r', tr("The game will restart from the beginning.",
                                                     "Permainan akan diulang dari awal.")):
                    if sesi.riwayat:
                        sesi.pemenang = _warna_bot(sesi)
                        _ml_catat_permainan(sesi)
                    sesi = mulai_sesi(tr("Game restarted! ", "Permainan diulang! "))
            elif nilai == 'n' and sesi.selesai:
                sesi = mulai_sesi(tr("New game! ", "Permainan baru! "))
            elif nilai == 'c' and sesi.mode == 'coach':
                _tanya_pelatih(sesi)
            elif nilai == 'u':
                batalkan_langkah(sesi)
            elif nilai == 'ESC':
                if sesi.terpilih is not None:
                    sesi.terpilih = None
                    sesi.langkah_valid = set()
                    sesi.set(tr("Selection cancelled.", "Pilihan dibatalkan."), 'info')
            elif nilai in ARAH:
                sesi.pakai_kursor = True
                dr, dc = ARAH[nilai]
                if papan_terbalik(sesi):
                    dr, dc = -dr, -dc
                sesi.kursor = (min(7, max(0, sesi.kursor[0] + dr)), min(7, max(0, sesi.kursor[1] + dc)))
            elif nilai in ('ENTER', ' '):
                sesi.pakai_kursor = True
                klik_kotak(sesi, *sesi.kursor)
        elif tipe == 'MOUSE' and tui.LAYOUT is not None:
            mx, my = nilai
            if aksi_tombol == 'menu':
                if perlu_konfirmasi(sesi, 'm', tr("Going back to the menu will end the game.",
                                                   "Kembali ke menu akan menghentikan permainan.")):
                    if not sesi.selesai and sesi.riwayat:
                        sesi.pemenang = _warna_bot(sesi)
                        _ml_catat_permainan(sesi)
                    return 'menu'
                continue
            if aksi_tombol == 'ulasan':
                if sesi.selesai and sesi.riwayat:
                    mainkan_ulasan(sesi)
                else:
                    sesi.set(tr("Review is available after the game ends.",
                                "Ulasan tersedia setelah permainan selesai."), 'warn')
                continue
            c_t = (mx - tui.LAYOUT.bx) // tui.LAYOUT.cw
            r_t = (my - tui.LAYOUT.by) // tui.LAYOUT.ch
            if 0 <= r_t <= 7 and 0 <= c_t <= 7:
                r, c = ke_papan(sesi, r_t, c_t)
                sesi.pakai_kursor = False
                sesi.kursor = (r, c)
                klik_kotak(sesi, r, c)

def _baris_info_permainan(sesi):
    if sesi.mode == 'online':
        l_bot = (f" {fg(TEKS_REDUP)}{tr('Room   ', 'Room   ')}{RESET}{BOLD}{fg(EMAS)}{sesi.kode_room}{RESET}"
                 f"{fg(TEKS_REDUP)} · {potong(sesi.nama_lawan, 10)}{RESET}")
        if sesi.selesai:
            l_giliran = f" {fg(TEKS_REDUP)}{tr('Turn   ', 'Giliran')}{RESET}{BOLD}{fg(TEKS)}{tr('FINISHED', 'SELESAI')}{RESET}"
        elif sesi.giliran == sesi.warna_kamu:
            l_giliran = (f" {fg(TEKS_REDUP)}{tr('Turn   ', 'Giliran')}{RESET}{chip_giliran(sesi.warna_kamu == 'putih')}"
                         f" {fg(TEKS)}{sesi.warna_kamu.upper()} · {tr('you', 'kamu')}{RESET}")
        else:
            lawan = 'hitam' if sesi.warna_kamu == 'putih' else 'putih'
            l_giliran = (f" {fg(TEKS_REDUP)}{tr('Turn   ', 'Giliran')}{RESET}{chip_giliran(lawan == 'putih')}"
                         f" {fg(TEKS)}{lawan.upper()} · {tr('opponent', 'lawan')}{RESET}")
    else:
        gaya = getattr(sesi, 'gaya_bot', None) or opening_mod.nama_gaya(sesi.level)
        buka = getattr(sesi, 'pembukaan_bot', None)
        warna_bot = 'putih' if sesi.warna_kamu == 'hitam' else 'hitam'
        if sesi.mode == 'coach':
            label = tr("Coach  ", "Pelatih")
            nilai = coach_mod.nama_tingkat(getattr(sesi, 'coach', None))
        elif getattr(sesi, 'bot', None) is not None:
            label = "Bot    "
            nilai = f"{sesi.nama_bot} ({getattr(sesi, 'elo_bot', '') or '-'})"
        else:
            label = "Bot    "
            nilai = sesi.nama_level
        l_bot = (f" {fg(TEKS_REDUP)}{label}{RESET}{BOLD}{fg(EMAS)}{nilai}{RESET}"
                 + (f"{fg(TEKS_REDUP)} · {gaya}{RESET}" if gaya and not getattr(sesi, 'bot', None) else "")
                 + (f"{fg(TEKS_REDUP)} · {potong(buka, 14)}{RESET}" if buka else ""))
        if sesi.selesai:
            l_giliran = f" {fg(TEKS_REDUP)}{tr('Turn   ', 'Giliran')}{RESET}{BOLD}{fg(TEKS)}{tr('FINISHED', 'SELESAI')}{RESET}"
        elif sesi.giliran == warna_bot:
            peran = tr('coach', 'pelatih') if sesi.mode == 'coach' else 'bot'
            l_giliran = (f" {fg(TEKS_REDUP)}{tr('Turn   ', 'Giliran')}{RESET}"
                         f"{chip_giliran(warna_bot == 'putih')}"
                         f" {fg(TEKS)}{warna_bot.upper()} · {peran}{RESET}")
        else:
            l_giliran = (f" {fg(TEKS_REDUP)}{tr('Turn   ', 'Giliran')}{RESET}"
                         f"{chip_giliran(sesi.warna_kamu == 'putih')}"
                         f" {fg(TEKS)}{sesi.warna_kamu.upper()} · {tr('you', 'kamu')}{RESET}")
    if sesi.mode == 'online' and sesi.batas_menit:
        l_langkah = baris_waktu(sesi)
    else:
        l_langkah = (f" {fg(TEKS_REDUP)}{tr('Move   ', 'Langkah')}{RESET}{BOLD}{fg(TEKS)}"
                     f"{(len(sesi.riwayat) + 1) // 2}{RESET}")
    return l_bot, l_giliran, l_langkah

def bar_pemain(sesi, putih, lebar, kanan=None, nama_lawan=None):
    t = tema_aktif()
    selisih = nilai_material_papan()
    unggul = max(0, selisih if putih else -selisih)
    hilang = sesi.tangkap_hitam if putih else sesi.tangkap_putih
    aktif = (not sesi.selesai) and sesi.giliran == ('putih' if putih else 'hitam')
    kamu = (sesi.warna_kamu == 'putih') == putih
    if kamu:
        nama = tr("You", "Kamu")
    elif nama_lawan:
        nama = nama_lawan
    elif sesi.mode == 'online':
        nama = potong(str(sesi.nama_lawan), 12)
    elif sesi.mode == 'coach':
        nama = tr("Coach", "Pelatih")
    elif getattr(sesi, 'bot', None) is not None:
        elo = getattr(sesi, 'elo_bot', None)
        nama = f"{sesi.nama_bot} ({elo})" if elo else sesi.nama_bot
    else:
        nama = f"Bot {sesi.nama_level}"
    warna_latar = PANEL_BG2 if aktif else PANEL_BG

    if kanan is not None:
        teks_kanan = kanan
    elif sesi.mode == 'online' and sesi.batas_menit:
        nilai = sisa_waktu(sesi, 'putih' if putih else 'hitam')
        if nilai <= 30:
            warna_jam = (255, 96, 96)
        else:
            warna_jam = EMAS if aktif else TEKS_REDUP
        teks_kanan = f"{BOLD}{fg(warna_jam)}{format_detik(nilai)}{NOBOLD}"
    elif aktif:
        teks_kanan = f"{BOLD}{fg(AKSEN)}{tr('turn', 'giliran')}{NOBOLD}"
    else:
        teks_kanan = ""
    lebar_kanan = panjang_terlihat(teks_kanan)

    maks_nama = max(3, lebar - 5 - lebar_kanan - 2)
    nama = potong(nama, maks_nama)
    tanda = f"{BOLD}{fg(AKSEN)}▌{NOBOLD}" if aktif else " "
    gaya_nama = BOLD if aktif else ""
    kiri = f"{tanda}{chip_giliran(putih)} {gaya_nama}{fg(TEKS)}{nama}{NOBOLD}{RESET}"

    urut = sorted(hilang, key=lambda x: -NILAI_MATERIAL[x.lower()])
    gl = "".join(glyph(x) for x in urut)
    plus = f" +{unggul}" if unggul > 0 else ""
    ruang = lebar - (5 + len(nama)) - lebar_kanan - 2 - len(plus)
    if gl and ruang >= 4:
        if len(gl) > ruang - 2:
            gl = gl[:max(1, ruang - 3)] + "…"
        warna_pemilik = PUTIH_FG if putih else HITAM_FG
        kiri += f" {bg(t['terang'])}{BOLD}{fg(warna_pemilik)} {gl} {NOBOLD}{RESET}"
    if plus and ruang >= 0:
        kiri += f"{BOLD}{fg(HIJAU)}{plus}{NOBOLD}{RESET}"

    spasi = max(1, lebar - panjang_terlihat(kiri) - lebar_kanan - 1)
    return isi_panel(kiri + " " * spasi + teks_kanan + " ", lebar, warna_latar)

def bangun_header(sesi, kol, sub=None, kanan=None):
    if sub is None:
        if sesi.mode == 'online':
            sub = tr(f"Online · Room {sesi.kode_room}",
                     f"Online · Room {sesi.kode_room}")
        elif sesi.mode == 'coach':
            tingkat = coach_mod.nama_tingkat(getattr(sesi, 'coach', None))
            sub = tr(f"Coach Mode · {tingkat}",
                     f"Mode Pelatih · {tingkat}")
        else:
            gaya = getattr(sesi, 'gaya_bot', None) or opening_mod.nama_gaya(sesi.level)
            if getattr(sesi, 'bot', None) is not None:
                sub = tr(f"Bot Match · {sesi.nama_bot} ({getattr(sesi, 'elo_bot', '')})",
                         f"Lawan Bot · {sesi.nama_bot} ({getattr(sesi, 'elo_bot', '')})")
            else:
                sub = tr(f"Bot Match · {sesi.nama_level} · {gaya}",
                         f"Lawan Bot · {sesi.nama_level} · {gaya}")
    if kanan is None:
        kanan = (f"{fg(TEKS_REDUP)}{tr('Move ', 'Langkah ')}{BOLD}{fg(TEKS)}"
                 f"{(len(sesi.riwayat) + 1) // 2}{NOBOLD}{RESET}")
    kiri = f" {BOLD}{fg(AKSEN)}●{NOBOLD}{RESET} {BOLD}{fg(TEKS)}CaturCLI{NOBOLD}{RESET}"
    lebar_kanan = panjang_terlihat(kanan)
    ruang = kol - panjang_terlihat(kiri) - lebar_kanan - 4
    if ruang >= 8:
        kiri += f"  {fg(TEKS_REDUP)}{potong(sub, ruang)}{RESET}"
    spasi = max(1, kol - panjang_terlihat(kiri) - lebar_kanan - 1)
    return isi_panel(kiri + " " * spasi + kanan + " ", kol, PANEL_BG)

def bangun_status_baris(sesi, lebar, maks=2):
    teks, tipe = sesi.status
    warna_bg, warna_fg, ikon = STATUS_STYLE[tipe]
    potongan = bungkus_teks(teks, max(8, lebar - 5))
    if len(potongan) > maks:
        potongan = potongan[:maks]
        potongan[-1] = potong(potongan[-1] + " …", max(8, lebar - 5))
    hasil = []
    for i, p in enumerate(potongan):
        awal = f" {ikon}  " if i == 0 else "    "
        hasil.append(f"{bg(warna_bg)}{BOLD}{fg(warna_fg)}"
                     f"{isi_ke(potong(awal + p, lebar), lebar)}{RESET}")
    return hasil

def tombol_aksi(sesi):
    daftar = []
    lokal = mode_lokal(sesi)
    if sesi.selesai:
        if sesi.riwayat:
            daftar.append((tr("REVIEW", "ULASAN"), 'ulasan', AKSEN))
        if lokal:
            daftar.append((tr("PLAY AGAIN", "MAIN LAGI"), 'baru', PANEL_BG2))
        daftar.append(("MENU", 'menu', PANEL_BG2))
    else:
        daftar.append(("MENU", 'menu', PANEL_BG2))
        if sesi.mode == 'coach':
            daftar.append((tr("COACH", "PELATIH"), 'coach', AKSEN))
        if lokal:
            daftar.append(("UNDO", 'undo', PANEL_BG2))
            daftar.append((tr("RESTART", "ULANG"), 'ulang', PANEL_BG2))
    return daftar

def teks_petunjuk(sesi):
    if sesi.selesai:
        if sesi.mode == 'online':
            if sesi.riwayat:
                return tr("Finished — [R] review · [M] menu · [Q] quit",
                          "Selesai — [R] ulasan · [M] menu · [Q] keluar")
            return tr("Finished — [M] menu · [Q] quit",
                      "Selesai — [M] menu · [Q] keluar")
        if sesi.riwayat:
            return tr("Finished — [R] review · [N] play again · [M] menu",
                      "Selesai — [R] ulasan · [N] main lagi · [M] menu")
        return tr("Finished — [N] play again · [M] menu · [Q] quit",
                  "Selesai — [N] main lagi · [M] menu · [Q] keluar")
    if sesi.tertunda:
        return tr("Any other button cancels.", "Tombol lain membatalkan.")
    if sesi.terpilih is not None:
        return tr("Dots = moves · orange = capture · Esc cancels",
                  "Titik = langkah · oranye = makan · Esc batal")
    if sesi.mode == 'online' and sesi.giliran != sesi.warna_kamu:
        return tr(f"Waiting for {sesi.nama_lawan}'s move...",
                  f"Menunggu langkah {sesi.nama_lawan}...")
    warna = tr("white", "putih") if sesi.warna_kamu == 'putih' else tr("black", "hitam")
    if sesi.mode == 'coach':
        return tr("Move, or [C] to ask coach", "Langkah, atau [C] tanya pelatih")
    return tr(f"Tap / click your {warna} pieces, or use arrows + Enter",
              f"Ketuk / klik bidak {warna}mu, atau panah + Enter")

def kunci(k, d):
    return f"{BOLD}{fg(AKSEN)}{k}{RESET}{fg(TEKS_REDUP)} {d}{RESET}"

def bangun_panel(sesi, pw, tinggi):
    def baris(s=""):
        return isi_panel("  " + s, pw)

    def judul(t):
        return baris(f"{BOLD}{fg(AKSEN)}{t}{NOBOLD}")

    l_bot, l_giliran, l_langkah = _baris_info_permainan(sesi)
    bisa_ulasan = bool(sesi.selesai and sesi.riwayat)
    if bisa_ulasan:
        aksi_atas = [kunci("R", tr("game review", "ulasan permainan"))]
        if mode_lokal(sesi):
            aksi_atas.append(kunci("N", tr("play again", "main lagi")))
        kontrol = ["  ".join(aksi_atas),
                   "  ".join([kunci("M", "menu"), kunci("Q", tr("quit", "keluar"))])]
    elif sesi.mode == 'online':
        kontrol = [kunci(tr("Click/Enter", "Klik/Enter"), tr("select & move", "pilih & jalan")),
                   kunci("←↑↓→", tr("move cursor", "gerak kursor")),
                   "  ".join([kunci("M", "menu"), kunci("Q", tr("quit", "keluar"))])]
    else:
        baris_aksi = [kunci("U", "undo"), kunci("R", tr("restart", "ulang"))]
        kontrol = []
        if sesi.mode == 'coach':
            kontrol.append(kunci("C", tr("ask coach", "tanya pelatih")))
        kontrol.append("  ".join(baris_aksi))
        kontrol.append("  ".join([kunci("M", "menu"), kunci("Q", tr("quit", "keluar"))]))

    atas = [baris(), judul(tr("GAME", "PERMAINAN")), baris(l_bot[1:]), baris(l_giliran[1:]),
            baris(l_langkah[1:])]
    bawah = [baris(), judul(tr("CONTROLS", "KONTROL"))] + [baris(k) for k in kontrol]
    n = tinggi - len(atas) - len(bawah) - 2
    if n < 2:
        bawah = []
        n = tinggi - len(atas) - 2
    tengah = []
    if n >= 1:
        tengah = [baris(), judul(tr("HISTORY", "RIWAYAT"))]
        tengah += [baris(x[1:]) for x in baris_riwayat(sesi, n)]
    semua = atas + tengah + bawah
    if len(semua) < tinggi:
        semua += [baris()] * (tinggi - len(semua))
    return semua[:tinggi]

def jumlah_baris_tombol(sesi, lebar_bawah):
    return len(_susun_tombol(tombol_aksi(sesi), lebar_bawah))

def layout_permainan(sesi):
    L = hitung_layout(6)
    if L is None:
        return None
    lebar_bawah = L.bw if L.nama == 'tegak' else L.bw + L.gap + L.pw
    n_tombol = jumlah_baris_tombol(sesi, lebar_bawah)
    if n_tombol > 1:
        L = hitung_layout(5 + n_tombol)
    return L

def bangun_frame(sesi, sembunyi=None):
    tui.TOMBOL_LAYAR = []
    assert tui.LAYOUT is not None
    L = tui.LAYOUT
    kol, baris_layar = shutil.get_terminal_size((100, 35))
    terbalik = papan_terbalik(sesi)
    pad = " " * (L.x0 - 1)
    lebar_bawah = L.bw if L.nama == 'tegak' else L.bw + L.gap + L.pw

    garis = [bangun_header(sesi, kol)]
    kiri = [bar_pemain(sesi, terbalik, L.bw)]
    kiri += bangun_papan(sesi, sembunyi)
    kiri.append(isi_ke(baris_huruf(terbalik), L.bw))
    kiri.append(bar_pemain(sesi, not terbalik, L.bw))
    if L.nama == 'lebar':
        panel = bangun_panel(sesi, L.pw, len(kiri))
        for a, b in zip(kiri, panel):
            garis.append(pad + a + " " * L.gap + b)
    else:
        for a in kiri:
            garis.append(pad + a)

    baris_tombol = _susun_tombol(tombol_aksi(sesi), lebar_bawah)
    ruang = baris_layar - len(garis) - len(baris_tombol)
    ada_pesan = (sesi.mode == 'coach'
                 and bool(getattr(sesi, 'pesan_coach', None)))
    maks_status = 2 if ruang >= (6 if ada_pesan else 3) else 1
    status = bangun_status_baris(sesi, lebar_bawah, maks_status)
    ruang_status = ruang - len(status)
    pesan = []
    if ada_pesan and ruang_status >= 1:
        if ruang_status >= 4:
            maks_pesan = 4
        elif ruang_status >= 3:
            maks_pesan = 3
        elif ruang_status >= 2:
            maks_pesan = 2
        else:
            maks_pesan = 1
        pesan = coach_ui.baris_pesan_pelatih(sesi, lebar_bawah, maks_pesan)
    if ada_pesan and not pesan and status:
        pesan = coach_ui.baris_pesan_pelatih(sesi, lebar_bawah, 1)
        status = status[:max(0, ruang - len(pesan))]
    for s in status:
        garis.append(pad + s)
    for s in pesan:
        garis.append(pad + s)
    for row in baris_tombol:
        y = len(garis) + 1
        garis.append(pad + isi_ke(_baris_tombol(row, L.x0, y), lebar_bawah))

    sisa = baris_layar - len(garis)
    if L.nama == 'tegak' and sisa >= 4:
        n = min(sisa - 2, 8)
        garis.append(pad + isi_panel(
            f" {BOLD}{fg(AKSEN)}{tr('HISTORY', 'RIWAYAT')}{NOBOLD}", lebar_bawah))
        for x in baris_riwayat(sesi, n):
            garis.append(pad + isi_panel(x, lebar_bawah))
        sisa = baris_layar - len(garis)
    if sisa >= 1:
        garis.append(pad + f"{fg(TEKS_REDUP)}{potong(teks_petunjuk(sesi), lebar_bawah)}{RESET}")
    return garis

def frame_terlalu_kecil():
    kol, baris = shutil.get_terminal_size((100, 35))
    return [
        "",
        f"  {BOLD}{fg(AKSEN)}●{NOBOLD} {BOLD}{fg(TEKS)}CaturCLI{RESET}",
        "",
        f"  {BOLD}{fg(EMAS)}{tr('Terminal is too small', 'Terminal terlalu kecil')}{RESET}",
        f"  {fg(TEKS)}{tr('Current size :', 'Ukuran sekarang :')} {kol} x {baris}{RESET}",
        f"  {fg(TEKS)}{tr('Minimum size :', 'Ukuran minimal  :')} 36 x 15 ({tr('mini board', 'papan mini')}){RESET}",
        f"  {fg(TEKS_REDUP)}{tr('36 x 22 for full info; 80 x 24 and 100 x 34 are roomier.', '36 x 22 untuk info lengkap; 80 x 24 dan 100 x 34 lebih lega.')}{RESET}",
        f"  {fg(TEKS_REDUP)}{tr('Enlarge the window or reduce the font —', 'Perbesar jendela atau perkecil font —')}{RESET}",
        f"  {fg(TEKS_REDUP)}{tr('the layout adjusts automatically.', 'tampilan menyesuaikan otomatis.')}{RESET}",
    ]

def render(sesi, overlay=None, sembunyi=None):
    tui.LAYOUT = layout_permainan(sesi)
    if tui.LAYOUT is None:
        tui.TOMBOL_LAYAR = []
        tulis_frame(frame_terlalu_kecil())
        return
    tulis_frame(bangun_frame(sesi, sembunyi), overlay)

def animasikan(sesi, r1, c1, r2, c2, bidak):
    L = layout_permainan(sesi)
    if L is None:
        return
    r1_t, c1_t = ke_tampilan(sesi, r1, c1)
    r2_t, c2_t = ke_tampilan(sesi, r2, c2)
    x1, y1 = L.bx + c1_t * L.cw, L.by + r1_t * L.ch
    x2, y2 = L.bx + c2_t * L.cw, L.by + r2_t * L.ch
    sesi.jejak = {(r1, c1)}
    total = 9
    for step in range(1, total):
        t = step / total
        t = t * t * (3 - 2 * t)
        x = round(x1 + (x2 - x1) * t)
        y = round(y1 + (y2 - y1) * t)
        baris_bidak = baris_sel(bidak, SEL_BG, False, False, L.cw, L.ch)
        overlay = [(y + sub, x, baris_bidak[sub]) for sub in range(L.ch)]
        render(sesi, overlay=overlay, sembunyi=(r1, c1))
        time.sleep(0.02)
