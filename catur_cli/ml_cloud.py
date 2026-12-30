import json
import os
import random
import secrets
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import requests

from .config import GAGAL_FIREBASE, VERSI, firebase_get, firebase_put

from .engine import (
    NAMA_LEVEL, _uci_dari_urai, _urai_uci, dapatkan_semua_langkah_sah, eksekusi_langkah,
    langkah_sah, pilih_langkah_bot, pulihkan_state, reset_papan, sedang_skak,
    simpan_state,
)

from .game import Sesi, buat_snapshot_riwayat, kerjakan_langkah

from .i18n import bahasa_aktif, tr

from .review_ui import kalibrasi_ulasan

from . import ml as ml_mod
from . import opening as opening_mod

from . import auth as auth_mod
from . import config
from . import engine

def _posisi_dari_uci(daftar_uci):
    cadangan = simpan_state()
    grids = []
    try:
        reset_papan()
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
            grids.append([baris[:] for baris in engine.papan])
            eksekusi_langkah(r1, c1, r2, c2, promosi)
        if grids:
            grids.append([baris[:] for baris in engine.papan])
    finally:
        pulihkan_state(cadangan)
    return grids

def _payload_cloud(game):
    langkah = str(game.get('langkah', '')).strip()
    if len(langkah) > 4000:
        bagian = []
        total = 0
        for tok in langkah.split():
            if total + len(tok) + (1 if bagian else 0) > 4000:
                break
            bagian.append(tok)
            total += len(tok) + 1
        langkah = ' '.join(bagian)
    uid = auth_mod.uid() or ''
    hasil = {
        'id': str(game.get('id', ''))[:32],
        'uid': str(uid)[:64],
        'ts': float(game.get('ts', 0.0) or 0.0),
        'mode': str(game.get('mode', 'online'))[:10],
        'level': int(game.get('level', 0) or 0),
        'hasil': str(game.get('hasil', 'remis'))[:10],
        'langkah': langkah,
    }
    if game.get('buka'):
        hasil['buka'] = str(game.get('buka'))[:40]
    if game.get('gaya'):
        hasil['gaya'] = str(game.get('gaya'))[:20]
    return hasil

PATH_MODEL_CLOUD = "training/model"

def _path_sinkron_cloud():
    return Path(str(ml_mod.folder_data())) / "cloud_sync.json"

