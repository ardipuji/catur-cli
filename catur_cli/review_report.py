from .engine import (
    _urai_uci,
    eksekusi_langkah,
    notasi_langkah_papan,
    pulihkan_state,
    simpan_state,
)
from .review import _akurasi_ulasan, akurasi_ulasan

def _blok_eval(nilai_pion):
    try:
        v = float(nilai_pion)
    except (TypeError, ValueError):
        v = 0.0

    tinggi = int(round(min(8.0, max(0.0, abs(v) / 2.0))))
    blok = "▁▂▃▄▅▆▇█"
    if tinggi <= 0:
        return "▁"
    return blok[tinggi - 1]

def grafik_eval(ratings):
    if not ratings:
        return ""
    bagian = []
    for r in ratings:
        ev = r.get("eval_putih", 0.0) if isinstance(r, dict) else 0.0
        bagian.append(_blok_eval(ev))
    return "".join(bagian)

def cetak_grafik_eval(ratings, lebar=40):
    g = grafik_eval(ratings)
    if not g:
        print("(tidak ada data eval)")
        return

    if len(g) > lebar:
        g = g[:lebar] + "…"
    print("Grafik eval (Putih): " + g)

    print("  ▁ rendah  █ tinggi (relatif terhadap keunggulan Putih)")

def uci_ke_urai(uci):
    return _urai_uci(uci)

def pv_ke_san(state, putih, pv_uci):
    if not pv_uci:
        return ""
    cadangan = simpan_state()
    nota_list = []
    try:
        pulihkan_state(state)
        sisi = bool(putih)
        for uci in pv_uci:
            u = _urai_uci(uci)
            if u is None:
                break
            r1, c1, r2, c2 = u[:4]
            promosi = u[4] if len(u) > 4 else "Q"
            try:
                nota = notasi_langkah_papan(r1, c1, r2, c2, promosi)
            except Exception:
                nota = str(uci)
            nota_list.append(str(nota))

            try:
                eksekusi_langkah(r1, c1, r2, c2, promosi)
            except Exception:
                break
            sisi = not sisi
        return " ".join(nota_list)
    except Exception:
        return " ".join(str(x) for x in pv_uci)
    finally:
        pulihkan_state(cadangan)

def best_line_san(state, putih, pv_uci):
    return pv_ke_san(state, putih, pv_uci)

def cetak_penjelasan_langkah(rating, lebar=80):
    if not isinstance(rating, dict):
        print(str(rating))
        return
    kode = str(rating.get("kode", "")).upper()
    dimainkan = rating.get("dimainkan", "")
    best = rating.get("best", "")
    penjelasan = rating.get("penjelasan", "")
    best_line = rating.get("best_line") or rating.get("bestline") or ""
    print(f"[{kode}] Dimainkan: {dimainkan} | Terbaik: {best}")
    if penjelasan:
        print(f"  Alasan: {penjelasan}")
    if best_line:
        print(f"  Best line: {best_line}")

def ringkasan_statistik(ratings):
    hasil = {
        "putih": {"akurasi": None, "jumlah": {}},
        "hitam": {"akurasi": None, "jumlah": {}},
    }
    for warna in ("putih", "hitam"):
        sub = [r for r in (ratings or []) if isinstance(r, dict)
               and r.get("oleh") == warna]
        if not sub:
            continue
        jumlah = {}
        for r in sub:
            k = str(r.get("kode", "")).lower()
            jumlah[k] = jumlah.get(k, 0) + 1
        hasil[warna]["jumlah"] = jumlah
        try:
            hasil[warna]["akurasi"] = akurasi_ulasan(sub, warna)
        except Exception:
            try:
                hasil[warna]["akurasi"] = _akurasi_ulasan(sub, warna)
            except Exception:
                hasil[warna]["akurasi"] = None
    return hasil

def cetak_ringkasan_terminal(ratings):
    stat = ringkasan_statistik(ratings)
    for warna in ("putih", "hitam"):
        info = stat.get(warna, {})
        ak = info.get("akurasi")
        jumlah = info.get("jumlah") or {}
        print(f"{warna.capitalize()}: akurasi={ak}%  {jumlah}")
    cetak_grafik_eval(ratings)
