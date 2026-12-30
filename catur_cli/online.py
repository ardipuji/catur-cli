import re
import secrets
import shutil
import time

from .config import (
    GAGAL_FIREBASE, firebase_delete, firebase_get, firebase_patch, firebase_put, simpan_konfig,
)

from .engine import (
    dapatkan_semua_langkah_sah, pulihkan_state, reset_papan, sedang_skak, simpan_state,
)

from .i18n import tr

from .game import (
    Sesi, hitung_skak_pos, kerjakan_langkah, klik_kotak, perlu_konfirmasi, render,
    sisa_waktu,
)

from .ml_cloud import _ml_catat_permainan

from .review_ui import mainkan_ulasan

from .tui import (
    AKSEN, ARAH, BOLD, EMAS, NAMA_IKON, NOBOLD, PENGATURAN, RESET, STATUS_STYLE, TEKS,
    TEKS_REDUP, TEMA, _baris_tombol, baca_input_event, bungkus_teks, cek_tombol, fg,
    glyph, ke_papan, layar_kartu, lebar_kartu, minta_teks, papan_terbalik,
    pesan_sementara, pilih_waktu_room, potong, tengah, terjemahkan_input, tulis_frame,
)

from . import auth as auth_mod
from . import config
from . import engine
from . import tui

POLA_KODE_ROOM = re.compile(r"^[0-9]{6}$")

def valid_kode_room(kode):
    return bool(POLA_KODE_ROOM.match(str(kode)))

def buat_kode_room():
    return f"{secrets.randbelow(900000) + 100000}"

def state_valid(state):
    if not isinstance(state, dict):
        return False
    grid = state.get('grid')
    if not isinstance(grid, list) or len(grid) != 8:
        return False
    for baris in grid:
        if not isinstance(baris, list) or len(baris) != 8:
            return False
        if any(not isinstance(b, str) or len(b) != 1 for b in baris):
            return False
    return all(k in state for k in ('rPG', 'bPKG', 'bPKnG', 'rHG', 'bHKG', 'bHKnG',
                                    'epR', 'epC'))

def ambil_room(kode):
    data = firebase_get(f"rooms/{kode}")
    if data is GAGAL_FIREBASE:
        return None, config.PESAN_GALAT_FIREBASE
    if data is None:
        return None, ""
    if not isinstance(data, dict):
        return None, tr("Invalid room data format.", "Format data room tidak valid.")
    return data, ""

def warna_lawan(sesi):
    return 'hitam' if sesi.warna_kamu == 'putih' else 'putih'

def terapkan_room(sesi, room):
    state = room.get('state')
    if not state_valid(state):
        return False

    pulihkan_state(state)
    sesi.riwayat = [str(x) for x in (room.get('riwayat') or [])]
    sesi.tangkap_putih = [str(x) for x in (room.get('tangkap_putih') or [])]
    sesi.tangkap_hitam = [str(x) for x in (room.get('tangkap_hitam') or [])]
    giliran = room.get('giliran', 'putih')
    sesi.giliran = giliran if giliran in ('putih', 'hitam') else 'putih'
    sesi.selesai = bool(room.get('selesai', False))
    pemenang_room = room.get('pemenang')
    sesi.pemenang = pemenang_room if pemenang_room in ('putih', 'hitam') else None
    try:
        sesi.revisi = int(room.get('revisi', 0) or 0)
    except (TypeError, ValueError):
        sesi.revisi = 0

    waktu = room.get('waktu') or {}
    if isinstance(waktu, dict):
        try:
            menit = int(waktu.get('menit', 0) or 0)
        except (TypeError, ValueError):
            menit = 0
        if menit in (3, 5, 10):
            sesi.batas_menit = menit
        sisa = waktu.get('sisa') or {}
        try:
            sesi.sisa_putih = float(sisa.get('putih', sesi.batas_menit * 60))
            sesi.sisa_hitam = float(sisa.get('hitam', sesi.batas_menit * 60))
        except (TypeError, ValueError, AttributeError):
            sesi.sisa_putih = sesi.sisa_hitam = float(sesi.batas_menit * 60)
        try:
            sesi.jalan_sejak = float(waktu.get('jalan_sejak') or time.time())
        except (TypeError, ValueError):
            sesi.jalan_sejak = time.time()

    pemain = room.get('pemain') or {}
    lawan = pemain.get(warna_lawan(sesi)) or {}
    if isinstance(lawan, dict) and lawan.get('nama'):
        sesi.nama_lawan = str(lawan.get('nama'))
    elif sesi.mode == 'online':
        sesi.nama_lawan = tr("Waiting for opponent", "Menunggu lawan")

    sesi.terpilih = None
    sesi.langkah_valid = set()
    sesi.tertunda = None
    sesi.undo = []
    sesi.jejak = set()
    terakhir = room.get('terakhir') or {}
    if isinstance(terakhir, dict):
        dari, ke = terakhir.get('dari'), terakhir.get('ke')
        if (isinstance(dari, list) and len(dari) == 2 and
                isinstance(ke, list) and len(ke) == 2):
            sesi.jejak = {tuple(dari), tuple(ke)}
    sesi.skak_pos = hitung_skak_pos()

    pesan = room.get('pesan')
    if isinstance(pesan, str) and pesan.strip():
        tipe = room.get('pesan_tipe', 'info')
        if tipe not in STATUS_STYLE:
            tipe = 'info'
        if sesi.selesai:
            if sesi.pemenang:
                tipe = 'ok' if sesi.pemenang == sesi.warna_kamu else 'bad'
            else:
                tipe = 'warn'
        sesi.set(pesan, tipe)
    return True

