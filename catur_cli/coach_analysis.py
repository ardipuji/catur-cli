import random

from . import engine
from .engine import MATE_SKOR
from .i18n import nama_bidak, tr

def _notasi_langkah(langkah):
    r1, c1, r2, c2 = langkah[:4]
    promo = langkah[4] if len(langkah) > 4 else 'Q'
    return engine.notasi_langkah_papan(r1, c1, r2, c2, promo)

def _uci_langkah(langkah):
    r1, c1, r2, c2 = langkah[:4]
    promo = langkah[4] if len(langkah) > 4 else 'Q'
    teks = f"{engine.nama_kotak(r1, c1)}{engine.nama_kotak(r2, c2)}"
    if str(promo).upper() != 'Q':
        teks += str(promo).lower()
    return teks

def _skor_langkah(putih, langkah, kedalaman=1):
    cadangan = engine.simpan_state()
    try:
        r1, c1, r2, c2 = langkah[:4]
        promo = langkah[4] if len(langkah) > 4 else 'Q'
        engine.eksekusi_langkah(r1, c1, r2, c2, promo)
        if kedalaman <= 1:
            skor_lawan = engine._quiescence(
                not putih, -MATE_SKOR * 4, MATE_SKOR * 4, 1, 3, 0, False)
        else:
            skor_lawan = engine._search(
                not putih, kedalaman - 1, -MATE_SKOR * 4, MATE_SKOR * 4,
                1, 0, False)
        return -skor_lawan
    finally:
        engine.pulihkan_state(cadangan)

def _langkah_terbaik(putih, kedalaman=1):
    try:
        return engine._cari_root(putih, max(1, int(kedalaman)), 0, False)
    except Exception:
        return None

def analisis_langkah(r1, c1, r2, c2, putih_pemain, promosi='Q'):
    try:
        hasil = _langkah_terbaik(putih_pemain, 1)
    except Exception:
        hasil = None
    if not hasil:
        return None
    skor_terbaik, langkah_terbaik = hasil
    langkah_aktual = (r1, c1, r2, c2, promosi)
    skor_aktual = _skor_langkah(putih_pemain, langkah_aktual, 1)
    kehilangan = max(0.0, float(skor_terbaik) - float(skor_aktual))
    notasi_aktual = _notasi_langkah(langkah_aktual)
    notasi_terbaik = _notasi_langkah(langkah_terbaik)
    uci_terbaik = _uci_langkah(langkah_terbaik)
    uci_aktual = _uci_langkah(langkah_aktual)
    sama = (tuple(langkah_terbaik[:4]) == (r1, c1, r2, c2)
            and str(langkah_terbaik[4] if len(langkah_terbaik) > 4 else 'Q').upper()
            == str(promosi).upper())
    pawn = kehilangan / 100.0

    if sama or kehilangan <= 20:
        kode = 'best'
        pesan = tr(
            f"Excellent choice! {notasi_aktual} is the best move here.",
            f"Pilihan tepat! {notasi_aktual} adalah langkah terbaik di sini.")
    elif kehilangan <= 60:
        kode = 'good'
        pesan = tr(
            f"Good move — {notasi_aktual} keeps your position healthy.",
            f"Langkah bagus — {notasi_aktual} menjaga posisimu tetap sehat.")
    elif kehilangan <= 120:
        kode = 'inaccuracy'
        pesan = tr(
            f"Hmm, {notasi_aktual} is a bit inaccurate. I prefer "
            f"{notasi_terbaik} ({uci_terbaik}); about {pawn:.1f} pawns better.",
            f"Hmm, {notasi_aktual} kurang akurat. Saya lebih suka "
            f"{notasi_terbaik} ({uci_terbaik}); sekitar {pawn:.1f} pion lebih baik.")
    elif kehilangan <= 250:
        kode = 'mistake'
        pesan = tr(
            f"That's a mistake: {notasi_aktual}. {notasi_terbaik} "
            f"({uci_terbaik}) was much better — about {pawn:.1f} pawns stronger.",
            f"Itu kesalahan: {notasi_aktual}. {notasi_terbaik} "
            f"({uci_terbaik}) jauh lebih baik — sekitar {pawn:.1f} pion lebih kuat.")
    else:
        kode = 'blunder'
        pesan = tr(
            f"Careful! {notasi_aktual} looks like a blunder. I would have "
            f"played {notasi_terbaik} ({uci_terbaik}) — about {pawn:.1f} pawns better.",
            f"Hati-hati! {notasi_aktual} terlihat seperti blunder. Saya akan "
            f"memainkan {notasi_terbaik} ({uci_terbaik}) — sekitar {pawn:.1f} pion lebih baik.")
    return {
        'kode': kode,
        'kehilangan': kehilangan,
        'notasi': notasi_aktual,
        'terbaik': notasi_terbaik,
        'uci_terbaik': uci_terbaik,
        'uci': uci_aktual,
        'pesan': pesan,
    }

