import json
import math
import os
import random
import secrets
import time
from pathlib import Path

VERSI_MODEL = 2
VERSI_ULASAN = 2
JUMLAH_FITUR = 12

MAKS_INGATAN = 1500

BATAS_BLEND = {1: 0.10, 2: 0.16, 3: 0.24}
BATAS_BLEND_DEFAULT = 0.22

AMBANG_ULASAN_DEFAULT = {
    "versi_ulasan": VERSI_ULASAN,
    "t_excellent": 2.0,
    "t_good": 5.0,
    "t_inaccuracy": 10.0,
    "t_mistake": 20.0,
    "akurasi_bonus": 120.0,
    "akurasi_skala": 0.12,
    "akurasi_offset": 8.0,
    "n_game": 0,
    "n_langkah": 0,
    "game_terlatih": [],
}

NAMA_FITUR = (
    "material",
    "kontrol_pusat",
    "pion_maju",
    "pengembangan",
    "keamanan_raja",
    "struktur_pion",
    "pasangan_gajah",
    "benteng_aktif",
    "aktivitas_menteri",
    "fase_permainan",
    "material_x_fase",
    "banyak_material",
)

_CACHE_MODEL = None
_CACHE_PATH = None
_CACHE_LEDGER = None
_CACHE_LEDGER_PATH = None

_NILAI_CP = {'p': 100, 'n': 320, 'b': 330, 'r': 500, 'q': 900, 'k': 0}
_PUSAT = {(3, 3), (3, 4), (4, 3), (4, 4)}

def folder_data():
    dasar = os.environ.get("CATUR_CLI_HOME", "").strip()
    if dasar:
        return Path(dasar) / "ml"
    return Path.home() / ".catur-cli" / "ml"

def path_model():
    return folder_data() / "model.json"

def path_training():
    return folder_data() / "training.jsonl"

def path_ledger():
    return folder_data() / "terlatih_lokal.txt"

def _pastikan_folder():
    try:
        folder_data().mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

def id_terlatih_lokal():
    global _CACHE_LEDGER, _CACHE_LEDGER_PATH
    lokasi = str(path_ledger())
    if _CACHE_LEDGER is not None and _CACHE_LEDGER_PATH == lokasi:
        return _CACHE_LEDGER
    data = set()
    try:
        with open(lokasi, "r", encoding="utf-8") as f:
            for baris in f:
                b = baris.strip()
                if b:
                    data.add(b)
    except OSError:
        pass
    _CACHE_LEDGER = data
    _CACHE_LEDGER_PATH = lokasi
    return data

def sudah_terlatih_lokal(gid):
    gid = str(gid or "")
    return bool(gid) and gid in id_terlatih_lokal()

def _tambah_id_terlatih_lokal_banyak(daftar_id):
    data = id_terlatih_lokal()
    baru = []
    for gid in daftar_id or []:
        gid = str(gid or "").strip()
        if gid and gid not in data:
            data.add(gid)
            baru.append(gid)
    if not baru:
        return 0
    _pastikan_folder()
    try:
        with open(path_ledger(), "a", encoding="utf-8") as f:
            f.write("\n".join(baru) + "\n")
    except OSError:
        pass
    return len(baru)

def catat_id_terlatih_lokal(gid):
    gid = str(gid or "").strip()
    if not gid:
        return
    if gid in id_terlatih_lokal():
        return
    _tambah_id_terlatih_lokal_banyak([gid])

def _id_ingatan_model(data):
    if not isinstance(data, dict):
        return []
    hasil = []
    for kunci in ("game_terlatih", "stat_game"):
        daftar = data.get(kunci)
        if isinstance(daftar, list):
            hasil.extend(str(x) for x in daftar if x)
    per_level = data.get("per_level")
    if isinstance(per_level, dict):
        for sub in per_level.values():
            if isinstance(sub, dict):
                daftar = sub.get("game_terlatih")
                if isinstance(daftar, list):
                    hasil.extend(str(x) for x in daftar if x)
    ulasan = data.get("ulasan")
    if isinstance(ulasan, dict):
        daftar = ulasan.get("game_terlatih")
        if isinstance(daftar, list):
            hasil.extend(str(x) for x in daftar if x)
    return hasil