KUNCI_ROOM = (
    'kode', 'dibuat', 'status', 'pemain', 'giliran', 'revisi', 'state',
    'riwayat', 'tangkap_putih', 'tangkap_hitam', 'selesai', 'pesan',
    'pesan_tipe', 'terakhir', 'waktu', 'pemenang',
)

def _pemain_bersih(pemain):
    hasil = {}
    if isinstance(pemain, dict):
        for warna in ('putih', 'hitam'):
            data = pemain.get(warna)
            if isinstance(data, dict):
                bersih = {k: data[k] for k in ('id', 'nama', 'bergabung') if k in data}
                if bersih:
                    hasil[warna] = bersih
    return hasil

def _room_bersih(room):
    if not isinstance(room, dict):
        return {}
    bersih = {k: room[k] for k in KUNCI_ROOM if k in room}
    if 'pemain' in bersih:
        bersih['pemain'] = _pemain_bersih(bersih['pemain'])
    return bersih

def _kirim_room(sesi, payload):
    if firebase_put(f"rooms/{sesi.kode_room}", payload):
        return True
    if 'pemenang' in payload and config.firebase_ditolak():
        cadangan = dict(payload)
        cadangan.pop('pemenang', None)
        if firebase_put(f"rooms/{sesi.kode_room}", cadangan):
            payload.clear()
            payload.update(cadangan)
            return True
    return False

def _terakhir_bersih(terakhir):
    if not isinstance(terakhir, dict):
        return {}
    return {k: terakhir[k] for k in ('dari', 'ke', 'notasi', 'oleh', 'waktu')
            if k in terakhir}

def _room_dasar(sesi, room, giliran_berikut, selesai, pesan, tipe, terakhir,
                waktu=None, pemenang=None):
    baru = _room_bersih(room)
    if waktu is not None:
        baru['waktu'] = waktu
    if pemenang in ('putih', 'hitam'):
        baru['pemenang'] = pemenang
    else:
        baru.pop('pemenang', None)
    baru.update({
        'state': simpan_state(),
        'riwayat': sesi.riwayat[:],
        'tangkap_putih': sesi.tangkap_putih[:],
        'tangkap_hitam': sesi.tangkap_hitam[:],
        'giliran': giliran_berikut,
        'selesai': bool(selesai),
        'pesan': pesan,
        'pesan_tipe': tipe,
        'terakhir': _terakhir_bersih(terakhir),
        'revisi': int(baru.get('revisi', 0) or 0) + 1,
    })
    return baru

def _snapshot_lokal(sesi):
    return {
        'state': simpan_state(),
        'riwayat': sesi.riwayat[:],
        'tp': sesi.tangkap_putih[:],
        'th': sesi.tangkap_hitam[:],
        'jejak': set(sesi.jejak),
        'giliran': sesi.giliran,
        'selesai': sesi.selesai,
        'sisa_putih': sesi.sisa_putih,
        'sisa_hitam': sesi.sisa_hitam,
        'jalan_sejak': sesi.jalan_sejak,
        'revisi': sesi.revisi,
    }

def _pulihkan_lokal(sesi, s):
    pulihkan_state(s['state'])
    sesi.riwayat = s['riwayat']
    sesi.tangkap_putih = s['tp']
    sesi.tangkap_hitam = s['th']
    sesi.jejak = s['jejak']
    sesi.giliran = s['giliran']
    sesi.selesai = s['selesai']
    sesi.sisa_putih = s['sisa_putih']
    sesi.sisa_hitam = s['sisa_hitam']
    sesi.jalan_sejak = s['jalan_sejak']
    sesi.revisi = s['revisi']
    sesi.terpilih = None
    sesi.langkah_valid = set()
    sesi.skak_pos = hitung_skak_pos()

