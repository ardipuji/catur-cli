from .i18n import tr

GAYA_BOT = {
    1: {
        "nama": "Santai",
        "deskripsi": "Pembuka offbeat & sederhana, sesekali lengah",
        "margin": 200,
        "ambil": 4,
        "peluang_acak": 20,
        "kedalaman": 1,
        "derau": 90,
        "bobot_rencana": 0.35,
        "umur_rencana": 3,
    },
    2: {
        "nama": "Klasik",
        "deskripsi": "Pembuka solid & seimbang, jarang blunder",
        "margin": 70,
        "ambil": 4,
        "peluang_acak": 4,
        "kedalaman": 2,
        "derau": 32,
        "bobot_rencana": 0.75,
        "umur_rencana": 4,
    },
    3: {
        "nama": "Taktis",
        "deskripsi": "Pembuka tajam & agresif, bermain komplikasi",
        "margin": 42,
        "ambil": 4,
        "peluang_acak": 0,
        "kedalaman": 3,
        "derau": 16,
        "bobot_rencana": 1.25,
        "umur_rencana": 5,
    },
}

def _baris(level, kode, nama, langkah, putih=False):
    return {
        "id": f"{level}:putih:{kode}" if putih else f"{level}:{kode}",
        "level": level,
        "putih": bool(putih),
        "nama": nama,
        "langkah": tuple(langkah.split()),
    }

_EASY = [
    _baris(1, "skandinavia", "Skandinavia", """
        e2e4 d7d5 e4d5 d8d5 b1c3 d5a5 d2d4 g8f6 g1f3 c8f5
    """),
    _baris(1, "caro-sederhana", "Caro-Kann Sederhana", """
        e2e4 c7c6 d2d4 d7d5 b1c3 d5e4 c3e4 c8f5 e4g3 f5g6
    """),
    _baris(1, "prancis", "Prancis", """
        e2e4 e7e6 d2d4 d7d5 b1c3 g8f6 c1g5 f8e7 e4e5 f6d7
    """),
    _baris(1, "modern", "Modern", """
        e2e4 g7g6 d2d4 f8g7 b1c3 d7d6 g1f3 g8f6 f1c4 e8g8
    """),
    _baris(1, "alekhine", "Alekhine", """
        e2e4 g8f6 e4e5 f6d5 d2d4 d7d6 g1f3 c8g4 f1e2 e7e6
    """),
    _baris(1, "pirc", "Pirc", """
        e2e4 d7d6 d2d4 g8f6 b1c3 g7g6 g1f3 f8g7 f1c4 e8g8
    """),
    _baris(1, "owen", "Owen / 1...b6", """
        e2e4 b7b6 d2d4 c8b7 b1c3 e7e6 g1f3 g8f6 f1d3 f8e7
    """),
    _baris(1, "belanda", "Belanda", """
        d2d4 f7f5 g2g3 g8f6 f1g2 e7e6 g1f3 f8e7 e1g1 e8g8
    """),
    _baris(1, "budapest", "Budapest Gambit", """
        d2d4 g8f6 c2c4 e7e5 d4e5 f6g4 b1c3 g4e5 g1f3 e5c6
    """),
    _baris(1, "benoni", "Ben-Oni Sederhana", """
        d2d4 g8f6 c2c4 c7c5 d4d5 e7e6 b1c3 e6d5 c4d5 d7d6
    """),
    _baris(1, "india-lama", "India Lama", """
        d2d4 g8f6 c2c4 d7d6 b1c3 e7e5 g1f3 b8d7 e2e4 f8e7
    """),
    _baris(1, "belanda-sederhana", "Belanda Stonewall", """
        d2d4 e7e6 c2c4 f7f5 b1c3 g8f6 g1f3 f8e7 g2g3 e8g8
    """),
    _baris(1, "reti-belanda", "Réti-Belanda", """
        g1f3 d7d5 d2d4 g8f6 c2c4 e7e6 b1c3 c7c5 e2e3 f8e7
    """),
    _baris(1, "reti-klasik", "Réti", """
        g1f3 f7f5 g2g3 g8f6 f1g2 e7e6 e1g1 f8e7
    """),
    _baris(1, "symmetrical", "Simetris Inggris", """
        c2c4 e7e6 b1c3 d7d5 d2d4 g8f6 g1f3 f8e7
    """),
    _baris(1, "belanda-inggris", "Inggris-Belanda", """
        c2c4 f7f5 b1c3 g8f6 g2g3 e7e6 f1g2 f8e7
    """),
    _baris(1, "raja-sederhana", "Raja Sederhana", """
        g2g3 d7d5 f1g2 g8f6 g1f3 e7e6 e1g1 f8e7
    """),
    _baris(1, "queen-pawn", "Pion Menteri Ganda", """
        b2b3 e7e5 c1b2 b8c6 e2e3 g8f6 f1b5 f8d6
    """),
    _baris(1, "kuda-menteri", "Kuda Menteri", """
        b1c3 d7d5 d2d4 g8f6 e2e3 e7e6 g1f3 f8e7
    """),
]