def _kosongkan_ledger_lokal():
    global _CACHE_LEDGER, _CACHE_LEDGER_PATH
    _CACHE_LEDGER = set()
    _CACHE_LEDGER_PATH = str(path_ledger())
    try:
        path_ledger().unlink()
    except OSError:
        pass

def _submodel_kosong():
    return {
        "bobot": [0.0] * JUMLAH_FITUR,
        "bias": 0.0,
        "n_samples": 0,
        "n_games": 0,
        "game_terlatih": [],
    }

def _normalisasi_submodel(data):
    dasar = _submodel_kosong()
    if not isinstance(data, dict):
        return dasar
    try:
        bobot = [float(x) for x in data.get("bobot", [])]
    except (TypeError, ValueError):
        bobot = []
    if len(bobot) == JUMLAH_FITUR:
        dasar["bobot"] = bobot
    try:
        dasar["bias"] = max(-8.0, min(8.0, float(data.get("bias", 0.0) or 0.0)))
    except (TypeError, ValueError):
        pass
    for k in ("n_samples", "n_games"):
        try:
            dasar[k] = max(0, int(data.get(k, 0) or 0))
        except (TypeError, ValueError):
            pass
    gt = data.get("game_terlatih")
    if isinstance(gt, list):
        dasar["game_terlatih"] = [str(x) for x in gt][-MAKS_INGATAN:]
    return dasar

def _normalisasi_ulasan(data):
    hasil = dict(AMBANG_ULASAN_DEFAULT)
    hasil["game_terlatih"] = []
    if not isinstance(data, dict):
        return hasil

    for k in ("n_game", "n_langkah"):
        try:
            hasil[k] = max(0, int(data.get(k, 0) or 0))
        except (TypeError, ValueError):
            pass
    gt = data.get("game_terlatih")
    if isinstance(gt, list):
        hasil["game_terlatih"] = [str(x) for x in gt][-1000:]
    try:
        versi = int(data.get("versi_ulasan", 1) or 1)
    except (TypeError, ValueError):
        versi = 1
    if versi < VERSI_ULASAN:
        hasil["n_game"] = 0
        hasil["n_langkah"] = 0
        return hasil
    batas = {
        "t_excellent": (0.5, 4.0),
        "t_good": (1.5, 9.0),
        "t_inaccuracy": (3.0, 18.0),
        "t_mistake": (7.0, 35.0),
        "akurasi_bonus": (100.0, 140.0),
        "akurasi_skala": (0.04, 0.22),
        "akurasi_offset": (1.0, 14.0),
    }
    for k, (lo, hi) in batas.items():
        try:
            v = float(data.get(k, hasil[k]) or hasil[k])
        except (TypeError, ValueError):
            v = hasil[k]
        hasil[k] = max(lo, min(hi, v))

    hasil["t_good"] = max(hasil["t_good"], hasil["t_excellent"] + 0.4)
    hasil["t_inaccuracy"] = max(hasil["t_inaccuracy"], hasil["t_good"] + 0.8)
    hasil["t_mistake"] = max(hasil["t_mistake"], hasil["t_inaccuracy"] + 1.5)
    hasil["versi_ulasan"] = VERSI_ULASAN
    return hasil

def model_kosong():
    return {
        "versi": VERSI_MODEL,
        "bobot": [0.0] * JUMLAH_FITUR,
        "bias": 0.0,
        "n_samples": 0,
        "n_games": 0,
        "game_terlatih": [],
        "pembukaan": {},
        "riwayat_buka": {},
        "per_level": {},
        "ulasan": _normalisasi_ulasan(None),
        "stat_game": [],
        "terakhir": 0.0,
    }