def lakukan_langkah_online(sesi, r1, c1, r2, c2, promosi='Q'):
    sekarang = time.time()
    if sesi.batas_menit and sesi.giliran in ('putih', 'hitam'):
        sisa_mover = sisa_waktu(sesi, sesi.giliran, sekarang)
        if sisa_mover <= 0:
            selesaikan_waktu_online(sesi)
            return
    else:
        sisa_mover = 0.0

    cadangan = _snapshot_lokal(sesi)
    sesi.terpilih = None
    sesi.langkah_valid = set()
    sesi.skak_pos = set()
    sesi.set(tr("Sending move to Firebase...", "Mengirim langkah ke Firebase..."), 'info')
    render(sesi)

    tangkap, notasi = kerjakan_langkah(sesi, r1, c1, r2, c2, promosi, animasi=False)
    warna_berikut = 'hitam' if engine.papan[r2][c2].isupper() else 'putih'
    if sesi.batas_menit:
        if sesi.giliran == 'putih':
            sesi.sisa_putih = sisa_mover
        else:
            sesi.sisa_hitam = sisa_mover
        sesi.jalan_sejak = time.time()
    putih_berikut = (warna_berikut == 'putih')
    ada_langkah = bool(dapatkan_semua_langkah_sah(putih_berikut))
    skak = sedang_skak(putih_berikut)
    sesi.skak_pos = hitung_skak_pos()

    selesai = False
    pemenang_akhir = None
    if not ada_langkah:
        selesai = True
        sesi.selesai = True
        if skak:
            sesi.riwayat[-1] += '#'
            pemenang_akhir = 'putih' if not putih_berikut else 'hitam'
            pesan = tr(f"CHECKMATE! {pemenang_akhir.upper()} wins.",
                       f"SKAKMAT! {pemenang_akhir.upper()} menang.")
            tipe = 'ok' if pemenang_akhir == sesi.warna_kamu else 'bad'
        else:
            pesan = tr("DRAW (stalemate) — no legal moves.",
                       "REMIS (stalemate) — tidak ada langkah sah.")
            tipe = 'warn'
    else:
        if skak:
            sesi.riwayat[-1] += '+'
            pesan = tr(f"Move {notasi} sent — CHECK! Waiting for opponent.",
                       f"Langkah {notasi} terkirim — SKAK! Menunggu lawan.")
            tipe = 'warn'
        else:
            pesan = tr(f"Move {notasi} sent. Waiting for opponent...",
                       f"Langkah {notasi} terkirim. Menunggu lawan...")
            tipe = 'info'
    tipe_room = 'info' if selesai else tipe
    sesi.pemenang = pemenang_akhir

    room, galat = ambil_room(sesi.kode_room)
    if room is None:
        _pulihkan_lokal(sesi, cadangan)
        sesi.set(galat or tr("Room not found (it may have been deleted).",
                              "Room tidak ditemukan (mungkin sudah dihapus)."), 'bad')
        return

    terakhir = {'dari': [r1, c1], 'ke': [r2, c2], 'notasi': notasi,
                'oleh': sesi.id_pemain, 'waktu': time.time()}
    waktu_payload = None
    if sesi.batas_menit:
        waktu_payload = {
            'menit': sesi.batas_menit,
            'sisa': {'putih': round(sesi.sisa_putih, 3),
                     'hitam': round(sesi.sisa_hitam, 3)},
            'jalan_sejak': sesi.jalan_sejak,
        }
    payload = _room_dasar(sesi, room, warna_berikut, selesai, pesan, tipe_room,
                          terakhir, waktu=waktu_payload,
                          pemenang=pemenang_akhir)
    if not _kirim_room(sesi, payload):
        _pulihkan_lokal(sesi, cadangan)
        sesi.set(tr(f"Failed to send move: {config.PESAN_GALAT_FIREBASE}",
                    f"Gagal mengirim langkah: {config.PESAN_GALAT_FIREBASE}"), 'bad')
        return

    sesi.revisi = payload['revisi']
    if selesai:
        sesi.giliran = 'selesai'
    else:
        sesi.giliran = warna_berikut
    sesi.set(pesan, tipe)
    info_makan = (tr(f" (captured {glyph(tangkap)})", f" (memakan {glyph(tangkap)})")
                  if tangkap != '.' else "")
    if not selesai:
        sesi.set(pesan + info_makan, tipe)