_MEDIUM = [
    _baris(2, "caro-klasik", "Caro-Kann Klasik", """
        e2e4 c7c6 d2d4 d7d5 b1c3 d5e4 c3e4 c8f5 e4g3 f5g6 g1f3 g8f6
    """),
    _baris(2, "prancis-klasik", "Prancis Klasik", """
        e2e4 e7e6 d2d4 d7d5 b1c3 g8f6 c1g5 f8e7 e4e5 f6d7 g5e7 d8e7
    """),
    _baris(2, "skandinavia-modern", "Skandinavia Modern", """
        e2e4 d7d5 e4d5 g8f6 d2d4 f6d5 g1f3 c8f5 f1b5 b8c6
    """),
    _baris(2, "sicilia-scheveningen", "Sisilia Scheveningen", """
        e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 e7e6 f1e2 f8e7 e1g1 e8g8
    """),
    _baris(2, "spanyol-morphy", "Spanyol Morphy", """
        e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5a4 g8f6 e1g1 f8e7 f1e1 e8g8
    """),
    _baris(2, "pirc-solid", "Pirc Solid", """
        e2e4 d7d6 d2d4 g8f6 b1c3 g7g6 g1f3 f8g7 f1e2 e8g8
    """),
    _baris(2, "sicilia-tertutup", "Sisilia Tertutup", """
        e2e4 c7c5 g1f3 b8c6 d2d4 c5d4 f3d4 g7g6 b1c3 f8g7 c1e3 g8f6
    """),
    _baris(2, "qgd", "Queen's Gambit Ditolak", """
        d2d4 d7d5 c2c4 e7e6 b1c3 g8f6 c1g5 f8e7 e2e3 e8g8 g1f3 h7h6
    """),
    _baris(2, "slav", "Slav", """
        d2d4 d7d5 c2c4 c7c6 g1f3 g8f6 b1c3 d5c4 a2a4 c8f5 e2e3 e7e6 f1c4 f8b4
    """),
    _baris(2, "nimzo", "Nimzo-Indian", """
        d2d4 g8f6 c2c4 e7e6 b1c3 f8b4 e2e3 e8g8 f1d3 d7d5 g1f3 c7c5 e1g1 b8c6
    """),
    _baris(2, "kid", "King's Indian", """
        d2d4 g8f6 c2c4 g7g6 b1c3 f8g7 e2e4 d7d6 g1f3 e8g8 f1e2 e7e5
    """),
    _baris(2, "benoni-klasik", "Ben-Oni Klasik", """
        d2d4 g8f6 c2c4 c7c5 d4d5 e7e6 b1c3 e6d5 c4d5 d7d6 e2e4 g7g6 f1b5 c8d7
    """),
    _baris(2, "reti-queen", "Réti-India", """
        g1f3 d7d5 d2d4 g8f6 c2c4 e7e6 b1c3 f8e7 c1f4 e8g8 e2e3 c7c5
    """),
    _baris(2, "queen-indian", "Queen's Indian", """
        g1f3 g8f6 c2c4 e7e6 b1c3 f8b4 d2d4 e8g8 e2e3 d7d5 f1d3 b8c6
    """),
    _baris(2, "symmetrical-klasik", "Inggris Simetris", """
        c2c4 e7e6 b1c3 d7d5 d2d4 g8f6 g1f3 f8e7 c1g5 e8g8 e2e3 b8d7
    """),
    _baris(2, "queen-indian-inggris", "Inggris-India", """
        c2c4 g8f6 b1c3 e7e6 g1f3 b7b6 e2e4 c8b7 f1d3 f8b4 e1g1 e8g8
    """),
]

