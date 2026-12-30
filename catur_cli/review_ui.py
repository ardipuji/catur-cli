import shutil
import threading
import time
from types import SimpleNamespace

from .engine import (
    _urai_uci, eksekusi_langkah, langkah_sah, notasi_dasar, pulihkan_state, reset_papan,
    simpan_state,
)

from .game import (
    bangun_header, bar_pemain, buat_snapshot_riwayat, frame_terlalu_kecil,
    hitung_skak_pos,
)

from .tui import (
    AKSEN, BOLD, EMAS, NOBOLD, PANEL_BG2, PENGATURAN,
    PUTIH_FG, RESET, SEL_BG, TEKS, TEKS_REDUP, TEMA, TRACK_BAR, _bar_progres,
    _baris_tombol, _set_progres, _susun_tombol, baca_input_event, bangun_papan,
    baris_huruf, baris_sel, bg, bungkus_teks, cek_tombol, fg, hitung_layout, isi_ke,
    isi_panel, ke_tampilan, layar_kartu, lebar_kartu, panjang_terlihat, papan_terbalik,
    potong, terjemahkan_input, tulis_frame,
)

from .i18n import tr

from . import ml as ml_mod
from . import review as review_mod

from . import engine
from . import tui

RATING_ULASAN = {
    'brilliant':  ('!!', 'BRILLIANT', (27, 172, 166),  (255, 255, 255)),
    'great':      ('!', 'GREAT',      (92, 139, 176),  (255, 255, 255)),
    'book':       ('B', 'BOOK', (168, 136, 101), (255, 255, 255)),
    'best':       ('★', 'BEST',       (129, 182, 76),  (255, 255, 255)),
    'excellent':  ('+', 'EXCELLENT', (150, 188, 75),  (255, 255, 255)),
    'good':       ('✓', 'GOOD',       (119, 156, 100), (255, 255, 255)),
    'inaccuracy': ('?!', 'INACCURACY',(232, 176, 28),  (255, 255, 255)),
    'mistake':    ('?', 'MISTAKE',    (230, 130, 44),  (255, 255, 255)),
    'blunder':    ('??', 'BLUNDER',   (224, 58, 48),   (255, 255, 255)),
}

FRASA_ULASAN = {
    'brilliant': 'brilliant move', 'great': 'great move', 'book': 'book move',
    'best': 'best move', 'excellent': 'excellent', 'good': 'good move',
    'inaccuracy': 'inaccuracy', 'mistake': 'mistake', 'blunder': 'blunder',
}

FRASA_ULASAN_ID = {
    'brilliant': 'langkah brilian', 'great': 'langkah hebat', 'book': 'langkah buku',
    'best': 'langkah terbaik', 'excellent': 'sangat bagus', 'good': 'langkah bagus',
    'inaccuracy': 'kurang akurat', 'mistake': 'kesalahan', 'blunder': 'blunder',
}

NAMA_RATING_ID = {
    'brilliant': 'BRILIAN', 'great': 'HEBAT', 'book': 'BUKU', 'best': 'TERBAIK',
    'excellent': 'SANGAT BAGUS', 'good': 'BAGUS', 'inaccuracy': 'KURANG AKURAT',
    'mistake': 'KESALAHAN', 'blunder': 'BLUNDER',
}

def nama_rating(kode):
    _, nama, _, _ = RATING_ULASAN.get(kode, RATING_ULASAN['good'])
    return tr(nama, NAMA_RATING_ID.get(kode, nama))

KODE_TITIK = ('brilliant', 'great', 'inaccuracy', 'mistake', 'blunder')

GRAFIK_TERANG = (232, 232, 232)
GRAFIK_GELAP = (52, 55, 64)
GRAFIK_TENGAH = (112, 116, 128)

def kotak_ikon(kode):
    _, _, warna, warna_fg = RATING_ULASAN.get(kode, RATING_ULASAN['good'])
    return f"{bg(warna)}{BOLD}{fg(warna_fg)}{tui.ikon_piksel(kode)[0]}{NOBOLD}{RESET}"

def chip_rating(kode):
    _, _, warna, warna_fg = RATING_ULASAN.get(kode, RATING_ULASAN['good'])
    return (f"{bg(warna)}{BOLD}{fg(warna_fg)}{tui.ikon_piksel(kode)[0]}"
            f"{nama_rating(kode)} {NOBOLD}{RESET}")

