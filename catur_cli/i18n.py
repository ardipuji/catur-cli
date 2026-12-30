_BAHASA = ['en']

_BIDAK_EN = {'p': 'Pawn', 'r': 'Rook', 'n': 'Knight', 'b': 'Bishop', 'q': 'Queen', 'k': 'King'}
_BIDAK_ID = {'p': 'Pion', 'r': 'Benteng', 'n': 'Kuda', 'b': 'Gajah', 'q': 'Menteri', 'k': 'Raja'}

def bahasa_aktif():
    return _BAHASA[0]

def atur_bahasa(kode):
    _BAHASA[0] = 'id' if str(kode or '').strip().lower().startswith('id') else 'en'
    return _BAHASA[0]

def tr(en, ind):
    return ind if _BAHASA[0] == 'id' else en

def nama_bidak(kode):
    k = str(kode or '').lower()
    return tr(_BIDAK_EN.get(k, k), _BIDAK_ID.get(k, k))