_HARD = [
    _baris(3, "sicilia-najdorf", "Sisilia Najdorf", """
        e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 a7a6 c1e3 e7e5 d4b3 f8e7
    """),
    _baris(3, "sicilia-dragon", "Sisilia Dragon", """
        e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 g7g6 c1e3 f8g7 f1e2 e8g8 d1d2 b8c6
    """),
    _baris(3, "sicilia-sveshnikov", "Sisilia Sveshnikov", """
        e2e4 c7c5 g1f3 b8c6 d2d4 c5d4 f3d4 g8f6 b1c3 e7e5 d4b5 d7d6 c1g5 a7a6 b5a3 b7b5
    """),
    _baris(3, "sicilia-naga", "Sisilia Naga Dipercepat", """
        e2e4 c7c5 g1f3 b8c6 d2d4 c5d4 f3d4 g7g6 b1c3 f8g7 c1e3 g8f6 f1c4 e8g8
    """),
    _baris(3, "prancis-winawer", "Prancis Winawer", """
        e2e4 e7e6 d2d4 d7d5 b1c3 f8b4 e4e5 c7c5 a2a3 b4c3 b2c3 g8e7 d1g4 d8c7
    """),
    _baris(3, "alekhine-empat-pion", "Alekhine Empat Pion", """
        e2e4 g8f6 e4e5 f6d5 d2d4 d7d6 c2c4 d5b6 f2f4 d6e5 f4e5 c8f5 b1c3 e7e6 g1f3 f8e7
    """),
    _baris(3, "caro-dua-kuda", "Caro-Kann Dua Kuda", """
        e2e4 c7c6 d2d4 d7d5 b1c3 d5e4 c3e4 g8f6 e4g5 c8f5 g2g4 f5g6 h2h4 h7h6
    """),
    _baris(3, "pirc-austria", "Pirc Austria", """
        e2e4 g7g6 d2d4 f8g7 b1c3 d7d6 f2f4 g8f6 g1f3 c7c5 d4d5 e8g8
    """),
    _baris(3, "kid-bayonet", "King's Indian Bayonet", """
        d2d4 g8f6 c2c4 g7g6 b1c3 f8g7 e2e4 d7d6 f2f4 e8g8 g1f3 e7e5
    """),
    _baris(3, "grunfeld", "Grünfeld", """
        d2d4 g8f6 c2c4 g7g6 b1c3 d7d5 c4d5 f6d5 e2e4 d5c3 b2c3 f8g7 g1f3 c7c5 c1e3 d8a5
    """),
    _baris(3, "benko", "Benko Gambit", """
        d2d4 g8f6 c2c4 c7c5 d4d5 b7b5 c4b5 a7a6 b5a6 c8a6 b1c3 d7d6
    """),
    _baris(3, "belanda-leningrad", "Belanda Leningrad", """
        d2d4 f7f5 g2g3 g8f6 f1g2 g7g6 g1f3 f8g7 e1g1 e8g8 d1d3 d7d6
    """),
    _baris(3, "nimzo-tajam", "Nimzo-Indian Tajam", """
        d2d4 g8f6 c2c4 e7e6 b1c3 f8b4 d1c2 e8g8 a2a3 b4c3 b2c3 d7d5 c4d5 e6d5
    """),
    _baris(3, "qga-tajam", "QGA Tajam", """
        d2d4 d7d5 c2c4 d5c4 g1f3 g8f6 e2e3 e7e6 f1c4 c7c5 e1g1 a7a6
    """),
    _baris(3, "reti-grunfeld", "Réti-Grünfeld", """
        g1f3 d7d5 c2c4 d5c4 e2e3 c7c5 f1c4 g8f6 e1g1 e7e6 b1c3 b8c6
    """),
    _baris(3, "kid-reti", "Réti-King's Indian", """
        g1f3 g8f6 c2c4 g7g6 b1c3 f8g7 d2d4 d7d5 c4d5 f6d5 e2e4 d5c3 b2c3 e8g8
    """),
    _baris(3, "englisch-balik", "Sisilia Balik", """
        c2c4 e7e5 b1c3 g8f6 g2g3 d7d5 c4d5 f6d5 f1g2 d5b6 g1f3 b8c6 e1g1 f8e7
    """),
    _baris(3, "inggris-simetris", "Inggris Simetris Tajam", """
        c2c4 c7c5 g1f3 g8f6 d2d4 c5d4 f3d4 e7e6 b1c3 f8b4 e2e3 e8g8 f1e2 d7d5
    """),
    _baris(3, "inggris-empat-kuda", "Inggris Empat Kuda", """
        c2c4 e7e5 b1c3 b8c6 g1f3 g8f6 g2g3 f8b4 f1g2 e8g8 e1g1 b4c3 b2c3 d7d6
    """),
    _baris(3, "pion-menteri", "Pion Menteri Agresif", """
        b2b3 e7e5 c1b2 b8c6 e2e3 d7d5 f1b5 f8d6 g1f3 g8f6
    """),
    _baris(3, "raja-tajam", "Raja Sayap-Tajam", """
        g2g3 d7d5 f1g2 g8f6 g1f3 g7g6 e1g1 f8g7 d2d3 e8g8
    """),
    _baris(3, "pion-f4", "Serangan Pion f4", """
        f2f4 d7d5 g1f3 g8f6 e2e3 c7c5 f1e2 b8c6 e1g1 e7e6
    """),
    _baris(3, "terbuka-tajam", "Permainan Terbuka Tajam", """
        e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 c2c3 g8f6 d2d4 e5d4 c3d4 c5b4 c1d2 b4d2
    """),
    _baris(3, "skandinavia-tajam", "Skandinavia Tajam", """
        e2e4 d7d5 e4d5 d8d5 b1c3 d5a5 d2d4 g8f6 g1f3 c8f5 f1c4 e7e6
    """),
    _baris(3, "pirc-austria-hitam", "Pirc Austria Hitam", """
        e2e4 d7d6 d2d4 g8f6 b1c3 g7g6 f2f4 f8g7 g1f3 c7c5 d4d5 e8g8
    """),
    _baris(3, "modern-hitam", "Modern Hitam", """
        e2e4 g7g6 d2d4 f8g7 b1c3 d7d6 f2f4 g8f6 g1f3 e8g8
    """),
]