class Ulasan:
    def __init__(self, sesi, progress=None):
        self.sesi = sesi
        self.mode = sesi.mode
        self.warna_kamu = sesi.warna_kamu
        self.nama_lawan = sesi.nama_lawan
        self.riwayat = list(sesi.riwayat)
        self.snapshots = buat_snapshot_riwayat(self.riwayat)
        self.total = len(self.snapshots) - 1
        self.riwayat = self.riwayat[:self.total]
        self.ratings = review_mod.analisis_riwayat(self.snapshots, progress=progress)

        self.total = min(self.total, len(self.ratings))
        self.riwayat = self.riwayat[:self.total]
        self.snapshots = self.snapshots[:self.total + 1]
        self.indeks = 0
        self.saran = False
        self.akurasi_putih = review_mod._akurasi_ulasan(self.ratings, 'putih')
        self.akurasi_hitam = review_mod._akurasi_ulasan(self.ratings, 'hitam')
        self.ringkasan_putih = review_mod._ringkasan_ulasan(self.ratings, 'putih')
        self.ringkasan_hitam = review_mod._ringkasan_ulasan(self.ratings, 'hitam')

    def rating_aktif(self):
        if self.indeks <= 0 or self.indeks > len(self.ratings):
            return None
        return self.ratings[self.indeks - 1]

def sesi_pratinjau(u, sebelum=False):
    snap = u.snapshots[u.indeks - 1 if sebelum else u.indeks]
    pulihkan_state(snap['state'])
    jejak = set()
    urai = u.snapshots[u.indeks].get('urai')
    if urai:
        jejak = {(urai[0], urai[1]), (urai[2], urai[3])}
    f = SimpleNamespace(
        mode=u.mode, warna_kamu=u.warna_kamu, nama_lawan=u.nama_lawan,
        level=1, nama_level=tr("REVIEW", "ULASAN"), kode_room=None, id_pemain=None,
        riwayat=u.riwayat[:u.indeks], tangkap_putih=list(snap['tp']),
        tangkap_hitam=list(snap['th']), giliran='selesai', selesai=True,
        pemenang=None, batas_menit=0, sisa_putih=0.0, sisa_hitam=0.0,
        jalan_sejak=0.0, terpilih=None, langkah_valid=set(), jejak=jejak,
        skak_pos=hitung_skak_pos(), pakai_kursor=False, kursor=(7, 4),
        tertunda=None, undo=[], revisi=0,
    )
    f.status = (tr("Game review", "Ulasan permainan"), 'info')
    f.status_sebelum = f.status
    return f

def _bagian_riwayat_ulasan(u, i, lebar_nota):
    kode = u.ratings[i]['kode'] if i < len(u.ratings) else 'good'
    nota = f"{potong(u.riwayat[i], lebar_nota):<{lebar_nota}}"
    if i == u.indeks - 1:
        nota = f"{bg(GRAFIK_TENGAH)}{BOLD}{fg(PUTIH_FG)}{nota}{NOBOLD}{RESET}"
    else:
        nota = f"{fg(TEKS)}{nota}{RESET}"
    return f"{kotak_ikon(kode)} {nota}"