def selesaikan_waktu_online(sesi):
    if sesi.selesai or sesi.giliran not in ('putih', 'hitam'):
        return

    room, galat = ambil_room(sesi.kode_room)
    if room is not None:
        try:
            revisi_room = int(room.get('revisi', 0) or 0)
        except (TypeError, ValueError):
            revisi_room = 0
        if revisi_room > sesi.revisi and terapkan_room(sesi, room):
            if (sesi.selesai or sesi.giliran not in ('putih', 'hitam')
                    or sisa_waktu(sesi, sesi.giliran) > 0):
                return

    kalah = sesi.giliran
    menang = 'hitam' if kalah == 'putih' else 'putih'
    if kalah == 'putih':
        sesi.sisa_putih = 0.0
    else:
        sesi.sisa_hitam = 0.0
    sesi.selesai = True
    sesi.giliran = 'selesai'
    sesi.pemenang = menang

    pesan = tr(f"{kalah.upper()} ran out of time — {menang.upper()} wins!",
                   f"Waktu {kalah.upper()} habis — {menang.upper()} menang!")
    tipe = 'ok' if menang == sesi.warna_kamu else 'bad'

    if room is None:
        sesi.set(pesan + (" " + galat if galat else ""), tipe)
        return

    terakhir = room.get('terakhir') or {}
    waktu_payload = None
    if sesi.batas_menit:
        waktu_payload = {
            'menit': sesi.batas_menit,
            'sisa': {'putih': round(sesi.sisa_putih, 3),
                     'hitam': round(sesi.sisa_hitam, 3)},
            'jalan_sejak': sesi.jalan_sejak,
        }
    payload = _room_dasar(sesi, room, kalah, True, pesan, 'info', terakhir,
                          waktu=waktu_payload, pemenang=menang)
    if _kirim_room(sesi, payload):
        sesi.revisi = payload['revisi']
        sesi.set(pesan, tipe)
    else:
        sesi.set(tr(f"Time ran out, but syncing to Firebase failed: {config.PESAN_GALAT_FIREBASE}",
                    f"Waktu habis, tetapi gagal sinkron ke Firebase: {config.PESAN_GALAT_FIREBASE}"), 'warn')

def menyerah_online(sesi):
    if sesi.mode != 'online' or sesi.selesai or not sesi.kode_room:
        return True

    room, galat = ambil_room(sesi.kode_room)
    if room is None:
        sesi.selesai = True
        sesi.giliran = 'selesai'
        sesi.pemenang = warna_lawan(sesi)
        sesi.set(tr("The game was closed, but the resignation status failed to send.",
                    "Permainan ditutup, tetapi status menyerah gagal dikirim.")
                 + (" " + galat if galat else ""), 'warn')
        return False

    if room.get('selesai'):
        return True
    if not terapkan_room(sesi, room):
        sesi.set(tr("Invalid room data; failed to send resignation status.",
                    "Data room tidak valid; gagal mengirim status menyerah."), 'warn')
        return False

    menang = warna_lawan(sesi)
    sekarang = time.time()
    sisa_putih = max(0.0, sisa_waktu(sesi, 'putih', sekarang))
    sisa_hitam = max(0.0, sisa_waktu(sesi, 'hitam', sekarang))
    sesi.selesai = True
    sesi.giliran = 'selesai'
    sesi.pemenang = menang
    sesi.sisa_putih = sisa_putih
    sesi.sisa_hitam = sisa_hitam
    sesi.terpilih = None
    sesi.langkah_valid = set()

    pesan = tr(f"{sesi.warna_kamu.upper()} left the game — "
                 f"{menang.upper()} wins.",
             f"{sesi.warna_kamu.upper()} keluar dari permainan — "
             f"{menang.upper()} menang.")
    waktu_payload = None
    if sesi.batas_menit:
        waktu_payload = {
            'menit': sesi.batas_menit,
            'sisa': {'putih': round(sesi.sisa_putih, 3),
                     'hitam': round(sesi.sisa_hitam, 3)},
            'jalan_sejak': sesi.jalan_sejak,
        }
    terakhir = room.get('terakhir') or {}
    payload = _room_dasar(sesi, room, 'selesai', True, pesan, 'info', terakhir,
                          waktu=waktu_payload, pemenang=menang)
    if _kirim_room(sesi, payload):
        sesi.revisi = payload['revisi']
        return True
    sesi.set(tr("Failed to send resignation status to Firebase.",
                    "Gagal mengirim status menyerah ke Firebase."), 'warn')
    return False

def cek_waktu_online(sesi):
    if (sesi.mode != 'online' or sesi.selesai or not sesi.batas_menit
            or sesi.giliran not in ('putih', 'hitam')):
        return False
    if sisa_waktu(sesi, sesi.giliran) <= 0:
        selesaikan_waktu_online(sesi)
        return True
    return False

def periksa_update_online(sesi):
    room, galat = ambil_room(sesi.kode_room)
    if room is None:
        if galat:
            return None
        return 'hilang'
    try:
        revisi = int(room.get('revisi', 0) or 0)
    except (TypeError, ValueError):
        revisi = 0
    if revisi <= sesi.revisi:
        return None
    if not terapkan_room(sesi, room):
        return None

    if not sesi.selesai:
        terakhir = room.get('terakhir') or {}
        notasi = str(terakhir.get('notasi') or '') if isinstance(terakhir, dict) else ''
        if sesi.giliran == sesi.warna_kamu:
            skak = sedang_skak(sesi.warna_kamu == 'putih')
            if skak:
                sesi.set(tr(f"Opponent played {notasi} — CHECK! Protect your king.",
                            f"Lawan melangkah {notasi} — SKAK! Lindungi rajamu."), 'warn')
            else:
                sesi.set(tr(f"Opponent played {notasi}. Your turn!",
                            f"Lawan melangkah {notasi}. Giliranmu!"), 'info')
        else:
            sesi.set(tr("Waiting for opponent's move...", "Menunggu langkah lawan..."), 'info')
    return True