_PUTIH_EASY = [
    _baris(1, "italia-sederhana", "Italia Sederhana", """
        e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 e1g1 g8f6 d2d3 d7d6
    """, putih=True),
    _baris(1, "skotlandia-sederhana", "Skotlandia", """
        e2e4 e7e5 g1f3 b8c6 d2d4 e5d4 f3d4 f8c5 c1e3 d8f6
    """, putih=True),
    _baris(1, "wina-sederhana", "Gambit Wina", """
        e2e4 e7e5 b1c3 g8f6 f2f4 d7d5 f4e5 f6e4 g1f3 f8e7
    """, putih=True),
    _baris(1, "london-sederhana", "London Sederhana", """
        d2d4 d7d5 c1f4 g8f6 e2e3 e7e6 g1f3 f8e7 f1d3 e8g8
    """, putih=True),
    _baris(1, "colle", "Colle", """
        d2d4 g8f6 g1f3 d7d5 e2e3 e7e6 f1d3 c7c5 b2b3 b8c6
    """, putih=True),
    _baris(1, "trompowsky", "Trompowsky", """
        d2d4 g8f6 c1g5 e7e6 e2e3 c7c5 g1f3 b7b6 f1d3 c8b7
    """, putih=True),
    _baris(1, "reti-sederhana", "Réti", """
        g1f3 d7d5 c2c4 e7e6 g2g3 g8f6 f1g2 f8e7 e1g1 e8g8
    """, putih=True),
    _baris(1, "inggris-sederhana", "Inggris", """
        c2c4 e7e5 b1c3 g8f6 g2g3 d7d5 c4d5 f6d5 f1g2 d5b6
    """, putih=True),
    _baris(1, "larsen", "Larsen", """
        b2b3 e7e5 c1b2 b8c6 e2e3 g8f6 f1b5 f8d6 g1f3 a7a6
    """, putih=True),
    _baris(1, "serangan-raja", "Serangan Raja", """
        g2g3 d7d5 f1g2 g8f6 g1f3 e7e6 e1g1 f8e7 d2d3 e8g8
    """, putih=True),
    _baris(1, "pion-f4", "Serangan Pion f4", """
        f2f4 d7d5 g1f3 g8f6 e2e3 e7e6 f1e2 f8e7 e1g1 e8g8
    """, putih=True),
    _baris(1, "kuda-menteri-putih", "Kuda Menteri", """
        b1c3 d7d5 d2d4 g8f6 c1f4 e7e6 e2e3 f8e7 g1f3 e8g8
    """, putih=True),
]