def komentar_langkah_pelatih(notasi, tangkap, skak, sesi=None):
    if notasi.startswith('O-O'):
        return tr("I castle to keep my king safe. What is your plan?",
                  "Saya rokade agar raja aman. Apa rencanamu?")
    if '=' in notasi:
        return tr("Promotion! The endgame is getting sharp.",
                  "Promosi! Permainan akhir semakin tajam.")
    if tangkap and tangkap != '.':
        return tr(f"I take your {nama_bidak(tangkap.lower())}. Watch out for loose pieces!",
                  f"Saya mengambil {nama_bidak(tangkap.lower())}mu. Waspadai bidak yang telanjang!")
    if skak:
        return tr("Check! You need to protect your king.",
                  "Skak! Kamu perlu melindungi rajamu.")
    pilihan = [
        ("I improve my pieces and fight for the centre.",
         "Saya memperbaiki posisi bidak dan merebut pusat."),
        ("A quiet move — I am keeping my structure solid.",
         "Langkah tenang — saya menjaga struktur tetap solid."),
        ("I am watching your threats. What will you try next?",
         "Saya memperhatikan ancamanmu. Apa rencanamu selanjutnya?"),
    ]
    en, ind = random.choice(pilihan)
    return tr(en, ind)

def _teks_penilaian(skor, putih_pemain):
    sisi = tr("White", "Putih") if putih_pemain else tr("Black", "Hitam")
    if abs(skor) < 25:
        return tr("The position is roughly equal — trust your plan.",
                  "Posisi kurang lebih seimbang — percayai rencanamu.")
    unggul = skor > 0
    pawn = abs(skor) / 100.0
    if abs(skor) < 100:
        tingkat_en = "slightly better"
        tingkat_id = "sedikit lebih baik"
    elif abs(skor) < 300:
        tingkat_en = "clearly better"
        tingkat_id = "jelas lebih baik"
    else:
        tingkat_en = "winning"
        tingkat_id = "menang"
    if unggul:
        return tr(f"You ({sisi}) are {tingkat_en} — about +{pawn:.1f}.",
                  f"Kamu ({sisi}) {tingkat_id} — sekitar +{pawn:.1f}.")
    return tr(f"Your opponent is {tingkat_en} — about -{pawn:.1f}.",
              f"Lawannya {tingkat_id} — sekitar -{pawn:.1f}.")

def komentar_posisi(sesi):
    if getattr(sesi, 'selesai', False):
        pemenang = getattr(sesi, 'pemenang', None)
        if pemenang is None:
            return tr("A draw! Want to look back at the key moves together?",
                      "Remis! Mau kita lihat lagi langkah-langkah pentingnya?")
        if pemenang == sesi.warna_kamu:
            return tr("Great game — you converted your chances well. "
                      "Want to review the key moves?",
                      "Permainan bagus — kamu memanfaatkan peluang dengan baik. "
                      "Mau ulas langkah-langkah pentingnya?")
        return tr("Tough game — let's review the turning point and learn from it.",
                  "Permainan berat — mari ulas titik baliknya dan belajar darinya.")

    putih_pemain = (sesi.warna_kamu == 'putih')
    level = int(getattr(sesi, 'level', 2) or 2)
    kedalaman = 1 if level <= 1 else 2
    hasil = _langkah_terbaik(putih_pemain, kedalaman)
    if not hasil:
        return tr("I don't see any legal moves to suggest right now.",
                  "Saya tidak melihat langkah sah untuk disarankan saat ini.")
    skor, langkah = hasil
    notasi = _notasi_langkah(langkah)
    uci = _uci_langkah(langkah)
    penilaian = _teks_penilaian(skor, putih_pemain)
    if engine.sedang_skak(putih_pemain):
        awalan = tr("You are in check. ", "Kamu sedang diskak. ")
    else:
        awalan = ""
    return tr(
        f"{awalan}My suggestion: {notasi} ({uci}). {penilaian}",
        f"{awalan}Saran saya: {notasi} ({uci}). {penilaian}")