def _normalisasi_model(data):
    dasar = model_kosong()
    if not isinstance(data, dict):
        return dasar
    try:
        bobot = [float(x) for x in data.get("bobot", [])]
    except (TypeError, ValueError):
        bobot = []
    if len(bobot) != JUMLAH_FITUR:
        bobot = [0.0] * JUMLAH_FITUR
    dasar["bobot"] = bobot
    try:
        dasar["bias"] = float(data.get("bias", 0.0) or 0.0)
    except (TypeError, ValueError):
        pass
    try:
        dasar["n_samples"] = int(data.get("n_samples", 0) or 0)
    except (TypeError, ValueError):
        pass
    try:
        dasar["n_games"] = int(data.get("n_games", 0) or 0)
    except (TypeError, ValueError):
        pass
    gt = data.get("game_terlatih")
    dasar["game_terlatih"] = ([str(x) for x in gt][-MAKS_INGATAN:]
                              if isinstance(gt, list) else [])
    sg = data.get("stat_game")
    dasar["stat_game"] = ([str(x) for x in sg][-MAKS_INGATAN:]
                          if isinstance(sg, list) else [])
    pemb = data.get("pembukaan")
    if isinstance(pemb, dict):
        bersih = {}
        for level, isi in pemb.items():
            if not isinstance(isi, dict):
                continue
            level_bersih = {}
            for nama, stat in isi.items():
                if not isinstance(stat, dict):
                    continue
                try:
                    n = int(stat.get("n", 0) or 0)
                    skor = float(stat.get("skor", 0.0) or 0.0)
                except (TypeError, ValueError):
                    continue
                if n > 0:
                    level_bersih[str(nama)] = {"n": n, "skor": skor}
            bersih[str(level)] = level_bersih
        dasar["pembukaan"] = bersih
    try:
        dasar["terakhir"] = float(data.get("terakhir", 0.0) or 0.0)
    except (TypeError, ValueError):
        pass
    rb = data.get("riwayat_buka")
    if isinstance(rb, dict):
        bersih_rb = {}
        for kunci, daftar in rb.items():
            if isinstance(daftar, list):
                bersih_rb[str(kunci)] = [str(x) for x in daftar][-12:]
        dasar["riwayat_buka"] = bersih_rb
    pl = data.get("per_level")
    if isinstance(pl, dict):
        bersih_pl = {}
        for lv in ("1", "2", "3"):
            if lv in pl:
                bersih_pl[lv] = _normalisasi_submodel(pl.get(lv))
        dasar["per_level"] = bersih_pl
    dasar["ulasan"] = _normalisasi_ulasan(data.get("ulasan"))
    return dasar

def reset_cache():
    global _CACHE_MODEL, _CACHE_PATH, _CACHE_LEDGER, _CACHE_LEDGER_PATH
    _CACHE_MODEL = None
    _CACHE_PATH = None
    _CACHE_LEDGER = None
    _CACHE_LEDGER_PATH = None

def muat_model():
    global _CACHE_MODEL, _CACHE_PATH
    lokasi = str(path_model())
    if _CACHE_MODEL is not None and _CACHE_PATH == lokasi:
        return _CACHE_MODEL
    data = None
    try:
        with open(lokasi, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError, TypeError):
        data = None
    if data is None and not os.path.exists(lokasi):
        _kosongkan_ledger_lokal()
    elif isinstance(data, dict) and not os.path.exists(path_ledger()):
        _tambah_id_terlatih_lokal_banyak(_id_ingatan_model(data))
    model = _normalisasi_model(data)
    _CACHE_MODEL = model
    _CACHE_PATH = lokasi
    return model

