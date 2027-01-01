from .i18n import tr

TINGKAT_PELATIH = [
    {
        'id': 'easy', 'level': 1,
        'nama': ('Easy', 'Mudah'),
        'desk': ('Relaxed coach — simple ideas and gentle feedback.',
                 'Pelatih santai — ide sederhana dan masukan yang lembut.'),
    },
    {
        'id': 'balanced', 'level': 2,
        'nama': ('Balanced', 'Setara'),
        'desk': ('Balanced coach — plays evenly and explains key moves.',
                 'Pelatih seimbang — bermain imbang dan menjelaskan langkah penting.'),
    },
    {
        'id': 'challenging', 'level': 3,
        'nama': ('Challenging', 'Menantang'),
        'desk': ('Strong coach — tests your calculation and defends well.',
                 'Pelatih kuat — menguji perhitunganmu dan bertahan dengan baik.'),
    },
]

_PETA_PELATIH = {t['id']: t for t in TINGKAT_PELATIH}

def tingkat_dari_id(tingkat_id):
    return _PETA_PELATIH.get(str(tingkat_id or '').strip().lower())

def daftar_tingkat():
    return list(TINGKAT_PELATIH)

def nama_tingkat(tingkat):
    if not isinstance(tingkat, dict):
        return str(tingkat or '')
    nama = tingkat.get('nama') or ('Balanced', 'Setara')
    return tr(nama[0], nama[1])

def deskripsi_tingkat(tingkat):
    if not isinstance(tingkat, dict):
        return ''
    desk = tingkat.get('desk') or ('', '')
    return tr(desk[0], desk[1])

def nama_pelatih():
    return tr("Coach", "Pelatih")

def pesan_awal_pelatih():
    return tr("Ask me for my opinion with [C] anytime — let's play and learn!",
              "Tanya pendapat saya dengan [C] kapan saja — mari bermain dan belajar!")