def _info_nama_pemain():
    nama = minta_teks(tr("PLAYER NAME", "NAMA PEMAIN"),
                      tr("The name your opponent sees. You can use capital letters.",
                         "Nama yang dilihat lawan. Boleh memakai huruf kapital."),
                      panjang_maks=20, nilai_awal=config.NAMA_PEMAIN[:20])
    if nama is None:
        return None
    nama = nama.strip()[:20]
    simpan_konfig(nama=nama)
    return nama

def buat_room_online():
    nama = _info_nama_pemain()
    if nama is None:
        return None
    menit = pilih_waktu_room()
    if menit is None:
        return None

    uid = auth_mod.uid()
    if not uid:
        pesan_sementara(tr("AUTHENTICATION", "AUTENTIKASI"),
                        tr("Failed to get Firebase identity. Check your internet connection and try again.",
                           "Gagal memperoleh identitas Firebase. Periksa koneksi internet lalu coba lagi."), 'bad')
        return None
    id_pemain = uid
    reset_papan()
    kode = None
    for _ in range(10):
        kandidat = buat_kode_room()
        cek = firebase_get(f"rooms/{kandidat}")
        if cek is GAGAL_FIREBASE:
            pesan_sementara("FIREBASE", config.PESAN_GALAT_FIREBASE, 'bad')
            return None
        if cek is None:
            kode = kandidat
            break
    if kode is None:
        pesan_sementara(tr("ROOM FAILED", "ROOM GAGAL"),
                        tr("Could not get an empty room code. Try again.",
                           "Tidak mendapat kode room kosong. Coba lagi."), 'bad')
        return None

    now = time.time()
    payload = {
        'kode': kode,
        'dibuat': now,
        'status': 'menunggu',
        'pemain': {
            'putih': {'id': id_pemain, 'nama': nama, 'bergabung': now},
        },
        'giliran': 'putih',
        'revisi': 0,
        'state': simpan_state(),
        'riwayat': [],
        'tangkap_putih': [],
        'tangkap_hitam': [],
        'selesai': False,
        'pesan': tr("Waiting for the second player to join...",
                    "Menunggu pemain kedua bergabung..."),
        'pesan_tipe': 'info',
        'terakhir': {},
        'waktu': {'menit': menit, 'sisa': {'putih': menit * 60.0,
                                            'hitam': menit * 60.0}},
    }
    if not firebase_put(f"rooms/{kode}", payload):
        pesan_sementara(tr("FAILED TO CREATE ROOM", "GAGAL MEMBUAT ROOM"),
                        config.PESAN_GALAT_FIREBASE, 'bad')
        return None

    room = tampilkan_menunggu(kode, menit)
    if room is None:
        return None

    sesi = Sesi(1, mode='online', warna_kamu='putih', kode_room=kode,
                nama_lawan=tr('Opponent', 'Lawan'), id_pemain=id_pemain)
    if not terapkan_room(sesi, room):
        pesan_sementara(tr("BROKEN ROOM", "ROOM RUSAK"),
                        tr("The board state from the room is invalid.",
                           "State papan dari room tidak valid."), 'bad')
        return None
    if sesi.giliran == 'putih':
        sesi.set(tr(f"Opponent joined! You are WHITE — your turn. Time: {menit} minutes.",
                    f"Lawan bergabung! Kamu PUTIH — giliranmu. Waktu {menit} menit."), 'ok')
    else:
        sesi.set(tr(f"Opponent joined! You are WHITE. Waiting for opponent. Time: {menit} minutes.",
                    f"Lawan bergabung! Kamu PUTIH. Menunggu lawan. Waktu {menit} menit."), 'info')
    return sesi