_PUTIH_MEDIUM = [
    _baris(2, "spanyol", "Spanyol", """
        e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5a4 g8f6 e1g1 f8e7 f1e1 b7b5 a4b3 d7d6
    """, putih=True),
    _baris(2, "italia-giuoco", "Italia Giuoco Piano", """
        e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 c2c3 g8f6 d2d4 e5d4 c3d4 c5b4 c1d2 b4d2
    """, putih=True),
    _baris(2, "skotlandia-klasik", "Skotlandia Klasik", """
        e2e4 e7e5 g1f3 b8c6 d2d4 e5d4 f3d4 g8f6 b1c3 f8b4 d4c6 b7c6 f1d3 d7d5
    """, putih=True),
    _baris(2, "caro-advance", "Caro-Kann Advance", """
        e2e4 c7c6 d2d4 d7d5 e4e5 c8f5 g1f3 e7e6 f1e2 g8e7 e1g1 b8d7 b1c3 e7g6
    """, putih=True),
    _baris(2, "prancis-tarrasch", "Prancis Tarrasch", """
        e2e4 e7e6 d2d4 d7d5 b1d2 g8f6 e4e5 f6d7 f1d3 c7c5 c2c3 b8c6 g1f3 d8b6
    """, putih=True),
    _baris(2, "sisilia-terbuka", "Sisilia Terbuka", """
        e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 a7a6 c1e3 e7e5 d4b3 f8e7
    """, putih=True),
    _baris(2, "qgd-exchange", "QGD Exchange", """
        d2d4 d7d5 c2c4 e7e6 b1c3 g8f6 c4d5 e6d5 c1g5 f8e7 e2e3 e8g8 f1d3 b8c6
    """, putih=True),
    _baris(2, "slav-utama", "Slav", """
        d2d4 d7d5 c2c4 c7c6 g1f3 g8f6 b1c3 d5c4 a2a4 c8f5 e2e3 e7e6 f1c4 f8b4
    """, putih=True),
    _baris(2, "london-sistem", "London Sistem", """
        d2d4 g8f6 c1f4 g7g6 e2e3 f8g7 g1f3 d7d6 f1e2 e8g8 e1g1 b8d7
    """, putih=True),
    _baris(2, "katalan", "Katalan", """
        d2d4 g8f6 c2c4 e7e6 g1f3 d7d5 g2g3 f8e7 f1g2 e8g8 e1g1 d5c4
    """, putih=True),
    _baris(2, "nimzo-putih", "Nimzo-Indian", """
        d2d4 g8f6 c2c4 e7e6 b1c3 f8b4 d1c2 e8g8 a2a3 b4c3 b2c3 d7d5
    """, putih=True),
    _baris(2, "inggris-empat-kuda", "Inggris Empat Kuda", """
        c2c4 e7e5 b1c3 g8f6 g1f3 b8c6 g2g3 f8b4 f1g2 e8g8 e1g1 b4c3 b2c3 d7d6
    """, putih=True),
    _baris(2, "kid-fianchetto", "King's Indian Fianchetto", """
        d2d4 g8f6 c2c4 g7g6 g1f3 f8g7 g2g3 e8g8 f1g2 d7d6 e1g1 b8d7 b1c3 e7e5
    """, putih=True),
    _baris(2, "reti-klasik-putih", "Réti Klasik", """
        g1f3 d7d5 c2c4 e7e6 g2g3 g8f6 f1g2 f8e7 e1g1 e8g8 b2b3 c7c5 c1b2 b8c6
    """, putih=True),
    _baris(2, "inggris-simetris-putih", "Inggris Simetris", """
        c2c4 c7c5 g1f3 g8f6 b1c3 e7e6 g2g3 b8c6 f1g2 d7d5 c4d5 e6d5 d2d4 c5d4
    """, putih=True),
    _baris(2, "reti-india-putih", "Réti-India", """
        g1f3 g8f6 c2c4 e7e6 b1c3 f8b4 d1c2 e8g8 e2e4 d7d5 e4e5 f6e4 f1d3 b4c3
    """, putih=True),
]