def baris_riwayat_ulasan(u, jumlah, lebar_nota=6):
    if jumlah <= 0 or not u.riwayat:
        return []
    out = []
    for i in range(0, len(u.riwayat), 2):
        kiri = _bagian_riwayat_ulasan(u, i, lebar_nota)
        kanan = (_bagian_riwayat_ulasan(u, i + 1, lebar_nota)
                 if i + 1 < len(u.riwayat) else "")
        out.append(f"{i // 2 + 1:>2}. {kiri} {kanan}")
    if jumlah >= len(out):
        return out

    aktif = max(0, (u.indeks - 1) // 2) if u.indeks > 0 else 0
    mulai = max(0, min(len(out) - jumlah, aktif - jumlah // 2))
    return out[mulai:mulai + jumlah]

def _nilai_teks(r):
    ev = r.get('eval_putih', 0.0)
    if r.get('mate') or abs(ev) >= 99.0:
        return "-M" if ev < 0 else "+M"
    return f"{ev:+.2f}"

def _satu_nilai(ev):
    if abs(ev) >= 99.0:
        return "-M" if ev < 0 else "+M"
    return f"{ev:+.2f}"

def _nilai_gerak_teks(r):
    if not r:
        return "0.00"
    sebelum = r.get('eval_sebelum', r.get('eval_putih', 0.0))
    sesudah = r.get('eval_putih', 0.0)
    return f"{_satu_nilai(sebelum)}→{_satu_nilai(sesudah)}"

KODE_PANAH_KOREKSI = ('inaccuracy', 'mistake', 'blunder')

def _panah_koreksi(r):
    if not r or r.get('kode') not in KODE_PANAH_KOREKSI:
        return None
    terbaik = r.get('terbaik')
    dimainkan = r.get('dimainkan_urai')
    if not terbaik or not dimainkan:
        return None
    if tuple(terbaik[:4]) == tuple(dimainkan[:4]):
        return None
    return tuple(terbaik[:4])

def _info_ulasan(u):
    r = u.rating_aktif()
    if not r:
        return tr(" Start of game — press → to start.",
                  " Awal permainan — tekan → untuk mulai."), None
    by = tr("WHITE", "PUTIH") if r['oleh'] == 'putih' else tr("BLACK", "HITAM")
    return (f" {fg(TEKS_REDUP)}{tr('Move ', 'Langkah ')}{RESET}{BOLD}{fg(TEKS)}"
            f"{u.indeks}/{u.total}{RESET}  {fg(TEKS_REDUP)}· {by}{RESET}",
            r)

def animasikan_ulasan(u, mundur=False):
    urai = u.snapshots[u.indeks].get('urai') if u.indeks > 0 else None
    L = layout_ulasan()
    if not urai or L is None:
        return
    r1, c1, r2, c2 = urai[:4]
    saran_asli = u.saran
    u.saran = False
    f = sesi_pratinjau(u, sebelum=True)
    bidak = engine.papan[r1][c1]
    if bidak != '.':
        gerak = [(bidak, (r1, c1), (r2, c2))]
        if bidak.lower() == 'k' and abs(c2 - c1) == 2:
            asal, tuju = (7, 5) if c2 > c1 else (0, 3)
            gerak.append((engine.papan[r1][asal], (r1, asal), (r1, tuju)))
        total = 9
        for step in range(1, total):
            t = step / total
            t = t * t * (3 - 2 * t)
            if mundur:
                t = 1 - t
            overlay = []
            for b, a, z in gerak:
                ay, ax = ke_tampilan(f, *a)
                zy, zx = ke_tampilan(f, *z)
                x = round(L.bx + (ax + (zx - ax) * t) * L.cw)
                y = round(L.by + (ay + (zy - ay) * t) * L.ch)
                sel = baris_sel(b, SEL_BG, False, False, L.cw, L.ch)
                overlay += [(y + sub, x, sel[sub]) for sub in range(L.ch)]
            render_ulasan(u, overlay, sembunyi=[a for _, a, _ in gerak])
            time.sleep(0.025)
    u.saran = saran_asli

def _maju_ulasan(u):
    if u.saran:
        u.saran = False
        animasikan_ulasan(u)
    elif u.indeks < u.total:
        u.indeks += 1
        if _panah_koreksi(u.rating_aktif()):
            u.saran = True
        else:
            animasikan_ulasan(u)

def _mundur_ulasan(u):
    if u.saran:
        u.saran = False
        u.indeks -= 1
    elif u.indeks > 0:
        animasikan_ulasan(u, mundur=True)
        if _panah_koreksi(u.rating_aktif()):
            u.saran = True
        else:
            u.indeks -= 1

def _lompat_ulasan(u, indeks):
    u.indeks = indeks
    u.saran = False

def mainkan_ulasan(sesi):
    cadangan = simpan_state()
    status_asli = sesi.status
    try:
        u = getattr(sesi, '_ulasan_cache', None)
        if u is None:
            tui.TOMBOL_LAYAR = []
            progres = {'persen': 0, 'status': tr('Preparing...', 'Menyiapkan...'), 'selesai': False,
                       'ok': True, 'pesan': None, 'ulasan': None}
            def _worker_analisis():
                try:
                    def _cb(done, total):
                        if total and total > 0:
                            pct = int(done / total * 95)
                            _set_progres(progres, pct,
                                         tr(f"Rating move {done}/{total}...",
                                            f"Menilai langkah {done}/{total}..."))
                    u_baru = Ulasan(sesi, progress=_cb)
                    progres['ulasan'] = u_baru
                    _set_progres(progres, 100, tr("Done", "Selesai"))
                    progres['ok'] = True
                except Exception as e:
                    progres['ok'] = False
                    progres['pesan'] = str(e)
                finally:
                    progres['selesai'] = True
            threading.Thread(target=_worker_analisis, daemon=True).start()
            tayang = 0.0
            while True:
                selesai = bool(progres.get('selesai'))
                target = int(progres.get('persen') or 0)
                if tayang < target:
                    tayang = min(target, tayang + 4)
                elif not selesai and target >= 95:
                    tayang = min(99.0, tayang + 0.08)
                persen = int(tayang)
                status = str(progres.get('status') or tr('Preparing...', 'Menyiapkan...'))
                W, _ = lebar_kartu(62)
                dalam = W - 2
                lebar_bar = max(6, dalam - 8)
                baris_bar = (f"  {_bar_progres(persen, lebar_bar)} "
                             f"{BOLD}{fg(TEKS)}{persen:>3}%{NOBOLD}{RESET}")
                mesin = tr("built-in Python engine", "mesin Python bawaan")
                isi = [
                    f"{BOLD}{fg(EMAS)}{tr('Analyzing game...', 'Menganalisis permainan...')}{RESET}",
                    "",
                    f"{fg(TEKS)}{tr('Rating every move like a top chess app.', 'Menilai setiap langkah seperti aplikasi catur besar.')}{RESET}",
                    f"{fg(TEKS_REDUP)}{tr(f'Engine: {mesin}. Please wait a moment.', f'Mesin: {mesin}. Mohon tunggu sebentar.')}{RESET}",
                    "",
                    f"{fg(TEKS)}{potong(status, max(8, dalam - 4))}{RESET}",
                    "",
                    baris_bar,
                    "",
                ]
                tulis_frame(layar_kartu(isi, tr("Review", "Ulasan"), lebar_maks=62))
                if selesai:
                    time.sleep(0.3)
                    break
                baca_input_event(timeout=0.08)
            if not progres.get('ok'):
                sesi.set(progres.get('pesan') or tr("Failed to analyze this game. Try again.",
                                                                 "Gagal menganalisis permainan ini. Coba lagi."), 'bad')
                return
            u = progres['ulasan']
            sesi._ulasan_cache = u
        if u.total <= 0:
            sesi.set(tr("No moves to review yet.", "Belum ada langkah yang bisa diulas."), 'warn')
            return
        sesi.set(tr("Review mode — step through moves with ←/→.",
                    "Mode ulasan — putar langkah dengan ←/→."), 'info')
        while True:
            render_ulasan(u)
            tipe, nilai = terjemahkan_input(*baca_input_event())
            if tipe == 'RESIZE':
                continue

            aksi = cek_tombol(*nilai) if tipe == 'MOUSE' else None
            if tipe == 'KEY':
                if nilai in ('q', 'ESC', 'm', 'QUIT'):
                    return
                elif nilai in ('LEFT', 'a', 'p'):
                    _mundur_ulasan(u)
                elif nilai in ('RIGHT', 'd', 'n', ' '):
                    _maju_ulasan(u)
                elif nilai in ('r', 'HOME', 'b'):
                    _lompat_ulasan(u, 0)
                elif nilai in ('END', 'e'):
                    _lompat_ulasan(u, u.total)
                elif nilai == 't':
                    PENGATURAN['tema'] = (PENGATURAN['tema'] + 1) % len(TEMA)
            elif tipe == 'MOUSE':
                if aksi == 'ul_sebelum':
                    _mundur_ulasan(u)
                elif aksi == 'ul_sesudah':
                    _maju_ulasan(u)
                elif aksi == 'ul_awal':
                    _lompat_ulasan(u, 0)
                elif aksi == 'ul_akhir':
                    _lompat_ulasan(u, u.total)
                elif aksi == 'tema':
                    PENGATURAN['tema'] = (PENGATURAN['tema'] + 1) % len(TEMA)
                elif aksi == 'menu':
                    return
    finally:
        pulihkan_state(cadangan)
        sesi.skak_pos = hitung_skak_pos()
        sesi.status = status_asli

def _snapshot_dari_uci(daftar_uci):
    cadangan = simpan_state()
    snapshots = []
    try:
        reset_papan()
        snapshots.append({
            'state': simpan_state(), 'tp': [], 'th': [],
            'urai': None, 'oleh': None,
        })
        for i, uci in enumerate(daftar_uci):
            urai = _urai_uci(uci)
            if not urai:
                break
            r1, c1, r2, c2, promosi = urai
            putih = (i % 2 == 0)
            if not (0 <= r1 <= 7 and 0 <= c1 <= 7 and 0 <= r2 <= 7
                    and 0 <= c2 <= 7):
                break
            if engine.papan[r1][c1] == '.' or not langkah_sah(r1, c1, r2, c2, putih):
                break
            bidak = engine.papan[r1][c1]
            tangkap = engine.papan[r2][c2]
            if bidak.lower() == 'p' and c1 != c2 and tangkap == '.':
                tangkap = engine.papan[r1][c2]
            nota = notasi_dasar(r1, c1, r2, c2, bidak, tangkap, promosi)
            eksekusi_langkah(r1, c1, r2, c2, promosi)
            tp = list(snapshots[-1]['tp'])
            th = list(snapshots[-1]['th'])
            if tangkap != '.':
                (tp if bidak.isupper() else th).append(tangkap)
            snapshots.append({
                'state': simpan_state(), 'tp': tp, 'th': th,
                'urai': urai, 'oleh': 'putih' if putih else 'hitam',
                'nota': nota,
            })
    finally:
        pulihkan_state(cadangan)
    return snapshots

def kalibrasi_ulasan(model=None, maks_game=6):
    m = model if model is not None else ml_mod.muat_model()
    ul = m.setdefault('ulasan', dict(ml_mod.AMBANG_ULASAN_DEFAULT))
    if not isinstance(ul, dict):
        ul = dict(ml_mod.AMBANG_ULASAN_DEFAULT)
        m['ulasan'] = ul
    sudah = {str(x) for x in (ul.get('game_terlatih') or [])}
    kandidat = []
    for g in ml_mod.baca_game_lokal():
        gid = str(g.get('id', '') or '')
        if not gid or gid in sudah:
            continue
        daftar = str(g.get('langkah', '')).split()
        if not (8 <= len(daftar) <= 120):
            continue
        try:
            ts = float(g.get('ts', 0.0) or 0.0)
        except (TypeError, ValueError):
            ts = 0.0
        kandidat.append((ts, gid, daftar))
    kandidat.sort(key=lambda x: x[0], reverse=True)
    hasil = {'dikalibrasi': 0, 'langkah': 0}
    if not kandidat:
        return hasil

    losses = []
    dipakai = []
    for _ts, gid, daftar in kandidat[:max(1, int(maks_game))]:
        snaps = _snapshot_dari_uci(daftar)
        if len(snaps) < 5:
            continue
        try:
            ratings = review_mod.analisis_riwayat(snaps)
        except Exception:
            ratings = []
        if not ratings:
            continue
        dipakai.append(gid)
        for r in ratings:
            losses.append(max(0.0, float(r.get('loss_wp', 0.0) or 0.0)))
    if len(losses) < 120:
        return {'dikalibrasi': 0, 'langkah': len(losses)}

    losses.sort()

    def kuantil(p):
        idx = max(0, min(len(losses) - 1, int(round(p * (len(losses) - 1)))))
        return float(losses[idx])

    amatan = {
        't_excellent': kuantil(0.675),
        't_good': kuantil(0.835),
        't_inaccuracy': kuantil(0.925),
        't_mistake': kuantil(0.975),
    }
    w = min(0.35, len(losses) / float(len(losses) + 500.0))
    for k, v_obs in amatan.items():
        d = float(ml_mod.AMBANG_ULASAN_DEFAULT[k])
        ul[k] = (1.0 - w) * d + w * v_obs
    ul['versi_ulasan'] = ml_mod.VERSI_ULASAN
    ul['n_game'] = int(ul.get('n_game', 0) or 0) + len(dipakai)
    ul['n_langkah'] = int(ul.get('n_langkah', 0) or 0) + len(losses)
    gt = list(ul.get('game_terlatih') or [])
    gt.extend(dipakai)
    ul['game_terlatih'] = gt[-1000:]
    m['ulasan'] = ml_mod._normalisasi_ulasan(ul)
    hasil.update({
        'dikalibrasi': len(dipakai),
        'langkah': len(losses),
        'ambang': {
            k: round(float(m['ulasan'].get(k, 0.0)), 2)
            for k in ('t_excellent', 't_good', 't_inaccuracy', 't_mistake')
        },
    })
    return hasil

def bar_nilai_lebar(eval_putih, lebar):
    lebar = max(4, lebar)
    cp = max(-800.0, min(800.0, float(eval_putih) * 100.0))
    n = int(round((cp + 800.0) / 1600.0 * lebar))
    n = max(0, min(lebar, n))
    return f"{fg(PUTIH_FG)}{'█' * n}{fg(TRACK_BAR)}{'█' * (lebar - n)}{RESET}"

def tombol_ulasan(lebar_bawah):
    if lebar_bawah >= 56:
        nav = [(tr("◀ PREV", "◀ SEBELUM"), 'ul_sebelum', AKSEN),
               (tr("NEXT ▶", "SESUDAH ▶"), 'ul_sesudah', AKSEN)]
    else:
        nav = [("◀", 'ul_sebelum', AKSEN), ("▶", 'ul_sesudah', AKSEN)]
    if lebar_bawah >= 56:
        utilitas = [(tr("START", "AWAL"), 'ul_awal', PANEL_BG2),
                    (tr("END", "AKHIR"), 'ul_akhir', PANEL_BG2),
                    (tr("THEME", "TEMA"), 'tema', PANEL_BG2),
                    ("MENU", 'menu', EMAS)]
    else:
        utilitas = [(tr("START", "AWAL"), 'ul_awal', PANEL_BG2),
                    (tr("END", "AKHIR"), 'ul_akhir', PANEL_BG2),
                    (tr("THEME", "TEMA"), 'tema', PANEL_BG2), ("MENU", 'menu', EMAS)]
    return nav + utilitas

def layout_ulasan():
    L = hitung_layout(7)
    if L is None:
        return None
    lebar_bawah = L.bw if L.nama == 'tegak' else L.bw + L.gap + L.pw
    n_tombol = len(_susun_tombol(tombol_ulasan(lebar_bawah), lebar_bawah))
    if n_tombol > 1:
        L = hitung_layout(6 + n_tombol)
    if L is not None and L.nama == 'lebar':
        M = hitung_layout(5 + n_tombol)
        if M is not None and M.nama == 'lebar':
            lebar_baru = M.bw + M.gap + M.pw
            if len(_susun_tombol(tombol_ulasan(lebar_baru), lebar_baru)) <= n_tombol:
                L = M
    return L

def _status_ulasan(u, lebar):
    l1, r = _info_ulasan(u)
    if r:
        teks = f"{l1}  {chip_rating(r['kode'])}"
        if u.saran:
            nota = u.riwayat[u.indeks - 1]
            for ket in (tr(f"  suggestion before {nota}", f"  saran sebelum {nota}"),
                        tr("  (suggestion)", "  (saran)"), tr(" suggestion", " saran")):
                if panjang_terlihat(teks + ket) <= lebar:
                    teks += f"{NOBOLD}{fg(EMAS)}{ket}"
                    break
    else:
        teks = l1
    return isi_panel(f"{BOLD}{teks}", lebar, PANEL_BG2)

def _chip_nilai(ev):
    latar, huruf = ((235, 235, 235), (20, 20, 20)) if ev >= 0 else ((24, 24, 24), (240, 240, 240))
    return f"{bg(latar)}{BOLD}{fg(huruf)} {_satu_nilai(ev)} {NOBOLD}{RESET}"

def grafik_nilai(u, lebar, tinggi):
    daftar = u.ratings[:u.total]
    nilai = [0.0] + [max(-100.0, min(100.0, float(r.get('eval_putih', 0.0))))
                     for r in daftar]
    akhir = len(nilai) - 1
    if akhir <= 0 or tinggi <= 0:
        return []
    piksel = 2 * tinggi
    titik = {}
    for i, r in enumerate(daftar):
        if r.get('kode') in KODE_TITIK:
            titik[round((i + 1) * (lebar - 1) / akhir)] = RATING_ULASAN[r['kode']][2]
    kursor = round(u.indeks * (lebar - 1) / akhir) if u.indeks > 0 else None
    kolom = []
    for x in range(lebar):
        posisi = x * akhir / (lebar - 1)
        a = int(posisi)
        b = min(akhir, a + 1)
        ev = nilai[a] + (nilai[b] - nilai[a]) * (posisi - a)
        isi = int(round((0.5 + 0.5 * ev / (abs(ev) + 3.0)) * piksel))
        warna = [GRAFIK_GELAP] * (piksel - isi) + [GRAFIK_TERANG] * isi
        if warna[piksel // 2] == GRAFIK_GELAP:
            warna[piksel // 2] = GRAFIK_TENGAH
        if x == kursor:
            kode = daftar[u.indeks - 1].get('kode')
            warna = [RATING_ULASAN.get(kode, RATING_ULASAN['good'])[2]] * piksel
        elif x in titik:
            y = max(0, min(piksel - 2, piksel - isi - 1))
            warna[y] = warna[y + 1] = titik[x]
        kolom.append(warna)
    hasil = []
    for y in range(0, piksel, 2):
        s = ""
        for warna in kolom:
            if warna[y] == warna[y + 1]:
                s += f"{bg(warna[y])} "
            else:
                s += f"{fg(warna[y])}{bg(warna[y + 1])}▀"
        hasil.append(s + RESET)
    return hasil

def _angka_akurasi(nilai):
    if nilai is None:
        return "—"
    teks = f"{nilai}"
    return teks if len(teks) <= 5 else f"{float(nilai):.0f}"

def _tabel_ringkasan(u, lebar):
    jumlah = {}
    for r in u.ratings[:u.total]:
        kunci_ = (r.get('kode'), r.get('oleh'))
        jumlah[kunci_] = jumlah.get(kunci_, 0) + 1
    lebar_nama = min(16, max(10, lebar - 16))
    sela = " " if lebar >= lebar_nama + 16 else ""

    def deret(label, kiri, tengah, kanan):
        return (f"{fg(TEKS)}{label:<{lebar_nama}}{kiri}{sela}{tengah}{sela}"
                f"{kanan}{RESET}")

    kepala = deret("", f"{BOLD}{fg(TEKS)}{tr('White', 'Putih'):^5}", " " * 3,
                   f"{tr('Black', 'Hitam'):^5}{NOBOLD}")
    akurasi = deret(
        tr("Accuracy", "Akurasi"),
        f"{bg((235, 235, 235))}{BOLD}{fg((20, 20, 20))}"
        f"{_angka_akurasi(u.akurasi_putih):^5}{NOBOLD}{RESET}",
        " " * 3,
        f"{bg((48, 46, 43))}{BOLD}{fg(PUTIH_FG)}"
        f"{_angka_akurasi(u.akurasi_hitam):^5}{NOBOLD}{RESET}")
    daftar = []
    for kode, (_, nama, warna, _) in RATING_ULASAN.items():
        sisi = [jumlah.get((kode, w), 0) for w in ('putih', 'hitam')]
        angka = [f"{BOLD}{fg(warna if n else TEKS_REDUP)}{n:^5}{NOBOLD}" for n in sisi]
        daftar.append((any(sisi), deret(nama_rating(kode).capitalize(), angka[0],
                                        kotak_ikon(kode), angka[1])))
    return kepala, akurasi, daftar

def _isi_ringkasan(u, lebar, tinggi, x0, y0):
    kepala, akurasi, daftar = _tabel_ringkasan(u, lebar)
    sisa = tinggi - 4
    if sisa >= len(daftar):
        rincian = [b for _, b in daftar]
    else:
        rincian = [b for ada, b in daftar if ada][:max(0, sisa)]
    sisa -= len(rincian)
    tinggi_grafik = 4 if sisa >= 7 else (3 if sisa >= 3 else 0)
    grafik = grafik_nilai(u, lebar, tinggi_grafik)
    sisa -= len(grafik)
    jeda = [[""] if sisa > i else [] for i in range(3)]
    isi = ([f"{BOLD}{fg(AKSEN)}{tr('GAME REVIEW', 'ULASAN PERMAINAN')}{NOBOLD}{RESET}"] + jeda[2] + grafik
           + jeda[0] + [kepala, akurasi] + rincian + jeda[1])
    label_mulai = tr('▶ START REVIEW', '▶ MULAI ULASAN')
    tombol = [(f"{label_mulai:^{lebar - 2}}", 'ul_sesudah', (129, 182, 76))]
    isi.append(_baris_tombol(tombol, x0, y0 + len(isi)))
    return isi

def _isi_langkah(u, r, lebar, tinggi):
    kode = r['kode'] if r['kode'] in RATING_ULASAN else 'good'
    warna = RATING_ULASAN[kode][2]
    frasa = tr(FRASA_ULASAN[kode], FRASA_ULASAN_ID[kode])
    nota = u.riwayat[u.indeks - 1]
    nilai = _chip_nilai(r.get('eval_putih', 0.0))
    by = tr("White", "Putih") if r['oleh'] == 'putih' else tr("Black", "Hitam")
    judul = (f"{BOLD}{fg(AKSEN)}{tr('REVIEW', 'ULASAN')}{NOBOLD}{RESET}  "
             f"{fg(TEKS_REDUP)}{by} · {u.indeks}/{u.total}{RESET}")

    awal = f"{kotak_ikon(kode)} {BOLD}{fg(TEKS)}{nota}{NOBOLD}{RESET}"
    ekor = (f"{fg(TEKS_REDUP)}{tr('is ', 'adalah ')}{BOLD}{fg(warna)}{frasa}"
            f"{NOBOLD}{RESET}")
    satu = f"{awal} {ekor}"
    if panjang_terlihat(satu) + panjang_terlihat(nilai) < lebar:
        kartu = [satu]
    else:
        kartu = [awal, f"    {ekor}"]
    kartu[0] += " " * max(1, lebar - panjang_terlihat(kartu[0])
                          - panjang_terlihat(nilai)) + nilai

    uraian = [f"{fg(TEKS)}{b}{RESET}"
              for b in bungkus_teks(r.get('penjelasan', ''), lebar)[:3] if b]
    terbaik = str(r.get('best', ''))
    saran = []
    if terbaik and terbaik != nota and kode not in ('brilliant', 'great', 'book', 'best'):
        saran = [f"{kotak_ikon('best')} {fg(TEKS_REDUP)}{tr('Best: ', 'Terbaik: ')}{BOLD}{fg(TEKS)}"
                 f"{potong(terbaik, lebar - 14)}{NOBOLD}{RESET}"]
    ide = []
    if r.get('ide'):
        ide = [f"{fg(TEKS_REDUP)}{tr('Idea: ', 'Ide: ')}{fg(TEKS)}{potong(r['ide'], lebar - 5)}{RESET}"]

    sisa = tinggi - 1 - len(kartu)
    pendek = uraian[:max(0, min(2, sisa))]
    sisa -= len(pendek)
    saran = saran[:max(0, sisa)]
    sisa -= len(saran)
    tinggi_grafik = 0
    if sisa >= 4:
        tinggi_grafik = 3
        sisa -= 4
    pakai_daftar = sisa >= 3
    if pakai_daftar:
        sisa -= 3
    if len(uraian) > len(pendek) and sisa > 0:
        pendek = uraian
        sisa -= 1
    ide = ide[:max(0, sisa)]
    sisa -= len(ide)
    jeda_atas = [""] if sisa > 0 else []
    sisa -= len(jeda_atas)
    if tinggi_grafik and sisa > 0:
        tinggi_grafik = 4
        sisa -= 1

    isi = [judul] + jeda_atas + kartu + pendek + saran + ide
    if tinggi_grafik:
        isi += [""] + grafik_nilai(u, lebar, tinggi_grafik)
    if pakai_daftar:
        lebar_nota = max(4, min(9, (lebar - 15) // 2))
        isi += ["", f"{BOLD}{fg(AKSEN)}{tr('MOVES', 'LANGKAH')}{NOBOLD}{RESET}"]
        isi += baris_riwayat_ulasan(u, sisa + 1, lebar_nota)
    return isi

def bangun_panel_ulasan(u, pw, tinggi, x0=1, y0=2):
    lebar = pw - 4
    r = u.rating_aktif()
    if r:
        isi = _isi_langkah(u, r, lebar, tinggi)
    else:
        isi = _isi_ringkasan(u, lebar, tinggi, x0 + 2, y0)
    isi += [""] * max(0, tinggi - len(isi))
    return [isi_panel("  " + b, pw) for b in isi[:tinggi]]

def bangun_frame_ulasan(u, sembunyi=()):
    tui.TOMBOL_LAYAR = []
    assert tui.LAYOUT is not None
    L = tui.LAYOUT
    kol, baris_layar = shutil.get_terminal_size((100, 35))
    r = u.rating_aktif()
    panah = _panah_koreksi(r) if u.saran else None

    f = sesi_pratinjau(u, sebelum=u.saran or bool(sembunyi))
    lencana = None
    if r and not sembunyi:
        r1, c1, r2, c2 = u.snapshots[u.indeks]['urai'][:4]
        warna = RATING_ULASAN.get(r['kode'], RATING_ULASAN['good'])[2]
        lencana = ((r1, c1) if u.saran else (r2, c2)) + (r['kode'], warna)
        f.warna_jejak = warna
    terbalik = papan_terbalik(f)
    pad = " " * (L.x0 - 1)
    lebar_bawah = L.bw if L.nama == 'tegak' else L.bw + L.gap + L.pw
    lawan = "Bot" if u.mode == 'bot' else potong(str(u.nama_lawan), 12)

    def teks_akurasi(putih):
        a = u.akurasi_putih if putih else u.akurasi_hitam
        if a is None:
            return ""
        return f"{fg(TEKS_REDUP)}{tr('Accuracy ', 'Akurasi ')}{BOLD}{fg(TEKS)}{a}%{NOBOLD}{RESET}"

    garis = [bangun_header(
        f, kol, sub=tr("Game review", "Ulasan permainan"),
        kanan=(f"{fg(TEKS_REDUP)}{tr('Move ', 'Langkah ')}{BOLD}{fg(TEKS)}"
               f"{u.indeks}/{u.total}{NOBOLD}{RESET}"))]

    kiri = [bar_pemain(f, terbalik, L.bw, kanan=teks_akurasi(terbalik), nama_lawan=lawan)]
    kiri += bangun_papan(f, sembunyi, panah=panah, lencana=lencana)
    kiri.append(isi_ke(baris_huruf(terbalik), L.bw))
    kiri.append(bar_pemain(f, not terbalik, L.bw, kanan=teks_akurasi(not terbalik),
                           nama_lawan=lawan))
    eval_putih = r['eval_putih'] if r else 0.0
    nilai_teks = _nilai_gerak_teks(r) if r else "0.00"

    if L.nama == 'lebar':
        panel = bangun_panel_ulasan(u, L.pw, len(kiri), L.x0 + L.bw + L.gap, 2)
        for a, b in zip(kiri, panel):
            garis.append(pad + a + " " * L.gap + b)
    else:
        for a in kiri:
            garis.append(pad + a)

    baris_tombol = _susun_tombol(tombol_ulasan(lebar_bawah), lebar_bawah)
    if L.nama == 'tegak':
        garis.append(pad + _status_ulasan(u, lebar_bawah))
    sisa = baris_layar - len(garis) - len(baris_tombol)
    if L.nama == 'tegak' and sisa > 0:
        teks_nilai = (f" {fg(TEKS_REDUP)}{tr('Eval ', 'Nilai ')}{BOLD}{fg(TEKS)}{nilai_teks}"
                      f"{NOBOLD}{RESET} ")
        lebar_bar = max(4, lebar_bawah - panjang_terlihat(teks_nilai) - 2)
        ekstra = [teks_nilai + bar_nilai_lebar(eval_putih, lebar_bar) + RESET]
        if r:
            ekstra += [
                f" {fg(TEKS_REDUP)}{r['penjelasan']}{RESET}",
                f" {fg(TEKS_REDUP)}{tr('Idea: ', 'Ide: ')}{RESET}{fg(TEKS)}{r.get('ide', '')}{RESET}",
                f" {fg(TEKS_REDUP)}{tr('Best: ', 'Terbaik: ')}{RESET}{BOLD}{fg(TEKS)}{r['best']}{NOBOLD}",
            ]
        for e in ekstra[:sisa]:
            garis.append(pad + isi_panel(e, lebar_bawah))
    for row in baris_tombol:
        y = len(garis) + 1
        garis.append(pad + isi_ke(_baris_tombol(row, L.x0, y), lebar_bawah))
    if baris_layar - len(garis) >= 1:
        hint = tr('←/→ or A/D to step · R summary · T theme · M menu',
                  '←/→ atau A/D putar · R ringkasan · T tema · M menu')
        if panah:
            tambahan = tr(' · Green arrow = best move', ' · Panah hijau = langkah terbaik')
            if panjang_terlihat(hint + tambahan) <= lebar_bawah:
                hint += tambahan
        garis.append(pad + f"{fg(TEKS_REDUP)}{potong(hint, lebar_bawah)}{RESET}")
    return garis

def render_ulasan(u, overlay=None, sembunyi=()):
    tui.LAYOUT = layout_ulasan()
    if tui.LAYOUT is None:
        tui.TOMBOL_LAYAR = []
        tulis_frame(frame_terlalu_kecil())
        return
    tulis_frame(bangun_frame_ulasan(u, sembunyi), overlay)