def masuk_room_online():
    nama = _info_nama_pemain()
    if nama is None:
        return None

    kode = minta_teks(
        tr("JOIN ROOM", "MASUK ROOM"),
        tr("Enter the 6-digit room code from your friend.",
           "Masukkan kode room 6 digit dari temanmu."),
        panjang_maks=6,
        hanya_angka=True,
        validasi=lambda t: None if valid_kode_room(t)
        else tr("Room code must be exactly 6 digits.",
                  "Kode room harus tepat 6 angka."),
    )
    if not kode:
        return None

    uid = auth_mod.uid()
    if not uid:
        pesan_sementara(tr("AUTHENTICATION", "AUTENTIKASI"),
                        tr("Failed to get Firebase identity. Check your internet connection and try again.",
                           "Gagal memperoleh identitas Firebase. Periksa koneksi internet lalu coba lagi."), 'bad')
        return None
    now = time.time()
    id_pemain = uid
    patch = {
        f"rooms/{kode}/pemain/hitam": {
            'id': id_pemain, 'nama': nama, 'bergabung': now,
        },
        f"rooms/{kode}/status": 'berjalan',
        f"rooms/{kode}/giliran": 'putih',
        f"rooms/{kode}/revisi": 1,
        f"rooms/{kode}/pesan": tr(f"Game started! {nama} (BLACK) joined.",
                                             f"Permainan dimulai! {nama} (HITAM) bergabung."),
        f"rooms/{kode}/pesan_tipe": 'ok',
        f"rooms/{kode}/waktu/jalan_sejak": now,
    }
    if not firebase_patch("", patch):
        detail = config.PESAN_GALAT_FIREBASE
        if config.firebase_ditolak(detail):
            pesan_sementara(
                tr("FAILED TO JOIN ROOM", "GAGAL MASUK ROOM"),
                tr(f"Room {kode} was not found, is full, or is already in progress. "
                   "If you just updated the app, make sure the Firebase Rules have been published.",
                   f"Room {kode} tidak ditemukan, sudah penuh, atau sudah berjalan. "
                   "Jika baru memperbarui aplikasi, pastikan Rules Firebase sudah dipublikasikan."),
                'bad',
            )
        else:
            pesan_sementara(tr("FAILED TO JOIN ROOM", "GAGAL MASUK ROOM"), detail, 'bad')
        return None

    room, galat = ambil_room(kode)
    if room is None:
        pesan_sementara(tr("ROOM NOT FOUND", "ROOM TIDAK DITEMUKAN"), galat or
                        tr(f"Room {kode} could not be read after joining.",
                           f"Room {kode} tidak dapat dibaca setelah bergabung."), 'bad')
        return None
    if room.get('selesai'):
        pesan_sementara(tr("ROOM FINISHED", "ROOM SELESAI"),
                        tr("The game in this room is already over.",
                           "Permainan di room ini sudah selesai."), 'warn')
        return None
    if not state_valid(room.get('state')):
        pesan_sementara(tr("INVALID ROOM", "ROOM TIDAK VALID"),
                        tr("The board data in this room is corrupted/incomplete.",
                           "Data papan di room ini rusak/tidak lengkap."), 'bad')
        return None

    pemain = room.get('pemain')
    if not isinstance(pemain, dict):
        pemain = {}
    putih = pemain.get('putih') or {}
    hitam = pemain.get('hitam') or {}
    if not isinstance(hitam, dict) or hitam.get('id') != id_pemain:
        pesan_sementara(tr("ROOM FULL", "ROOM PENUH"),
                        tr("This room is already taken by another player. Try another room.",
                           "Room ini sudah terisi pemain lain. Coba room lain."), 'warn')
        return None
    if not isinstance(putih, dict) or not putih.get('id'):
        pesan_sementara(tr("INVALID ROOM", "ROOM TIDAK VALID"),
                        tr("The room has no WHITE player.",
                           "Room tidak memiliki pemain PUTIH."), 'bad')
        return None
    nama_putih = str(putih.get('nama') or tr('White Player', 'Pemain Putih'))

    sesi = Sesi(1, mode='online', warna_kamu='hitam', kode_room=kode,
                nama_lawan=nama_putih, id_pemain=id_pemain)
    if not terapkan_room(sesi, room):
        pesan_sementara(tr("BROKEN ROOM", "ROOM RUSAK"),
                        tr("The board state from the room is invalid.",
                           "State papan dari room tidak valid."), 'bad')
        return None
    sesi.set(tr(f"You are BLACK against {nama_putih}. Waiting for WHITE's move...",
                  f"Kamu HITAM melawan {nama_putih}. Menunggu langkah PUTIH..."), 'info')
    return sesi