_PUTIH_HARD = [
    _baris(3, "gambit-raja", "Gambit Raja", """
        e2e4 e7e5 f2f4 e5f4 g1f3 g7g5 h2h4 g5g4 f3e5 g8f6 d2d4 d7d6
    """, putih=True),
    _baris(3, "gambit-evans", "Gambit Evans", """
        e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 b2b4 c5b4 c2c3 b4a5 d2d4 e5d4 e1g1 d7d6
    """, putih=True),
    _baris(3, "skotlandia-mieses", "Skotlandia Mieses", """
        e2e4 e7e5 g1f3 b8c6 d2d4 e5d4 f3d4 g8f6 d4c6 b7c6 e4e5 d8e7 d1e2 f6d5
    """, putih=True),
    _baris(3, "sicilia-najdorf-putih", "Sisilia Najdorf", """
        e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 a7a6 c1e3 e7e5 d4b3 c8e6
    """, putih=True),
    _baris(3, "sicilia-dragon-putih", "Sisilia Dragon Yugoslavia", """
        e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 g7g6 c1e3 f8g7 f2f3 e8g8 d1d2 b8c6
    """, putih=True),
    _baris(3, "prancis-winawer-putih", "Prancis Winawer", """
        e2e4 e7e6 d2d4 d7d5 b1c3 f8b4 e4e5 c7c5 a2a3 b4c3 b2c3 g8e7 d1g4 d8c7
    """, putih=True),
    _baris(3, "caro-panov", "Caro-Kann Panov", """
        e2e4 c7c6 d2d4 d7d5 e4d5 c6d5 c2c4 g8f6 b1c3 e7e6 g1f3 f8e7 c4d5 e6d5
    """, putih=True),
    _baris(3, "wina-gambit", "Gambit Wina", """
        e2e4 e7e5 b1c3 g8f6 f2f4 d7d5 f4e5 f6e4 g1f3 f8e7 d2d4 e8g8
    """, putih=True),
    _baris(3, "gambit-denmark", "Gambit Denmark", """
        e2e4 e7e5 d2d4 e5d4 c2c3 d4c3 f1c4 c3b2 c1b2 d7d5 c4d5 g8f6
    """, putih=True),
    _baris(3, "bird", "Serangan Bird", """
        f2f4 d7d5 g1f3 g7g6 e2e3 f8g7 f1e2 g8f6 e1g1 e8g8 d2d3 c7c5
    """, putih=True),
    _baris(3, "grunfeld-exchange", "Grünfeld Exchange", """
        d2d4 g8f6 c2c4 g7g6 b1c3 d7d5 c4d5 f6d5 e2e4 d5c3 b2c3 f8g7 g1f3 c7c5 c1e3 d8a5
    """, putih=True),
    _baris(3, "nimzo-samisch", "Nimzo-Indian Sämisch", """
        d2d4 g8f6 c2c4 e7e6 b1c3 f8b4 a2a3 b4c3 b2c3 e8g8 e2e4 d7d5 e4e5 f6e4
    """, putih=True),
    _baris(3, "inggris-empat-kuda-tajam", "Inggris Empat Kuda", """
        c2c4 e7e5 b1c3 g8f6 g1f3 b8c6 g2g3 d7d5 c4d5 f6d5 f1g2 d5b6 e1g1 f8e7
    """, putih=True),
    _baris(3, "trompowsky-jobava", "Trompowsky Jobava", """
        d2d4 g8f6 c1g5 e7e6 e2e4 h7h6 g5f4 d7d5 e4e5 f6d7 g1f3 c7c5 c2c3 b8c6
    """, putih=True),
    _baris(3, "reti-grunfeld-putih", "Réti-Grünfeld", """
        g1f3 g8f6 c2c4 g7g6 b1c3 d7d5 c4d5 f6d5 d2d4 f8g7 e2e4 d5c3 b2c3 e8g8
    """, putih=True),
    _baris(3, "qga-tajam-putih", "Gambit Menteri Diterima", """
        d2d4 d7d5 c2c4 d5c4 e2e4 e7e5 g1f3 e5d4 f1c4 g8f6 e1g1 f8e7 d1b3 e8g8
    """, putih=True),
    _baris(3, "blumenfeld-putih", "Blumenfeld", """
        d2d4 g8f6 c2c4 e7e6 b1c3 d7d5 c4d5 e6d5 c1g5 c8e6 d1b3 d8d7
    """, putih=True),
    _baris(3, "kid-samisch", "King's Indian Sämisch", """
        d2d4 g8f6 c2c4 g7g6 b1c3 f8g7 e2e4 d7d6 f2f3 e8g8 c1e3 e7e5 d4d5 c7c6
    """, putih=True),
    _baris(3, "inggris-mikenas", "Inggris Mikenas", """
        c2c4 g8f6 b1c3 e7e6 e2e4 d7d5 e4e5 d5d4 e5f6 d4c3 b2c3 d8f6
    """, putih=True),
    _baris(3, "qgd-tajam-putih", "Gambit Menteri Ditolak", """
        d2d4 d7d5 c2c4 e7e6 b1c3 g8f6 c1g5 f8e7 e2e3 e8g8 g1f3 h7h6
    """, putih=True),
    _baris(3, "larsen-putih", "Serangan Larsen", """
        b2b3 e7e5 c1b2 b8c6 e2e3 g8f6 f1b5 f8d6 g1f3 e8g8
    """, putih=True),
]