def _baca_penanda_sinkron():
    try:
        data = json.loads(_path_sinkron_cloud().read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return {}

def _simpan_penanda_sinkron(penanda):
    try:
        lokasi = _path_sinkron_cloud()
        lokasi.parent.mkdir(parents=True, exist_ok=True)
        sementara = Path(str(lokasi) + f".tmp{secrets.token_hex(3)}")
        sementara.write_text(
            json.dumps(penanda, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8")
        os.replace(sementara, lokasi)
    except OSError:
        pass

def _catat_penanda_model(payload):
    penanda = _baca_penanda_sinkron()
    penanda.update({
        "diperbarui": float(payload.get("diperbarui", 0.0) or 0.0),
        "n_games": int(payload.get("n_games", 0) or 0),
        "n_samples": int(payload.get("n_samples", 0) or 0),
        "terakhir": float(payload.get("terakhir", 0.0) or 0.0),
    })
    _simpan_penanda_sinkron(penanda)

def _payload_model_cloud(model=None):
    if model is None:
        model = ml_mod.muat_model()
    bersih = ml_mod._normalisasi_model(model)
    teks = json.dumps(bersih, ensure_ascii=False, separators=(",", ":"))
    batas_aman = 190000
    while len(teks) > batas_aman:
        daftar = [bersih.get("game_terlatih"), bersih.get("stat_game")]
        ulasan = bersih.get("ulasan")
        if isinstance(ulasan, dict):
            daftar.append(ulasan.get("game_terlatih"))
        for sub in (bersih.get("per_level") or {}).values():
            if isinstance(sub, dict):
                daftar.append(sub.get("game_terlatih"))
        dipangkas = False
        for lst in daftar:
            if isinstance(lst, list) and len(lst) > 20:
                del lst[:len(lst) // 2]
                dipangkas = True
        if not dipangkas:
            break
        teks = json.dumps(bersih, ensure_ascii=False, separators=(",", ":"))

    while len(teks) > batas_aman:
        dipangkas = False
        pemb = bersih.get("pembukaan")
        if isinstance(pemb, dict):
            for lv in list(pemb):
                isi = pemb[lv]
                if isinstance(isi, dict) and len(isi) > 1:
                    keep = max(1, len(isi) // 2)
                    pemb[lv] = dict(list(isi.items())[-keep:])
                    dipangkas = True
        rb = bersih.get("riwayat_buka")
        if isinstance(rb, dict):
            for k in list(rb):
                daftar = rb[k]
                if isinstance(daftar, list) and len(daftar) > 1:
                    rb[k] = daftar[len(daftar) // 2:]
                    dipangkas = True
        if not dipangkas:
            bersih["pembukaan"] = {}
            bersih["riwayat_buka"] = {}
            teks = json.dumps(bersih, ensure_ascii=False, separators=(",", ":"))
            break
        teks = json.dumps(bersih, ensure_ascii=False, separators=(",", ":"))
    return {
        "versi": int(ml_mod.VERSI_MODEL),
        "diperbarui": time.time(),
        "versi_app": str(VERSI)[:20],
        "n_games": int(bersih.get("n_games", 0) or 0),
        "n_samples": int(bersih.get("n_samples", 0) or 0),
        "terakhir": float(bersih.get("terakhir", 0.0) or 0.0),
        "model_json": teks,
    }

def _unggah_payload_model(payload):
    return False

def ml_unggah_model(model=None):
    return False, tr(
        "Global model upload is disabled: no trusted backend is available yet.",
        "Upload model global dinonaktifkan: backend tepercaya belum tersedia.")

def _ml_unggah_game(game, model=None):
    if requests is None:
        return
    payload = _payload_cloud(game)

    def kerja():
        try:
            if auth_mod.uid():
                firebase_put(f"training/games/{payload['id']}", payload)
        except Exception:
            pass

    try:
        t = threading.Thread(target=kerja, daemon=True)
        t.start()
    except Exception:
        pass

def _ml_latih_game_ke_model(game, model, epoch=2):
    gid = str(game.get('id', ''))
    if not gid:
        return 0

    terlatih_global = list(model.get('game_terlatih') or [])
    sudah_lokal = ml_mod.sudah_terlatih_lokal(gid)
    global_done = sudah_lokal or gid in terlatih_global

    try:
        level = int(game.get('level', 0) or 0)
    except (TypeError, ValueError):
        level = 0
    sub = None
    sub_done = True
    if level in (1, 2, 3):
        per_level = model.setdefault('per_level', {})
        sub = per_level.get(str(level))
        if not isinstance(sub, dict):
            sub = {
                "bobot": [0.0] * ml_mod.JUMLAH_FITUR,
                "bias": 0.0,
                "n_samples": 0,
                "n_games": 0,
                "game_terlatih": [],
            }
            per_level[str(level)] = sub
        terlatih_sub = list(sub.get('game_terlatih') or [])
        sub_done = sudah_lokal or gid in terlatih_sub
    if global_done and sub_done:
        return 0

    daftar = str(game.get('langkah', '')).split()
    if not daftar:
        return 0
    grids = _posisi_dari_uci(daftar)
    if not grids:
        return 0
    hasil = str(game.get('hasil') or 'remis').lower()
    target = 1.0 if hasil == 'putih' else (0.0 if hasil == 'hitam' else 0.5)
    contoh = []
    for grid in grids:
        try:
            contoh.append((ml_mod.ekstrak_fitur(grid), target))
        except Exception:
            continue
    if not contoh:
        return 0

    if not global_done:
        ml_mod.latih_contoh(model, contoh, epoch=epoch)
        model['n_games'] = int(model.get('n_games', 0) or 0) + 1
        model['n_samples'] = int(model.get('n_samples', 0) or 0) + len(contoh)
        terlatih_global.append(gid)
        model['game_terlatih'] = terlatih_global[-ml_mod.MAKS_INGATAN:]

    if sub is not None and not sub_done:
        ml_mod.latih_contoh(sub, contoh, epoch=epoch)
        sub['n_games'] = int(sub.get('n_games', 0) or 0) + 1
        sub['n_samples'] = int(sub.get('n_samples', 0) or 0) + len(contoh)
        terlatih_sub = list(sub.get('game_terlatih') or [])
        terlatih_sub.append(gid)
        sub['game_terlatih'] = terlatih_sub[-ml_mod.MAKS_INGATAN:]

    ml_mod.catat_id_terlatih_lokal(gid)
    model['terakhir'] = time.time()
    return len(contoh)

def _update_stat_pembukaan(game, model):
    gid = str(game.get('id', ''))
    if not gid or gid in model.get('stat_game', []):
        return
    if ml_mod.sudah_terlatih_lokal(gid):
        return
    try:
        level = int(game.get('level', 0) or 0)
    except (TypeError, ValueError):
        level = 0
    if (game.get('mode') != 'bot' or level not in (1, 2, 3)):
        return
    hasil = str(game.get('hasil') or 'remis').lower()
    baris = []
    buka_putih = str(game.get('buka_putih') or '').strip()
    buka_hitam = str(game.get('buka_hitam') or '').strip()
    if buka_putih or buka_hitam:
        if buka_putih:
            baris.append((buka_putih, 'putih'))
        if buka_hitam:
            baris.append((buka_hitam, 'hitam'))
    elif game.get('buka'):
        buka = str(game['buka'])

        baris.append((buka, 'putih' if ':putih:' in buka else 'hitam'))
    if not baris:
        return
    for buka, sisi in baris:
        skor_bot = (1.0 if hasil == sisi
                    else (0.5 if hasil == 'remis' else 0.0))
        ml_mod.catat_pembukaan(level, buka, skor_bot, model)
    stat_game = list(model.get('stat_game') or [])
    stat_game.append(gid)
    model['stat_game'] = stat_game[-ml_mod.MAKS_INGATAN:]

def _ml_proses_game(game, model, epoch=2):
    _update_stat_pembukaan(game, model)
    samples = _ml_latih_game_ke_model(game, model, epoch=epoch)
    return samples

def _ml_catat_permainan(sesi):
    if getattr(sesi, '_ml_tercatat', False) or not sesi.riwayat:
        return
    sesi._ml_tercatat = True
    try:
        snaps = buat_snapshot_riwayat(sesi.riwayat)
        uci = []
        for s in snaps[1:]:
            u = s.get('urai')
            if not u:
                break
            uci.append(_uci_dari_urai(u))
        if len(uci) < 2:
            return
        hasil = sesi.pemenang if sesi.pemenang in ('putih', 'hitam') else 'remis'
        game = {
            'id': ml_mod.id_baru(),
            'ts': time.time(),
            'mode': sesi.mode,
            'level': int(sesi.level) if sesi.mode == 'bot' else 0,
            'hasil': hasil,
            'langkah': ' '.join(uci),
            'buka': (str(sesi._buka_id)
                     if sesi.mode == 'bot' and sesi._buka_id else ''),
            'gaya': sesi.gaya_bot or '',
            'versi': VERSI,
        }
        ml_mod.simpan_game_lokal(game)
        model = ml_mod.muat_model()
        _ml_proses_game(game, model, epoch=2)
        ml_mod.simpan_model(model)
        _ml_unggah_game(game, model)
    except Exception:
        pass

def _sesi_sisi_bot():
    return SimpleNamespace(
        _buka_id=None, _info_buku=None, _buka_nama_diumumkan=None,
        pembukaan_bot=None, _rencana_bot=None, _rencana_nama=None,
    )

def _simulasi_game_bot(level, maks_ply=200):
    try:
        level = int(level)
    except (TypeError, ValueError):
        level = 2
    if level not in (1, 2, 3):
        level = 2
    try:
        maks_ply = max(2, int(maks_ply))
    except (TypeError, ValueError):
        maks_ply = 200

    reset_papan()
    sesi = Sesi(level, mode='bot', warna_kamu='putih')
    sisi = {True: _sesi_sisi_bot(), False: _sesi_sisi_bot()}
    uci_langkah = []
    pemenang = None
    selesai = False
    while len(sesi.riwayat) < maks_ply:
        putih = (len(sesi.riwayat) % 2 == 0)
        try:
            langkah = pilih_langkah_bot(level, sesi.riwayat, sesi=sisi[putih],
                                        putih_bot=putih)
        except Exception:
            return None
        if not langkah:
            pemenang = (('hitam' if putih else 'putih')
                        if sedang_skak(putih) else None)
            selesai = True
            break
        try:
            r1, c1, r2, c2 = langkah[:4]
            promosi = langkah[4] if len(langkah) > 4 else 'Q'
            kerjakan_langkah(sesi, r1, c1, r2, c2, promosi=promosi,
                             animasi=False)
        except Exception:
            return None
        uci_langkah.append(_uci_dari_urai(tuple(langkah)))
    if not selesai:
        putih = (len(sesi.riwayat) % 2 == 0)
        if not dapatkan_semua_langkah_sah(putih):
            pemenang = (('hitam' if putih else 'putih')
                        if sedang_skak(putih) else None)
        else:
            pemenang = None
    if len(uci_langkah) < 2:
        return None
    hasil = pemenang if pemenang in ('putih', 'hitam') else 'remis'
    buka_putih = str(sisi[True]._buka_id or '')
    buka_hitam = str(sisi[False]._buka_id or '')
    return {
        'id': ml_mod.id_baru(),
        'ts': time.time(),
        'mode': 'bot',
        'level': level,
        'hasil': hasil,
        'langkah': ' '.join(uci_langkah),
        'buka': buka_putih or buka_hitam or '',
        'buka_putih': buka_putih,
        'buka_hitam': buka_hitam,
        'gaya': opening_mod.nama_gaya(level),
        'versi': VERSI,
    }

def _cetak_bantuan_train():
    if bahasa_aktif() == 'id':
        print("""
Pemakaian:
  catur-cli --train [jumlah] [opsi]

Menjalankan pertandingan bot-vs-bot otomatis tanpa UI untuk menghasilkan
data latih ML. Permainan disimpan ke training.jsonl lokal dan model global
+ model per tingkat dilatih bertahap. Aman dijalankan di terminal non-TTY.

Opsi:
  jumlah          Banyak permainan (default 20)
  --level L       Level: 1, 2, 3, mix, atau daftar seperti 1,2 (default mix)
  --max-ply N     Batas setengah langkah per permainan (default 200)
  --epoch N       Epoch SGD per permainan (default 2)
  --seed N        Seed acak agar hasil latihan bisa diulang
  --sync          Setelah selesai, unggah data/model ke Firebase
  -h, --help      Tampilkan bantuan ini

Contoh:
  catur-cli --train 500 --level mix
  catur-cli --train 200 --level 2 --sync
""")
        return
    print("""
Usage:
  catur-cli --train [count] [options]

Runs automated bot-vs-bot games without a UI to generate ML training data.
Games are saved to the local training.jsonl file, and both the global model
and per-level models are trained incrementally. Safe to run in a non-TTY terminal.

Options:
  count           Number of games (default 20)
  --level L       Level: 1, 2, 3, mix, or a list like 1,2 (default mix)
  --max-ply N     Half-move limit per game (default 200)
  --epoch N       SGD epochs per game (default 2)
  --seed N        Random seed so training results can be repeated
  --sync          After finishing, upload data/model to Firebase
  -h, --help      Show this help

Examples:
  catur-cli --train 500 --level mix
  catur-cli --train 200 --level 2 --sync
""")

def _parse_args_train(argv):
    jumlah = 20
    level = 'mix'
    maks_ply = 200
    epoch = 2
    seed = None
    sinkron = False
    args = list(argv)
    i = 0

    def ambil_nilai(opsi):
        nonlocal i
        if i + 1 >= len(args):
            raise ValueError(tr(f"{opsi} requires a value",
                               f"{opsi} membutuhkan nilai"))
        nilai = args[i + 1]
        i += 2
        return nilai

    while i < len(args):
        a = args[i]
        if a in ('--help', '-h'):
            return None
        elif a in ('--level', '-l', '--tingkat'):
            level = ambil_nilai(a).strip().lower()
        elif a in ('--max-ply', '--maks-ply', '--maks'):
            maks_ply = int(ambil_nilai(a))
        elif a == '--epoch':
            epoch = int(ambil_nilai(a))
        elif a in ('--seed',):
            seed = int(ambil_nilai(a))
        elif a in ('--sync', '--sinkron'):
            sinkron = True
            i += 1
        elif a.startswith('-'):
            raise ValueError(tr(f"unknown option: {a}",
                               f"opsi tidak dikenal: {a}"))
        else:
            jumlah = int(a)
            i += 1

    if jumlah < 1:
        raise ValueError(tr("number of games must be at least 1",
                               "jumlah permainan minimal 1"))
    if jumlah > 100000:
        raise ValueError(tr("too many games (max 100000)",
                               "jumlah permainan terlalu besar (maks 100000)"))
    if maks_ply < 10:
        raise ValueError(tr("--max-ply must be at least 10",
                               "--max-ply minimal 10"))
    if epoch < 1 or epoch > 20:
        raise ValueError(tr("--epoch must be 1..20", "--epoch harus 1..20"))

    levels = []
    for bagian in level.replace(' ', '').split(','):
        if not bagian:
            continue
        if bagian in ('mix', 'all', 'semua', 'campur'):
            for lv in (1, 2, 3):
                if lv not in levels:
                    levels.append(lv)
        else:
            try:
                lv = int(bagian)
            except ValueError:
                raise ValueError(tr("--level must be 1, 2, 3, mix, or a list like 1,2",
                               "--level harus 1, 2, 3, mix, atau daftar 1,2"))
            if lv not in (1, 2, 3):
                raise ValueError(tr("--level may only be 1, 2, 3, or mix",
                               "--level hanya boleh 1, 2, 3, atau mix"))
            if lv not in levels:
                levels.append(lv)
    if not levels:
        raise ValueError(tr("--level must not be empty",
                               "--level tidak boleh kosong"))
    return {
        'jumlah': jumlah,
        'levels': levels,
        'maks_ply': maks_ply,
        'epoch': epoch,
        'seed': seed,
        'sync': sinkron,
    }

def _jalankan_train(argv):
    try:
        opsi = _parse_args_train(argv)
    except ValueError as galat:
        print(tr(f"Invalid --train option: {galat}",
                  f"Opsi --train tidak valid: {galat}"))
        _cetak_bantuan_train()
        return
    if opsi is None:
        _cetak_bantuan_train()
        return
    jumlah = opsi['jumlah']
    levels = opsi['levels']
    maks_ply = opsi['maks_ply']
    epoch = opsi['epoch']
    if opsi.get('seed') is not None:
        random.seed(opsi['seed'])

    label_level = ','.join(str(x) for x in levels)
    print(tr(f"Bot-vs-bot training: {jumlah} games "
             f"(level {label_level}, max {maks_ply} ply, epoch {epoch})",
             f"Latihan bot-vs-bot: {jumlah} permainan "
             f"(level {label_level}, maks {maks_ply} ply, epoch {epoch})"))
    print(tr(f"ML data folder    : {ml_mod.folder_data()}",
             f"Folder data ML    : {ml_mod.folder_data()}"))

    model = ml_mod.muat_model()
    total_awal = int(model.get('n_games', 0) or 0)
    hasil_total = {'putih': 0, 'hitam': 0, 'remis': 0}
    per_level = {lv: {'main': 0, 'putih': 0, 'hitam': 0, 'remis': 0, 'ply': 0}
                 for lv in levels}
    total_ply = 0
    diproses = 0
    gagal = 0
    contoh_baru = 0
    kotor = 0
    mulai = time.time()
    interval_cetak = max(1, jumlah // 20)
    dihentikan = False
    try:
        for idx in range(1, jumlah + 1):
            lv = levels[(idx - 1) % len(levels)]
            game = _simulasi_game_bot(lv, maks_ply=maks_ply)
            if not game:
                gagal += 1
                continue
            ml_mod.simpan_game_lokal(game)
            model = ml_mod.muat_model()
            try:
                samples = _ml_proses_game(game, model, epoch=epoch)
            except Exception:
                samples = 0
            contoh_baru += int(samples or 0)
            diproses += 1
            kotor += 1
            hasil = game.get('hasil', 'remis')
            if hasil not in hasil_total:
                hasil = 'remis'
            hasil_total[hasil] += 1
            pl = per_level[lv]
            pl['main'] += 1
            pl[hasil] += 1
            n_ply = len(str(game.get('langkah', '')).split())
            pl['ply'] += n_ply
            total_ply += n_ply
            if kotor >= 10:
                ml_mod.simpan_model(model)
                model = ml_mod.muat_model()
                kotor = 0
            if idx % interval_cetak == 0 or idx == jumlah:
                elapsed = max(1e-6, time.time() - mulai)
                kecepatan = diproses / elapsed
                sisa = (jumlah - idx) / kecepatan if kecepatan > 0 else 0
                if bahasa_aktif() == 'id':
                    print(f"[{idx:>4}/{jumlah}] {diproses} game | "
                          f"P {hasil_total['putih']} H {hasil_total['hitam']} "
                          f"R {hasil_total['remis']} | {kecepatan:.2f} game/dtk | "
                          f"sisa ~{int(sisa)} dtk", flush=True)
                else:
                    print(f"[{idx:>4}/{jumlah}] {diproses} games | "
                          f"W {hasil_total['putih']} B {hasil_total['hitam']} "
                          f"D {hasil_total['remis']} | {kecepatan:.2f} games/s | "
                          f"remaining ~{int(sisa)}s", flush=True)
    except KeyboardInterrupt:
        dihentikan = True
        print(tr("\nStopped by user. Saving the completed model...",
                  "\nDihentikan pengguna. Menyimpan model yang sudah selesai..."))
    finally:
        ml_mod.simpan_model(model)
        model = ml_mod.muat_model()

    durasi = time.time() - mulai
    total_akhir = int(model.get('n_games', 0) or 0)
    print("")
    status = (tr("Stopped", "Dihentikan") if dihentikan
              else tr("Done", "Selesai"))
    print(tr(f"{status}: {diproses}/{jumlah} games in {durasi:.1f} s"
             + (f" ({gagal} skipped)" if gagal else ""),
             f"{status}: {diproses}/{jumlah} permainan dalam {durasi:.1f} dtk"
             + (f" ({gagal} dilewati)" if gagal else "")))
    if diproses:
        print(tr(f"Results  : white {hasil_total['putih']}, "
                 f"black {hasil_total['hitam']}, draw {hasil_total['remis']} | "
                 f"average {total_ply / diproses:.1f} ply",
                 f"Hasil    : putih {hasil_total['putih']}, "
                 f"hitam {hasil_total['hitam']}, remis {hasil_total['remis']} | "
                 f"rata-rata {total_ply / diproses:.1f} ply"))
        if len(levels) > 1:
            for lv in levels:
                pl = per_level[lv]
                if pl['main']:
                    print(tr(f"  Level {lv} ({opening_mod.nama_gaya(lv)}): "
                             f"{pl['main']} games | W {pl['putih']} B {pl['hitam']} "
                             f"D {pl['remis']} | avg "
                             f"{pl['ply'] / pl['main']:.1f} ply",
                             f"  Level {lv} ({opening_mod.nama_gaya(lv)}): "
                             f"{pl['main']} game | P {pl['putih']} H {pl['hitam']} "
                             f"R {pl['remis']} | rata2 "
                             f"{pl['ply'] / pl['main']:.1f} ply"))
    print(tr(f"Model    : {total_awal} -> {total_akhir} games | "
             f"+{contoh_baru} position samples",
             f"Model    : {total_awal} -> {total_akhir} permainan | "
             f"+{contoh_baru} contoh posisi"))
    print(tr(f"Data     : {ml_mod.path_training()}",
             f"Data     : {ml_mod.path_training()}"))
    if opsi['sync']:
        if requests is None:
            print(tr("Cloud sync: disabled (requests library unavailable)",
                      "Sinkron cloud: nonaktif (library requests tidak tersedia)"))
        else:
            print(tr("Syncing training data + model to Firebase...",
                      "Menyinkronkan data latih + model ke Firebase..."))
            try:
                laporan = ml_sinkron_penuh(turun=False, naik=True,
                                           kalibrasi=False, epoch=epoch,
                                           maks_unggah=0)
                ringkas = _ringkas_sinkron_cloud(laporan)
                if ringkas:
                    print(ringkas)
            except Exception as galat:
                print(tr(f"Cloud sync: FAILED ({galat})",
                          f"Sinkron cloud: GAGAL ({galat})"))
    elif diproses:
        print(tr("Note     : data is saved locally. Run 'catur-cli --sync-ml' "
                 "or add --sync to upload to Firebase.",
                 "Catatan  : data tersimpan lokal. Jalankan 'catur-cli --sync-ml' "
                 "atau tambahkan --sync untuk mengunggah ke Firebase."))

def _cloud_games_mentah():
    if requests is None:
        return None, tr("The 'requests' library is not installed.",
                     "Library 'requests' belum terpasang.")
    data = firebase_get("training/games")
    if data is GAGAL_FIREBASE:
        return None, config.PESAN_GALAT_FIREBASE or tr(
        "Failed to fetch training data from Firebase.",
        "Gagal mengambil data latih dari Firebase.")
    return (data if isinstance(data, dict) else {}), ""

def _parse_game_cloud(data):
    games = []
    if not isinstance(data, dict):
        return games
    for gid, g in data.items():
        if not isinstance(g, dict):
            continue
        langkah = str(g.get('langkah') or '').strip()
        if not langkah:
            continue
        try:
            level = int(g.get('level', 0) or 0)
        except (TypeError, ValueError):
            level = 0
        try:
            ts = float(g.get('ts', 0.0) or 0.0)
        except (TypeError, ValueError):
            ts = 0.0
        games.append({
            'id': str(g.get('id') or gid),
            'ts': ts,
            'mode': str(g.get('mode') or 'online'),
            'level': level,
            'hasil': str(g.get('hasil') or 'remis'),
            'langkah': langkah,
            'buka': str(g.get('buka') or ''),
            'gaya': str(g.get('gaya') or ''),
        })
    games.sort(key=lambda x: x.get('ts', 0.0), reverse=True)
    return games[:ml_mod.MAKS_INGATAN]

def ml_sinkron_cloud():
    data, pesan = _cloud_games_mentah()
    if data is None:
        return 0, pesan
    games = _parse_game_cloud(data)
    if not games:
        return 0, ""
    baru = ml_mod.gabung_game_lokal(games)
    return baru, ""

def _id_cloud_ada(data):
    ada = set()
    if isinstance(data, dict):
        for gid, g in data.items():
            ada.add(str(gid))
            if isinstance(g, dict) and g.get('id'):
                ada.add(str(g.get('id')))
    return ada

def ml_unggah_game_hilang(data_cloud=None, maks_unggah=150):
    if requests is None:
        return 0, tr("The 'requests' library is not installed.",
                  "Library 'requests' belum terpasang.")
    if data_cloud is None:
        data_cloud, pesan = _cloud_games_mentah()
        if data_cloud is None:
            return 0, pesan
    ada = _id_cloud_ada(data_cloud)
    kandidat = []
    for g in ml_mod.baca_game_lokal():
        gid = str(g.get('id', ''))
        if not gid or gid in ada:
            continue
        kandidat.append(g)
    kandidat.sort(key=lambda g: float(g.get('ts', 0.0) or 0.0), reverse=True)
    try:
        batas = int(maks_unggah)
    except (TypeError, ValueError):
        batas = 150
    if batas > 0:
        kandidat = kandidat[:batas]
    jumlah = 0
    for g in kandidat:
        gid = str(g.get('id', ''))
        payload = _payload_cloud(g)
        if not str(payload.get('langkah', '')).strip():
            continue
        if firebase_put(f"training/games/{gid}", payload):
            jumlah += 1
            ada.add(gid)
        else:
            return jumlah, config.PESAN_GALAT_FIREBASE or tr(
                "Failed to upload some games.",
                "Gagal mengunggah sebagian permainan.")
    return jumlah, ""

def ml_ambil_model_cloud():
    hasil = {'status': 'gagal', 'pesan': '', 'terakhir_cloud': 0.0,
             'diperbarui_cloud': 0.0}
    if requests is None:
        hasil['pesan'] = tr("The 'requests' library is not installed.",
                            "Library 'requests' belum terpasang.")
        return hasil
    data = firebase_get(PATH_MODEL_CLOUD)
    if data is GAGAL_FIREBASE:
        hasil['pesan'] = config.PESAN_GALAT_FIREBASE or tr(
            "Failed to fetch the model from Firebase.",
            "Gagal mengambil model dari Firebase.")
        return hasil
    if not isinstance(data, dict):
        hasil['status'] = 'kosong'
        hasil['pesan'] = tr("The cloud model is not available yet.",
                              "Model cloud belum tersedia.")
        return hasil
    try:
        cloud_ts = float(data.get('diperbarui', 0.0) or 0.0)
    except (TypeError, ValueError):
        cloud_ts = 0.0
    if cloud_ts <= 0.0:
        hasil['pesan'] = tr("The cloud model has no timestamp.",
                             "Model cloud tidak memiliki stempel waktu.")
        return hasil
    hasil['diperbarui_cloud'] = cloud_ts
    penanda = _baca_penanda_sinkron()
    try:
        sudah = float(penanda.get('diperbarui', 0.0) or 0.0)
    except (TypeError, ValueError):
        sudah = 0.0
    if cloud_ts <= sudah + 1e-6:
        hasil['status'] = 'sama'
        try:
            hasil['terakhir_cloud'] = float(penanda.get('terakhir', 0.0) or 0.0)
        except (TypeError, ValueError):
            hasil['terakhir_cloud'] = 0.0
        return hasil
    try:
        mentah = json.loads(str(data.get('model_json') or ''))
    except (TypeError, ValueError):
        hasil['pesan'] = tr("The cloud model content is corrupted/invalid.",
                               "Isi model cloud rusak/tidak valid.")
        return hasil
    if (not isinstance(mentah, dict)
            or not isinstance(mentah.get('bobot'), list)
            or len(mentah.get('bobot')) != ml_mod.JUMLAH_FITUR):
        hasil['pesan'] = tr("The cloud model content does not match this version.",
                                "Isi model cloud tidak sesuai versi.")
        return hasil
    model_cloud = ml_mod._normalisasi_model(mentah)
    try:
        cloud_terakhir = float(model_cloud.get('terakhir', 0.0) or 0.0)
    except (TypeError, ValueError):
        cloud_terakhir = 0.0
    try:
        lokal_terakhir = float(ml_mod.muat_model().get('terakhir', 0.0) or 0.0)
    except (TypeError, ValueError):
        lokal_terakhir = 0.0
    hasil['terakhir_cloud'] = cloud_terakhir
    if lokal_terakhir > cloud_terakhir + 1e-6:
        hasil['status'] = 'lokal_lebih_baru'
        return hasil

    ml_mod._kosongkan_ledger_lokal()
    ml_mod.simpan_model(model_cloud)
    penanda = _baca_penanda_sinkron()
    penanda.update({
        'diperbarui': cloud_ts,
        'n_games': int(model_cloud.get('n_games', 0) or 0),
        'n_samples': int(model_cloud.get('n_samples', 0) or 0),
        'terakhir': cloud_terakhir,
    })
    _simpan_penanda_sinkron(penanda)
    hasil['status'] = 'baru'
    return hasil

def ml_sinkron_penuh(turun=True, naik=True, kalibrasi=False, epoch=2,
                     maks_kalibrasi=6, maks_unggah=150):
    auth_mod.pastikan_token()
    laporan = {
        'ok': False,
        'game_cloud': 0,
        'model_cloud': 'tidak dicek',
        'terakhir_cloud': 0.0,
        'game_baru': 0,
        'contoh_baru': 0,
        'game_diunggah': 0,
        'model_diunggah': False,
        'kalibrasi': None,
        'kalibrasi_dijalankan': False,
        'total_game': len(ml_mod.baca_game_lokal()),
        'pesan': '',
        'pesan_model': '',
    }
    jaringan = requests is not None
    if requests is None:
        laporan['pesan'] = tr("The 'requests' library is not installed.",
                              "Library 'requests' belum terpasang.")

    data_cloud = None
    if jaringan and (turun or naik):
        data_cloud, pesan_game = _cloud_games_mentah()
        if data_cloud is None:
            laporan['pesan'] = pesan_game
    if jaringan and turun and data_cloud is not None:
        games_cloud = _parse_game_cloud(data_cloud)
        laporan['game_cloud'] = ml_mod.gabung_game_lokal(games_cloud)
        info_model = ml_ambil_model_cloud()
        laporan['model_cloud'] = info_model.get('status', 'gagal')
        laporan['terakhir_cloud'] = float(
            info_model.get('terakhir_cloud', 0.0) or 0.0)
        if info_model.get('status') == 'gagal':
            laporan['pesan_model'] = info_model.get('pesan', '')

    games = ml_mod.baca_game_lokal()
    model = ml_mod.muat_model()
    game_baru = 0
    contoh_baru = 0
    for g in games:
        try:
            samples = _ml_proses_game(g, model, epoch=epoch)
        except Exception:
            samples = 0
        if samples:
            contoh_baru += samples
            game_baru += 1
    if game_baru:
        ml_mod.simpan_model(model)
    laporan['game_baru'] = game_baru
    laporan['contoh_baru'] = contoh_baru
    laporan['total_game'] = len(games)

    if kalibrasi:
        try:
            laporan['kalibrasi'] = kalibrasi_ulasan(
                model, maks_game=maks_kalibrasi)
            ml_mod.simpan_model(model)
            laporan['kalibrasi_dijalankan'] = True
        except Exception:
            laporan['kalibrasi'] = None

    if jaringan and naik and data_cloud is not None:
        diunggah, pesan_up = ml_unggah_game_hilang(
            data_cloud, maks_unggah=maks_unggah)
        laporan['game_diunggah'] = diunggah
        if pesan_up and not laporan['pesan']:
            laporan['pesan'] = pesan_up

        perlu_model = False
        status_model = laporan['model_cloud']
        if game_baru > 0 or laporan['kalibrasi_dijalankan']:
            perlu_model = True
        elif status_model in ('kosong', 'lokal_lebih_baru', 'gagal',
                              'tidak dicek'):
            perlu_model = True
        elif status_model == 'sama':
            try:
                lokal_terakhir = float(
                    ml_mod.muat_model().get('terakhir', 0.0) or 0.0)
            except (TypeError, ValueError):
                lokal_terakhir = 0.0
            cloud_terakhir = float(laporan.get('terakhir_cloud', 0.0) or 0.0)
            if lokal_terakhir > cloud_terakhir + 1e-6:
                perlu_model = True
        if perlu_model:
            ok_model, pesan_model = ml_unggah_model(ml_mod.muat_model())
            laporan['model_diunggah'] = bool(ok_model)
            if (not ok_model and 'disabled' not in (pesan_model or '').lower()
                    and 'dinonaktifkan' not in (pesan_model or '')):
                laporan['pesan_model'] = pesan_model

    laporan['ok'] = bool(jaringan and not laporan['pesan']
                         and not laporan['pesan_model'])
    return laporan

def ml_latih_dari_lokal(sinkron=False, epoch=2, kalibrasi=True,
                        maks_kalibrasi=6, maks_unggah=0):
    laporan = ml_sinkron_penuh(
        turun=bool(sinkron), naik=True, kalibrasi=kalibrasi,
        epoch=epoch, maks_kalibrasi=maks_kalibrasi, maks_unggah=maks_unggah)
    pesan_cloud = laporan.get('pesan') or laporan.get('pesan_model') or ""
    return {
        'game_baru': laporan.get('game_baru', 0),
        'contoh_baru': laporan.get('contoh_baru', 0),
        'game_cloud': laporan.get('game_cloud', 0),
        'pesan_cloud': pesan_cloud,
        'total_game': laporan.get('total_game', 0),
        'kalibrasi': laporan.get('kalibrasi'),
        'sinkron': laporan,
    }

def _ringkas_sinkron_cloud(laporan):
    if not isinstance(laporan, dict):
        return None
    if laporan.get('ok'):
        bagian = []
        if laporan.get('game_cloud'):
            bagian.append(f"+{laporan['game_cloud']} game cloud")
        if laporan.get('game_baru'):
            bagian.append(tr(f"+{laporan['game_baru']} trained",
                              f"+{laporan['game_baru']} dilatih"))
        if laporan.get('game_diunggah'):
            bagian.append(tr(f"{laporan['game_diunggah']} games uploaded",
                                   f"{laporan['game_diunggah']} game diunggah"))
        if laporan.get('model_diunggah'):
            bagian.append(tr("model uploaded", "model diunggah"))
        elif laporan.get('model_cloud') == 'baru':
            bagian.append(tr("model downloaded", "model diunduh"))
        if not bagian:
            bagian.append(tr("already up to date", "sudah terbaru"))
        return tr("Cloud sync        : OK (", "Sinkron cloud     : OK (") + ", ".join(bagian) + ")"
    pesan = laporan.get('pesan_model') or laporan.get('pesan') or tr('unknown', 'tidak diketahui')
    if ('Rules' in pesan or config.firebase_ditolak(pesan)
            or 'training/model' in pesan or 'rules' in pesan.lower()):
        pesan = tr(
            "Rules do not support training/model yet; paste the latest Rules, then Publish again",
            "Rules belum mendukung training/model; tempel ulang Rules terbaru lalu Publish ulang")
    elif len(pesan) > 70:
        pesan = pesan[:67] + '...'
    return tr("Cloud sync        : FAILED (", "Sinkron cloud     : GAGAL (") + pesan + ")"

def _teks_status_ml(laporan_sinkron=None):
    r = ml_mod.ringkasan_model()
    pl = r.get('per_level') or {}
    ind = bahasa_aktif() == 'id'
    baris_level = []
    for lv in ('1', '2', '3'):
        info = pl.get(lv) or {}
        if ind:
            baris_level.append(
                f"  - {NAMA_LEVEL.get(int(lv), 'LEVEL ' + lv):<6}: "
                f"{info.get('n_games', 0)} permainan | "
                f"{info.get('n_samples', 0)} contoh | "
                f"bobot ML {int(round(float(info.get('alpha', 0.0)) * 100))}% "
                f"(maks {int(round(r['batas_level'].get(int(lv), 0) * 100))}%)")
        else:
            baris_level.append(
                f"  - {NAMA_LEVEL.get(int(lv), 'LEVEL ' + lv):<6}: "
                f"{info.get('n_games', 0)} games | "
                f"{info.get('n_samples', 0)} samples | "
                f"ML weight {int(round(float(info.get('alpha', 0.0)) * 100))}% "
                f"(max {int(round(r['batas_level'].get(int(lv), 0) * 100))}%)")
    ul = r.get('ulasan') or {}
    if ind:
        baris = [
            f"Data latih lokal : {r['game_lokal']} permainan "
            f"({r['game_belum_terlatih']} belum dilatih)",
        ]
    else:
        baris = [
            f"Local training data: {r['game_lokal']} games "
            f"({r['game_belum_terlatih']} not trained yet)",
        ]
    if laporan_sinkron is not None:
        ringkas = _ringkas_sinkron_cloud(laporan_sinkron)
        if ringkas:
            baris.append(ringkas)
    if ind:
        baris += [
            f"Model global     : {r['n_games']} permainan | {r['n_samples']} contoh posisi",
            f"Bobot ML global  : {int(round(r['alpha'] * 100))}% (maks 22%)",
            "Model per tingkat (batas kekuatan ML):",
        ] + baris_level + [
            f"Pembukaan terdata: {r['pembukaan_terdata']} baris",
            f"Kalibrasi ulasan : {ul.get('n_game', 0)} permainan | "
            f"{ul.get('n_langkah', 0)} langkah",
            f"  ambang wp loss : excellent<={ul.get('t_excellent', 2.0):.1f}% "
            f"good<={ul.get('t_good', 5.0):.1f}% "
            f"inaccuracy<={ul.get('t_inaccuracy', 10.0):.1f}% "
            f"mistake<={ul.get('t_mistake', 20.0):.1f}%",
            f"  rumus akurasi  : bonus={ul.get('akurasi_bonus', 120.0):.1f} "
            f"skala={ul.get('akurasi_skala', 0.12):.2f} "
            f"offset={ul.get('akurasi_offset', 8.0):.1f}",
            f"Folder data      : {ml_mod.folder_data()}",
            "",
            "Cara pakai:",
            "  - catur-cli --ml-status   : sinkron otomatis + lihat status model.",
            "  - catur-cli --latih-ml    : latih ulang dari data lokal lalu unggah.",
            "  - catur-cli --sync-ml     : tarik data cloud, latih, unggah model.",
            "  - catur-cli --train 500   : latihan bot-vs-bot tanpa UI (data baru).",
        ]
    else:
        baris += [
            f"Global model     : {r['n_games']} games | {r['n_samples']} position samples",
            f"Global ML weight : {int(round(r['alpha'] * 100))}% (max 22%)",
            "Model per level (ML strength limit):",
        ] + baris_level + [
            f"Openings recorded: {r['pembukaan_terdata']} lines",
            f"Review calibration: {ul.get('n_game', 0)} games | "
            f"{ul.get('n_langkah', 0)} moves",
            f"  wp loss cutoff : excellent<={ul.get('t_excellent', 2.0):.1f}% "
            f"good<={ul.get('t_good', 5.0):.1f}% "
            f"inaccuracy<={ul.get('t_inaccuracy', 10.0):.1f}% "
            f"mistake<={ul.get('t_mistake', 20.0):.1f}%",
            f"  accuracy formula: bonus={ul.get('akurasi_bonus', 120.0):.1f} "
            f"scale={ul.get('akurasi_skala', 0.12):.2f} "
            f"offset={ul.get('akurasi_offset', 8.0):.1f}",
            f"Data folder      : {ml_mod.folder_data()}",
            "",
            "How to use:",
            "  - catur-cli --ml-status   : auto sync + show model status.",
            "  - catur-cli --latih-ml    : retrain from local data, then upload.",
            "  - catur-cli --sync-ml     : pull cloud data, train, upload model.",
            "  - catur-cli --train 500   : bot-vs-bot training without UI (new data).",
        ]
    return "\n".join(baris)

def _cetak_hasil_kalibrasi(hasil):
    if not hasil:
        print(tr("Review calibration: skipped (not enough new data).",
                 "Kalibrasi ulasan : dilewati (belum cukup data baru)."))
        return
    print(tr(f"Review calibration: {hasil.get('dikalibrasi', 0)} games, "
             f"{hasil.get('langkah', 0)} moves analyzed.",
             f"Kalibrasi ulasan : {hasil.get('dikalibrasi', 0)} permainan, "
             f"{hasil.get('langkah', 0)} langkah dianalisis."))
    amb = hasil.get('ambang')
    if amb:
        print(tr(f"  win% loss cutoff: excellent<={amb['t_excellent']:.2f}% "
                 f"good<={amb['t_good']:.2f}% "
                 f"inaccuracy<={amb['t_inaccuracy']:.2f}% "
                 f"mistake<={amb['t_mistake']:.2f}%",
                 f"  ambang win% loss: excellent<={amb['t_excellent']:.2f}% "
                 f"good<={amb['t_good']:.2f}% "
                 f"inaccuracy<={amb['t_inaccuracy']:.2f}% "
                 f"mistake<={amb['t_mistake']:.2f}%"))