def mainkan_online(sesi):
    render(sesi)
    polling_terakhir = 0.0
    room_hilang = False
    while True:
        tipe, nilai = terjemahkan_input(*baca_input_event(timeout=0.2))

        if tipe == 'RESIZE':
            continue

        sekarang = time.time()
        perlu_render = (tipe == 'TIMEOUT')
        if not room_hilang and sekarang - polling_terakhir >= 0.8:
            polling_terakhir = sekarang
            hasil = periksa_update_online(sesi)
            if hasil == 'hilang':
                room_hilang = True
                sesi.selesai = True
                sesi.set(tr("The room was deleted or not found. The game has stopped.",
                            "Room dihapus atau tidak ditemukan. Permainan berhenti."), 'bad')
                perlu_render = True
            elif hasil is True:
                perlu_render = True

        if cek_waktu_online(sesi):
            perlu_render = True

        if (not room_hilang and sesi.selesai and sesi.riwayat
                and not getattr(sesi, '_ml_tercatat', False)):
            _ml_catat_permainan(sesi)

        if perlu_render:
            render(sesi)
        if tipe == 'TIMEOUT':
            continue

        aksi_tombol = cek_tombol(*nilai) if tipe == 'MOUSE' else None

        peta_tombol = {'undo': 'u', 'ulang': 'r', 'tema': 't', 'ikon': 'i', 'baru': 'n'}
        if aksi_tombol in peta_tombol:
            tipe, nilai = 'KEY', peta_tombol[aksi_tombol]
        if sesi.tertunda and not ((tipe == 'KEY' and nilai == sesi.tertunda)
                                  or (aksi_tombol == 'menu' and sesi.tertunda == 'm')):
            sesi.tertunda = None
            sesi.status = sesi.status_sebelum

        if tipe == 'KEY':
            if nilai == 'QUIT':
                return 'keluar'
            elif nilai == 'q':
                if perlu_konfirmasi(sesi, 'q', tr("Leave the game? You will resign and lose.",
                                                   "Keluar dari permainan? Kamu akan menyerah dan kalah.")):
                    menyerah_online(sesi)
                    _ml_catat_permainan(sesi)
                    return 'keluar'
            elif nilai == 'm':
                if perlu_konfirmasi(sesi, 'm', tr("Return to the menu? You will resign and lose.",
                                                   "Kembali ke menu? Kamu akan menyerah dan kalah.")):
                    menyerah_online(sesi)
                    _ml_catat_permainan(sesi)
                    return 'menu'
            elif nilai == 'r':
                if sesi.selesai and sesi.riwayat:
                    mainkan_ulasan(sesi)
                elif sesi.selesai:
                    sesi.set(tr("No moves to review yet.", "Belum ada langkah yang bisa diulas."), 'warn')
                else:
                    sesi.set(tr("Review is available after the game ends.",
                            "Ulasan tersedia setelah permainan selesai."), 'warn')
            elif nilai == 'u':
                sesi.set(tr("Undo is not available in online mode.",
                            "Undo tidak tersedia di mode online."), 'warn')
            elif nilai == 't':
                PENGATURAN['tema'] = (PENGATURAN['tema'] + 1) % len(TEMA)
            elif nilai == 'i':
                PENGATURAN['ikon'] = (PENGATURAN['ikon'] + 1) % len(NAMA_IKON)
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
                sesi.kursor = (min(7, max(0, sesi.kursor[0] + dr)),
                               min(7, max(0, sesi.kursor[1] + dc)))
            elif nilai in ('ENTER', ' '):
                sesi.pakai_kursor = True
                klik_kotak(sesi, *sesi.kursor)
        elif tipe == 'MOUSE' and tui.LAYOUT is not None:
            mx, my = nilai
            if aksi_tombol == 'menu':
                if perlu_konfirmasi(sesi, 'm', tr("Return to the menu? You will resign and lose.",
                                                   "Kembali ke menu? Kamu akan menyerah dan kalah.")):
                    menyerah_online(sesi)
                    _ml_catat_permainan(sesi)
                    return 'menu'
                render(sesi)
                continue
            if aksi_tombol == 'ulasan':
                if sesi.selesai and sesi.riwayat:
                    mainkan_ulasan(sesi)
                else:
                    sesi.set(tr("Review is available after the game ends.",
                    "Ulasan tersedia setelah permainan selesai."), 'warn')
                render(sesi)
                continue
            c_t = (mx - tui.LAYOUT.bx) // tui.LAYOUT.cw
            r_t = (my - tui.LAYOUT.by) // tui.LAYOUT.ch
            if 0 <= r_t <= 7 and 0 <= c_t <= 7:
                r, c = ke_papan(sesi, r_t, c_t)
                sesi.pakai_kursor = False
                sesi.kursor = (r, c)
                klik_kotak(sesi, r, c)

        render(sesi)