def simpan_model(model):
    global _CACHE_MODEL, _CACHE_PATH
    mentah = model
    model = _normalisasi_model(model)
    lokasi = path_model()
    _pastikan_folder()
    if not os.path.exists(path_ledger()):
        _tambah_id_terlatih_lokal_banyak(_id_ingatan_model(mentah))
    sementara = Path(str(lokasi) + f".tmp{secrets.token_hex(3)}")
    try:
        with open(sementara, "w", encoding="utf-8") as f:
            json.dump(model, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(sementara, lokasi)
    except OSError:
        try:
            sementara.unlink()
        except OSError:
            pass
    _CACHE_MODEL = model
    _CACHE_PATH = str(lokasi)
    return model

def ekstrak_fitur(grid):
    mat_w = mat_b = 0
    pusat_w = pusat_b = 0
    maju_w = maju_b = 0
    dev_w = dev_b = 0
    bishop_w = bishop_b = 0
    rook_w = rook_b = 0
    queen_act_w = queen_act_b = 0
    king_w = king_b = 0

    pion_file_w = [0] * 8
    pion_file_b = [0] * 8
    all_pawn_files = [0] * 8
    rook_pos_w = []
    rook_pos_b = []

    for r in range(8):
        baris = grid[r]
        for c in range(8):
            b = baris[c]
            if b == '.' or b == '' or b is None:
                continue
            jenis = b.lower()
            putih = b.isupper()
            nilai = _NILAI_CP.get(jenis, 0)
            if putih:
                mat_w += nilai
            else:
                mat_b += nilai

            if (r, c) in _PUSAT:
                if putih:
                    pusat_w += 1
                else:
                    pusat_b += 1

            if jenis == 'p':
                all_pawn_files[c] += 1
                if putih:
                    pion_file_w[c] += 1
                    maju_w += max(0, 6 - r)
                else:
                    pion_file_b[c] += 1
                    maju_b += max(0, r - 1)
            elif jenis in ('n', 'b'):
                if putih:
                    if r < 7:
                        dev_w += 1
                    if jenis == 'b':
                        bishop_w += 1
                else:
                    if r > 0:
                        dev_b += 1
                    if jenis == 'b':
                        bishop_b += 1
            elif jenis == 'r':
                if putih:
                    rook_pos_w.append((r, c))
                else:
                    rook_pos_b.append((r, c))
            elif jenis == 'q':
                if putih:
                    if r < 7 or c in (3, 4):
                        queen_act_w += 1
                    if (r, c) in _PUSAT:
                        queen_act_w += 1
                else:
                    if r > 0 or c in (3, 4):
                        queen_act_b += 1
                    if (r, c) in _PUSAT:
                        queen_act_b += 1
            elif jenis == 'k':
                if putih:
                    if r == 7 and c in (6, 2, 7, 0):
                        king_w += 1
                    elif r < 7 or c in (3, 4):
                        king_w -= 1
                else:
                    if r == 0 and c in (6, 2, 7, 0):
                        king_b += 1
                    elif r > 0 or c in (3, 4):
                        king_b -= 1

    for (r, c) in rook_pos_w:
        if all_pawn_files[c] == 0:
            rook_w += 1
    for (r, c) in rook_pos_b:
        if all_pawn_files[c] == 0:
            rook_b += 1

    def _kelemahan_pion(files):
        ganda = sum(max(0, n - 1) for n in files)
        terisolasi = 0
        for i, n in enumerate(files):
            if n <= 0:
                continue
            kiri = files[i - 1] if i > 0 else 0
            kanan = files[i + 1] if i < 7 else 0
            if kiri == 0 and kanan == 0:
                terisolasi += n
        return ganda + terisolasi

    lemah_w = _kelemahan_pion(pion_file_w)
    lemah_b = _kelemahan_pion(pion_file_b)

    non_pion = (mat_w + mat_b) - 100 * (sum(pion_file_w) + sum(pion_file_b))
    fase = max(0.0, min(1.0, non_pion / 6400.0))
    mat_diff = mat_w - mat_b
    mat_f = mat_diff / 400.0

    fitur = [
        mat_f,
        (pusat_w - pusat_b) / 4.0,
        (maju_w - maju_b) / 16.0,
        (dev_w - dev_b) / 4.0,
        (king_w - king_b) / 2.0,
        (lemah_b - lemah_w) / 4.0,
        (1.0 if bishop_w >= 2 else 0.0) - (1.0 if bishop_b >= 2 else 0.0),
        (rook_w - rook_b) / 2.0,
        (queen_act_w - queen_act_b) / 2.0,
        fase,
        mat_f * fase,
        (mat_w + mat_b) / 6400.0,
    ]
    return fitur

def _sigmoid(z):
    if z >= 35:
        return 1.0
    if z <= -35:
        return 0.0
    try:
        return 1.0 / (1.0 + math.exp(-z))
    except OverflowError:
        return 0.0 if z < 0 else 1.0

def prediksi_skor_putih(fitur, model=None):
    m = model if model is not None else muat_model()
    z = float(m.get("bias", 0.0))
    bobot = m.get("bobot") or []
    for i in range(min(JUMLAH_FITUR, len(bobot), len(fitur))):
        z += float(bobot[i]) * float(fitur[i])
    return _sigmoid(z)

def prediksi_cp_putih(fitur, model=None):
    p = prediksi_skor_putih(fitur, model)
    p = max(0.02, min(0.98, p))
    cp = 400.0 * math.log(p / (1.0 - p))
    return max(-1200.0, min(1200.0, cp))

def _kekuatan_dari(n, cap):
    if n <= 1:
        return 0.0
    return min(cap, 0.02 + (n - 1) * 0.03)

def kekuatan_blend(model=None, level=None):
    m = model if model is not None else muat_model()
    try:
        lv = int(level) if level is not None else 0
    except (TypeError, ValueError):
        lv = 0
    if lv in BATAS_BLEND:
        sub = (m.get("per_level") or {}).get(str(lv)) or {}
        ns = int(sub.get("n_games", 0) or 0)
        if ns >= 2:
            return _kekuatan_dari(ns, BATAS_BLEND[lv])
        ng = int(m.get("n_games", 0) or 0)
        if ng >= 3:
            return min(BATAS_BLEND[lv], 0.015 + (ng - 3) * 0.002)
        return 0.0
    n = int(m.get("n_games", 0) or 0)
    if n < 3:
        return 0.0
    return min(BATAS_BLEND_DEFAULT, 0.03 + (n - 3) * 0.004)

def nilai_ml_putih(grid, model=None, level=None):
    m = model if model is not None else muat_model()
    try:
        lv = int(level) if level is not None else 0
    except (TypeError, ValueError):
        lv = 0
    sub = (m.get("per_level") or {}).get(str(lv)) if lv in BATAS_BLEND else None
    pakai_sub = bool(sub and int(sub.get("n_games", 0) or 0) >= 2)
    alpha = kekuatan_blend(m, level=lv if lv in BATAS_BLEND else None)
    if alpha <= 0.0:
        return 0.0, 0.0
    try:
        fitur = ekstrak_fitur(grid)
        sumber = sub if pakai_sub else m
        return prediksi_cp_putih(fitur, sumber), alpha
    except Exception:
        return 0.0, 0.0

def parameter_ulasan(model=None):
    m = model if model is not None else muat_model()
    data = m.get("ulasan")
    if not isinstance(data, dict):
        data = {}
    hasil = dict(AMBANG_ULASAN_DEFAULT)
    for k, v in data.items():
        if k == "game_terlatih":
            continue
        hasil[k] = v
    hasil["game_terlatih"] = list(data.get("game_terlatih") or [])
    return hasil

def latih_contoh(model, contoh, epoch=2, lr=0.08):
    if not contoh:
        return model
    bobot = model.setdefault("bobot", [0.0] * JUMLAH_FITUR)
    if len(bobot) != JUMLAH_FITUR:
        bobot = [0.0] * JUMLAH_FITUR
        model["bobot"] = bobot
    bias = float(model.get("bias", 0.0) or 0.0)
    data = list(contoh)
    for _ in range(max(1, int(epoch))):
        random.shuffle(data)
        for fitur, target in data:
            z = bias
            for i in range(JUMLAH_FITUR):
                z += bobot[i] * fitur[i]
            p = _sigmoid(z)
            galat = p - target
            for i in range(JUMLAH_FITUR):
                bobot[i] -= lr * (galat * fitur[i] + 1e-4 * bobot[i])
            bias -= lr * galat
    model["bias"] = max(-8.0, min(8.0, bias))
    for i in range(JUMLAH_FITUR):
        bobot[i] = max(-8.0, min(8.0, bobot[i]))
    return model

def catat_pembukaan(level, buka_id, skor_hitam, model=None):
    if not buka_id:
        return
    m = model if model is not None else muat_model()
    pemb = m.setdefault("pembukaan", {})
    level_stat = pemb.setdefault(str(int(level)), {})
    stat = level_stat.setdefault(str(buka_id), {"n": 0, "skor": 0.0})
    stat["n"] = int(stat.get("n", 0)) + 1
    stat["skor"] = float(stat.get("skor", 0.0)) + float(skor_hitam)
    return m

def pilih_kandidat(level, kandidat, langkah_map=None, kunci=None, ingat=True):
    daftar = [str(x) for x in kandidat]
    if not daftar:
        return None
    if len(daftar) == 1 and not langkah_map:
        return daftar[0]
    m = muat_model()
    stats = (m.get("pembukaan") or {}).get(str(int(level)), {})
    peta = langkah_map or {}
    kelompok = {}
    for k in daftar:
        mv = str(peta.get(k) or k)
        kelompok.setdefault(mv, []).append(k)

    kunci_r = str(kunci) if kunci is not None else str(int(level))
    riwayat_b = m.setdefault("riwayat_buka", {})
    rec_move = ([str(x) for x in (riwayat_b.get(kunci_r) or [])][-8:]
                if ingat else [])
    total = sum(int((stats.get(k) or {}).get("n", 0) or 0)
                for k in daftar) + 1

    opsi = []
    for mv, ids in kelompok.items():
        n = sum(int((stats.get(k) or {}).get("n", 0) or 0) for k in ids)
        skor = sum(float((stats.get(k) or {}).get("skor", 0.0) or 0.0)
                   for k in ids)

        rata = (skor + 1.0) / (n + 2.0)
        eksplorasi = 0.35 * math.sqrt(math.log(total + 1.0) / (n + 1.0))
        penalti = 0.0
        if rec_move:
            if rec_move[-1] == mv:
                penalti += 1.15
            elif mv in rec_move[-3:]:
                penalti += 0.55
            elif mv in rec_move:
                penalti += 0.20

        derau = random.uniform(0.0, 0.42)
        nilai = rata + eksplorasi + derau - penalti
        opsi.append((nilai, mv, ids))

    suhu = 0.22
    maks = max(x[0] for x in opsi)
    bobot = [math.exp((x[0] - maks) / suhu) for x in opsi]
    total_bobot = sum(bobot) or 1.0
    undi = random.random() * total_bobot
    akum = 0.0
    mv_terpilih, ids_terpilih = opsi[0][1], opsi[0][2]
    for (nilai, mv, ids), w in zip(opsi, bobot):
        akum += w
        if undi <= akum:
            mv_terpilih, ids_terpilih = mv, ids
            break

    if len(ids_terpilih) == 1:
        id_terpilih = ids_terpilih[0]
    else:
        kandidat_baris = []
        for k in ids_terpilih:
            st = stats.get(k) or {}
            nk = int(st.get("n", 0) or 0)
            sk = float(st.get("skor", 0.0) or 0.0)
            v = (sk + 1.0) / (nk + 2.0) + random.uniform(0.0, 0.45)
            if rec_move and len(ids_terpilih) == 1:
                v -= 0.0
            kandidat_baris.append((v, k))
        maks_b = max(v for v, _ in kandidat_baris)
        wb = [math.exp((v - maks_b) / 0.25) for v, _ in kandidat_baris]
        undi_b = random.random() * (sum(wb) or 1.0)
        ak = 0.0
        id_terpilih = kandidat_baris[0][1]
        for (_, k), w in zip(kandidat_baris, wb):
            ak += w
            if undi_b <= ak:
                id_terpilih = k
                break

    if ingat:
        rec_move.append(mv_terpilih)
        riwayat_b[kunci_r] = rec_move[-8:]
    return id_terpilih

def id_baru():
    return secrets.token_hex(6)

def simpan_game_lokal(game):
    if not isinstance(game, dict) or not game.get("id"):
        return False
    _pastikan_folder()
    try:
        with open(path_training(), "a", encoding="utf-8") as f:
            f.write(json.dumps(game, ensure_ascii=False, separators=(",", ":")) + "\n")
        return True
    except OSError:
        return False

def baca_game_lokal():
    hasil = []
    try:
        with open(path_training(), "r", encoding="utf-8") as f:
            for baris in f:
                baris = baris.strip()
                if not baris:
                    continue
                try:
                    data = json.loads(baris)
                except (ValueError, TypeError):
                    continue
                if isinstance(data, dict) and data.get("id") and data.get("langkah"):
                    hasil.append(data)
    except OSError:
        return []
    return hasil

def gabung_game_lokal(games):
    if not games:
        return 0
    lokal = baca_game_lokal()
    ada = {str(g.get("id")) for g in lokal}
    baru = 0
    for g in games:
        if not isinstance(g, dict):
            continue
        gid = g.get("id")
        if not gid or str(gid) in ada:
            continue
        if not g.get("langkah"):
            continue
        simpan_game_lokal(g)
        ada.add(str(gid))
        baru += 1
    return baru

def ringkasan_model():
    m = muat_model()
    games = baca_game_lokal()
    pemb = m.get("pembukaan") or {}
    total_buka = sum(len(v) for v in pemb.values() if isinstance(v, dict))
    per_level = {}
    for lv in ("1", "2", "3"):
        sub = (m.get("per_level") or {}).get(lv) or {}
        per_level[lv] = {
            "n_games": int(sub.get("n_games", 0) or 0),
            "n_samples": int(sub.get("n_samples", 0) or 0),
            "alpha": round(kekuatan_blend(m, level=int(lv)), 3),
        }
    ul = parameter_ulasan(m)
    return {
        "n_games": int(m.get("n_games", 0) or 0),
        "n_samples": int(m.get("n_samples", 0) or 0),
        "game_lokal": len(games),
        "game_belum_terlatih": max(0, len(games) - int(m.get("n_games", 0) or 0)),
        "alpha": round(kekuatan_blend(m), 3),
        "pembukaan_terdata": total_buka,
        "bobot": [round(float(x), 4) for x in (m.get("bobot") or [])],
        "bias": round(float(m.get("bias", 0.0) or 0.0), 4),
        "versi": VERSI_MODEL,
        "per_level": per_level,
        "batas_level": dict(BATAS_BLEND),
        "ulasan": {
            "n_game": int(ul.get("n_game", 0) or 0),
            "n_langkah": int(ul.get("n_langkah", 0) or 0),
            "t_excellent": round(float(ul.get("t_excellent", 2.0)), 2),
            "t_good": round(float(ul.get("t_good", 5.0)), 2),
            "t_inaccuracy": round(float(ul.get("t_inaccuracy", 10.0)), 2),
            "t_mistake": round(float(ul.get("t_mistake", 20.0)), 2),
            "akurasi_skala": round(float(ul.get("akurasi_skala", 0.04354)), 5),
        },
    }

def waktu_sekarang():
    return time.time()
