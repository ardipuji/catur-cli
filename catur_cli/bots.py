from .i18n import tr

BAND_ELO = {
    1: (400, 999),
    2: (1000, 1599),
    3: (1600, 2400),
}

def level_dari_elo(elo):
    try:
        elo = int(elo)
    except (TypeError, ValueError):
        elo = 1200
    if elo < 1000:
        return 1
    if elo < 1600:
        return 2
    return 3

DAFTAR_BOT = [
    {
        'id': 'pion', 'ikon': '♟', 'elo': 450,
        'nama': ('Pawn Rookie', 'Pion Pemula'),
        'desk': ('Offbeat openings and the occasional slip.',
                 'Pembuka offbeat dan sesekali lengah.'),
    },
    {
        'id': 'kuda', 'ikon': '♞', 'elo': 600,
        'nama': ('Merry Knight', 'Kuda Ceria'),
        'desk': ('Simple play with surprising knight jumps.',
                 'Permainan sederhana dengan lompatan kuda yang mengejutkan.'),
    },
    {
        'id': 'gajah', 'ikon': '♝', 'elo': 750,
        'nama': ('Watchful Bishop', 'Gajah Waspada'),
        'desk': ('Solid development and patient attacks.',
                 'Pengembangan solid dan serangan yang sabar.'),
    },
    {
        'id': 'benteng', 'ikon': '♜', 'elo': 900,
        'nama': ('Steady Rook', 'Benteng Kokoh'),
        'desk': ('Classic lines with a sturdy defence.',
                 'Garis klasik dengan pertahanan kokoh.'),
    },
    {
        'id': 'menteri', 'ikon': '♛', 'elo': 1050,
        'nama': ('Young Queen', 'Menteri Muda'),
        'desk': ('Balanced play with an eye for loose pieces.',
                 'Permainan seimbang dengan perhatian pada bidak yang telanjang.'),
    },
    {
        'id': 'klasik', 'ikon': '♞', 'elo': 1200,
        'nama': ('Solid Classic', 'Klasik Solid'),
        'desk': ('Reliable openings and few blunders.',
                 'Pembuka andal dan jarang blunder.'),
    },
    {
        'id': 'taktis', 'ikon': '♝', 'elo': 1350,
        'nama': ('Junior Tactician', 'Taktisi Muda'),
        'desk': ('Looks for forks, pins and quick tactics.',
                 'Mencari garpu, pin, dan taktik cepat.'),
    },
    {
        'id': 'strategi', 'ikon': '♜', 'elo': 1500,
        'nama': ('Strategist', 'Ahli Strategi'),
        'desk': ('Long-term plans and careful piece placement.',
                 'Rencana jangka panjang dan penempatan bidak yang cermat.'),
    },
    {
        'id': 'penyerang', 'ikon': '♛', 'elo': 1650,
        'nama': ('Sharp Attacker', 'Penyerang Tajam'),
        'desk': ('Aggressive attacks on the king.',
                 'Serangan agresif ke raja lawan.'),
    },
    {
        'id': 'gambit', 'ikon': '♞', 'elo': 1800,
        'nama': ('Gambit King', 'Raja Gambit'),
        'desk': ('Sharp openings and calculated complications.',
                 'Pembuka tajam dan komplikasi yang terhitung.'),
    },
    {
        'id': 'ahli', 'ikon': '♝', 'elo': 1950,
        'nama': ('Chess Expert', 'Ahli Catur'),
        'desk': ('Strong tactics and accurate calculation.',
                 'Taktik kuat dan perhitungan akurat.'),
    },
    {
        'id': 'maestro', 'ikon': '♚', 'elo': 2150,
        'nama': ('Maestro', 'Maestro'),
        'desk': ('Maximum strength — very hard to beat.',
                 'Kekuatan penuh — sangat sulit dikalahkan.'),
    },
]

_PETA_BOT = {b['id']: b for b in DAFTAR_BOT}

def semua_bot():
    return list(DAFTAR_BOT)

def bot_dari_id(bot_id):
    return _PETA_BOT.get(str(bot_id or '').strip().lower())

def level_bot(bot):
    if not isinstance(bot, dict):
        return 2
    return level_dari_elo(bot.get('elo', 1200))

def nama_bot(bot):
    if not isinstance(bot, dict):
        return str(bot or 'Bot')
    nama = bot.get('nama') or ('Bot', 'Bot')
    return tr(nama[0], nama[1])

def deskripsi_bot(bot):
    if not isinstance(bot, dict):
        return ''
    desk = bot.get('desk') or ('', '')
    return tr(desk[0], desk[1])

def elo_bot(bot):
    try:
        return int(bot.get('elo', 1200)) if isinstance(bot, dict) else 1200
    except (TypeError, ValueError):
        return 1200

def parameter_elo(elo, gaya_info):
    data = dict(gaya_info)
    try:
        elo = int(elo)
    except (TypeError, ValueError):
        return data
    level = level_dari_elo(elo)
    bawah, atas = BAND_ELO.get(level, BAND_ELO[2])
    frac = max(0.0, min(1.0, (elo - bawah) / float(max(1, atas - bawah))))
    data['margin'] = max(12, int(round(float(data.get('margin', 55)) * (1.35 - 0.65 * frac))))
    data['derau'] = max(2.0, float(data.get('derau', 30.0)) * (1.45 - 0.85 * frac))
    data['peluang_acak'] = max(0, int(round(float(data.get('peluang_acak', 0)) * (1.4 - 1.2 * frac))))
    data['bobot_rencana'] = float(data.get('bobot_rencana', 0.75)) * (0.85 + 0.30 * frac)
    return data