def tampilkan_menunggu(kode, menit):
    mulai = time.time()
    galat = ""
    while True:
        tui.TOMBOL_LAYAR = []
        kol, baris_layar = shutil.get_terminal_size((100, 35))
        W, x0 = lebar_kartu(58)
        detik = int(time.time() - mulai)
        titik = "." * ((detik % 3) + 1)
        tombol = [(tr("CANCEL", "BATAL"), 'batal', EMAS)]
        petunjuk = tr('Tap CANCEL or press Esc to cancel the room',
                      'Ketuk BATAL atau tekan Esc untuk membatalkan room')
        konten = [f"{BOLD}{fg(AKSEN)}{tr('Waiting for opponent', 'Menunggu lawan')}{titik}{RESET}", "",
                  f"{fg(TEKS)}{tr('Share this 6-digit code with your friend:', 'Bagikan kode 6 digit ini ke temanmu:')}{RESET}", "",
                  tengah(f"{BOLD}{fg(EMAS)}╔{'═' * 16}╗{RESET}", W - 4),
                  tengah(f"{BOLD}{fg(EMAS)}║     {kode}     ║{RESET}", W - 4),
                  tengah(f"{BOLD}{fg(EMAS)}╚{'═' * 16}╝{RESET}", W - 4), ""]
        if W >= 40:
            konten += [f"{fg(TEKS)}{tr('Time control :', 'Kontrol waktu :')} {BOLD}{menit} {tr('minutes', 'menit')}{RESET}",
                       f"{fg(TEKS)}{tr('Your color   :', 'Peran kamu    :')} {BOLD}{tr('WHITE', 'PUTIH')}{RESET}"]
        else:
            konten += [f"{fg(TEKS)}{tr('Time :', 'Waktu :')} {BOLD}{menit} {tr('minutes', 'menit')}{RESET}",
                       f"{fg(TEKS)}{tr('You  :', 'Kamu  :')} {BOLD}{tr('WHITE', 'PUTIH')}{RESET}"]
        konten.append("")
        for b in bungkus_teks(tr(f"Friend: catur-cli → [5] JOIN ROOM → {kode}",
                                         f"Teman: catur-cli → [5] MASUK ROOM → {kode}"), W - 4):
            konten.append(f"{fg(TEKS_REDUP)}{b}{RESET}")
        if galat:
            konten.append("")
            for b in bungkus_teks(galat, W - 4):
                konten.append(f"{fg((255, 120, 120))}{b}{RESET}")
        konten.append("")
        lines = layar_kartu(konten, tr("Online Room", "Room Online"), 58)
        lines.append("")
        y_tombol = len(lines) + 1
        lines.append(" " * (x0 - 1) + _baris_tombol(tombol, x0, y_tombol))
        lines.append(" " * (x0 - 1)
                     + f"{fg(TEKS_REDUP)}{potong(petunjuk, W)}{RESET}")
        if len(lines) > baris_layar:
            konten = [
                f"{BOLD}{fg(AKSEN)}{tr('Waiting for opponent', 'Menunggu lawan')}{titik}{RESET}",
                tengah(f"{BOLD}{fg(EMAS)}╔═══ {kode} ═══╗{RESET}", W - 4),
                f"{fg(TEKS)}{tr('Time', 'Waktu')} {BOLD}{menit} {tr('minutes', 'menit')}{NOBOLD} · "
                f"{fg(TEKS)}{tr('You', 'Kamu')} {BOLD}{tr('WHITE', 'PUTIH')}{NOBOLD}{RESET}",
            ]
            for b in bungkus_teks(tr(f"Status: waiting for opponent{titik}",
                                             f"Status: menunggu lawan{titik}"), W - 4):
                konten.append(f"{fg(TEKS_REDUP)}{b}{RESET}")
            for b in bungkus_teks(tr("Share the code above with your friend.",
                                             "Bagikan kode di atas ke temanmu."), W - 4):
                konten.append(f"{fg(TEKS)}{b}{RESET}")
            if galat:
                for b in bungkus_teks(galat, W - 4)[:2]:
                    konten.append(f"{fg((255, 120, 120))}{b}{RESET}")
            tui.TOMBOL_LAYAR = []
            lines = layar_kartu(konten, tr("Online Room", "Room Online"), 58)
            lines.append("")
            y_tombol = len(lines) + 1
            lines.append(" " * (x0 - 1) + _baris_tombol(tombol, x0, y_tombol))
            if len(lines) < baris_layar:
                lines.append(" " * (x0 - 1)
                             + f"{fg(TEKS_REDUP)}{potong(petunjuk, W)}{RESET}")
        tulis_frame(lines)

        tipe, nilai = baca_input_event(timeout=0.5)
        if tipe == 'KEY':
            if nilai == 'QUIT':
                firebase_delete(f"rooms/{kode}")
                raise KeyboardInterrupt
            if nilai in ('ESC', 'q'):
                firebase_delete(f"rooms/{kode}")
                return None
        elif tipe == 'MOUSE':
            if cek_tombol(*nilai) == 'batal':
                firebase_delete(f"rooms/{kode}")
                return None
        if tipe == 'TIMEOUT' or tipe == 'KEY':
            room, galat_baru = ambil_room(kode)
            if room is None:
                if galat_baru:
                    galat = galat_baru
                    continue
                return None
            hitam = (room.get('pemain') or {}).get('hitam')
            if isinstance(hitam, dict) and hitam.get('id'):
                if room.get('status') == 'berjalan':
                    return room