BUKU = {1: _EASY, 2: _MEDIUM, 3: _HARD}
BUKU_PUTIH = {1: _PUTIH_EASY, 2: _PUTIH_MEDIUM, 3: _PUTIH_HARD}

SEMUA_BARIS = _EASY + _MEDIUM + _HARD + _PUTIH_EASY + _PUTIH_MEDIUM + _PUTIH_HARD

def nama_gaya(level):
    nama = GAYA_BOT.get(level, GAYA_BOT[2])["nama"]
    return tr({'Santai': 'Casual', 'Klasik': 'Classic',
               'Taktis': 'Tactical'}.get(nama, nama), nama)

def kandidat_buku(level, langkah_uci, sisi='hitam'):
    riwayat = tuple(str(x).lower() for x in langkah_uci)
    putih = (str(sisi).lower() == 'putih')
    buku = BUKU_PUTIH if putih else BUKU

    paritas = 0 if putih else 1
    hasil = []
    if len(riwayat) % 2 != paritas:
        return hasil
    for baris in buku.get(level, ()):
        moves = baris["langkah"]
        if len(riwayat) >= len(moves):
            continue
        if moves[:len(riwayat)] != riwayat:
            continue
        hasil.append((baris["id"], baris["nama"], moves[len(riwayat)]))
    return hasil

def nama_pembukaan(langkah_uci):
    riwayat = tuple(str(x).lower() for x in langkah_uci)
    if not riwayat:
        return None
    terbaik = None
    for baris in SEMUA_BARIS:
        moves = baris["langkah"]
        k = min(len(riwayat), len(moves))

        if k >= 3 and moves[:k] == riwayat[:k]:
            if terbaik is None or k > terbaik[0]:
                terbaik = (k, baris["nama"])
    return terbaik[1] if terbaik else None

def apakah_buku(langkah_uci):
    return nama_pembukaan(langkah_uci) is not None

def prefix_pembukaan(langkah_uci):
    riwayat = tuple(str(x).lower() for x in langkah_uci)
    if not riwayat:
        return None
    for baris in SEMUA_BARIS:
        moves = baris["langkah"]
        if (len(riwayat) <= len(moves)
                and moves[:len(riwayat)] == riwayat):
            return baris["nama"]
    return None
