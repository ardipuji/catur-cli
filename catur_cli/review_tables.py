import random

P, N, B, R, Q, K = 1, 2, 3, 4, 5, 6
PIECES = (P, N, B, R, Q, K)
EMPTY = 0
MATE_SKOR = 100000
INF = MATE_SKOR * 4
_CHAR_KE_BIDAK = {
    '.': 0,
    'P': P, 'N': N, 'B': B, 'R': R, 'Q': Q, 'K': K,
    'p': -P, 'n': -N, 'b': -B, 'r': -R, 'q': -Q, 'k': -K,
}
_BIDAK_KE_CHAR = {
    0: '.',
    P: 'P', N: 'N', B: 'B', R: 'R', Q: 'Q', K: 'K',
    -P: 'p', -N: 'n', -B: 'b', -R: 'r', -Q: 'q', -K: 'k',
}
_HURUF_KE_BIDAK = {'Q': Q, 'R': R, 'B': B, 'N': N}
_NILAI = (0, 100, 320, 330, 500, 900, 0)
_PST_MG = {
    P: (
        (0, 0, 0, 0, 0, 0, 0, 0),
        (50, 50, 50, 50, 50, 50, 50, 50),
        (10, 10, 20, 30, 30, 20, 10, 10),
        (5, 5, 10, 25, 25, 10, 5, 5),
        (0, 0, 0, 20, 20, 0, 0, 0),
        (5, -5, -10, 0, 0, -10, -5, 5),
        (5, 10, 10, -20, -20, 10, 10, 5),
        (0, 0, 0, 0, 0, 0, 0, 0),
    ),
    N: (
        (-50, -40, -30, -30, -30, -30, -40, -50),
        (-40, -20, 0, 0, 0, 0, -20, -40),
        (-30, 0, 10, 15, 15, 10, 0, -30),
        (-30, 5, 15, 20, 20, 15, 5, -30),
        (-30, 0, 15, 20, 20, 15, 0, -30),
        (-30, 5, 10, 15, 15, 10, 5, -30),
        (-40, -20, 0, 5, 5, 0, -20, -40),
        (-50, -40, -30, -30, -30, -30, -40, -50),
    ),
    B: (
        (-20, -10, -10, -10, -10, -10, -10, -20),
        (-10, 0, 0, 0, 0, 0, 0, -10),
        (-10, 0, 5, 10, 10, 5, 0, -10),
        (-10, 5, 5, 10, 10, 5, 5, -10),
        (-10, 0, 10, 10, 10, 10, 0, -10),
        (-10, 10, 10, 10, 10, 10, 10, -10),
        (-10, 5, 0, 0, 0, 0, 5, -10),
        (-20, -10, -10, -10, -10, -10, -10, -20),
    ),
    R: (
        (0, 0, 0, 0, 0, 0, 0, 0),
        (5, 10, 10, 10, 10, 10, 10, 5),
        (-5, 0, 0, 0, 0, 0, 0, -5),
        (-5, 0, 0, 0, 0, 0, 0, -5),
        (-5, 0, 0, 0, 0, 0, 0, -5),
        (-5, 0, 0, 0, 0, 0, 0, -5),
        (-5, 0, 0, 0, 0, 0, 0, -5),
        (0, 0, 0, 5, 5, 0, 0, 0),
    ),
    Q: (
        (-20, -10, -10, -5, -5, -10, -10, -20),
        (-10, 0, 0, 0, 0, 0, 0, -10),
        (-10, 0, 5, 5, 5, 5, 0, -10),
        (-5, 0, 5, 5, 5, 5, 0, -5),
        (0, 0, 5, 5, 5, 5, 0, -5),
        (-10, 5, 5, 5, 5, 5, 0, -10),
        (-10, 0, 5, 0, 0, 0, 0, -10),
        (-20, -10, -10, -5, -5, -10, -10, -20),
    ),
    K: (
        (-30, -40, -40, -50, -50, -40, -40, -30),
        (-30, -40, -40, -50, -50, -40, -40, -30),
        (-30, -40, -40, -50, -50, -40, -40, -30),
        (-30, -40, -40, -50, -50, -40, -40, -30),
        (-20, -30, -30, -40, -40, -30, -30, -20),
        (-10, -20, -20, -20, -20, -20, -20, -10),
        (20, 20, 0, 0, 0, 0, 20, 20),
        (20, 30, 10, 0, 0, 10, 30, 20),
    ),
}
_PST_K_EG = (
    (-50, -40, -30, -20, -20, -30, -40, -50),
    (-30, -20, -10, 0, 0, -10, -20, -30),
    (-30, -10, 20, 30, 30, 20, -10, -30),
    (-30, -10, 30, 40, 40, 30, -10, -30),
    (-30, -10, 30, 40, 40, 30, -10, -30),
    (-30, -10, 20, 30, 30, 20, -10, -30),
    (-30, -20, -10, 0, 0, -10, -20, -30),
    (-50, -40, -30, -20, -20, -30, -40, -50),
)
_PST_W = {}
_PST_B = {}
for _t in PIECES:
    if _t == K:
        _tabel = _PST_K_EG
    else:
        _tabel = _PST_MG[_t]
    _dst_w = [0] * 64
    _dst_b = [0] * 64
    for _r in range(8):
        for _c in range(8):
            _dst_w[_r * 8 + _c] = _tabel[_r][_c]
            _dst_b[_r * 8 + _c] = _tabel[7 - _r][_c]
    _PST_W[_t] = _dst_w
    _PST_B[_t] = _dst_b
_PST_W_K_MG = [0] * 64
_PST_B_K_MG = [0] * 64
for _r in range(8):
    for _c in range(8):
        _PST_W_K_MG[_r * 8 + _c] = _PST_MG[K][_r][_c]
        _PST_B_K_MG[_r * 8 + _c] = _PST_MG[K][7 - _r][_c]
_VAL_W = {}
_VAL_B = {}
for _t in PIECES:
    _nilai_t = _NILAI[_t]
    _VAL_W[_t] = [_nilai_t + _v for _v in _PST_W[_t]]
    _VAL_B[_t] = [_nilai_t + _v for _v in _PST_B[_t]]
_KUDA = ((-2, -1), (-2, 1), (-1, -2), (-1, 2),
         (1, -2), (1, 2), (2, -1), (2, 1))
_ORTO = ((-1, 0), (1, 0), (0, -1), (0, 1))
_DIAG = ((-1, -1), (-1, 1), (1, -1), (1, 1))
PAWN_ATTACKS_W = []
PAWN_ATTACKS_B = []
PAWN_ATTACKERS_W = []
PAWN_ATTACKERS_B = []
KNIGHT_MOVES = []
KING_MOVES = []
BISHOP_RAYS = []
ROOK_RAYS = []
for _sq in range(64):
    _r, _c = divmod(_sq, 8)
    _pa_w = []
    _pa_b = []
    _atk_w = []
    _atk_b = []
    if _r > 0:
        if _c > 0:
            _pa_w.append(_sq - 9)
        if _c < 7:
            _pa_w.append(_sq - 7)
    if _r < 7:
        if _c > 0:
            _pa_b.append(_sq + 7)
        if _c < 7:
            _pa_b.append(_sq + 9)

    if _r < 7:
        if _c > 0:
            _atk_w.append(_sq + 7)
        if _c < 7:
            _atk_w.append(_sq + 9)
    if _r > 0:
        if _c > 0:
            _atk_b.append(_sq - 9)
        if _c < 7:
            _atk_b.append(_sq - 7)
    PAWN_ATTACKS_W.append(_pa_w)
    PAWN_ATTACKS_B.append(_pa_b)
    PAWN_ATTACKERS_W.append(_atk_w)
    PAWN_ATTACKERS_B.append(_atk_b)

    _kn = []
    for _dr, _dc in _KUDA:
        _rr, _cc = _r + _dr, _c + _dc
        if 0 <= _rr < 8 and 0 <= _cc < 8:
            _kn.append(_rr * 8 + _cc)
    KNIGHT_MOVES.append(_kn)

    _kg = []
    for _dr in (-1, 0, 1):
        for _dc in (-1, 0, 1):
            if _dr == 0 and _dc == 0:
                continue
            _rr, _cc = _r + _dr, _c + _dc
            if 0 <= _rr < 8 and 0 <= _cc < 8:
                _kg.append(_rr * 8 + _cc)
    KING_MOVES.append(_kg)

    _br = []
    for _dr, _dc in _DIAG:
        _ray = []
        _rr, _cc = _r + _dr, _c + _dc
        while 0 <= _rr < 8 and 0 <= _cc < 8:
            _ray.append(_rr * 8 + _cc)
            _rr += _dr
            _cc += _dc
        if _ray:
            _br.append(_ray)
    BISHOP_RAYS.append(_br)

    _rrr = []
    for _dr, _dc in _ORTO:
        _ray = []
        _rr, _cc = _r + _dr, _c + _dc
        while 0 <= _rr < 8 and 0 <= _cc < 8:
            _ray.append(_rr * 8 + _cc)
            _rr += _dr
            _cc += _dc
        if _ray:
            _rrr.append(_ray)
    ROOK_RAYS.append(_rrr)
FILE_MASK = []
ADJ_FILE_MASK = []
PASSED_MASK_W = [0] * 64
PASSED_MASK_B = [0] * 64
for _c in range(8):
    _m = 0
    for _r in range(8):
        _m |= 1 << (_r * 8 + _c)
    FILE_MASK.append(_m)
    _a = 0
    for _cc in (_c - 1, _c + 1):
        if 0 <= _cc < 8:
            _a |= 1 << _cc

    _full = 0
    for _r in range(8):
        _full |= _a << (_r * 8)
    ADJ_FILE_MASK.append(_full)
for _sq in range(64):
    _r, _c = divmod(_sq, 8)
    _mw = 0
    _mb = 0
    for _rr in range(_r - 1, -1, -1):
        for _cc in (_c - 1, _c, _c + 1):
            if 0 <= _cc < 8:
                _mw |= 1 << (_rr * 8 + _cc)
    for _rr in range(_r + 1, 8):
        for _cc in (_c - 1, _c, _c + 1):
            if 0 <= _cc < 8:
                _mb |= 1 << (_rr * 8 + _cc)
    PASSED_MASK_W[_sq] = _mw
    PASSED_MASK_B[_sq] = _mb
CASTLE_CLEAR = [15] * 64
CASTLE_CLEAR[60] = 15 & ~3
CASTLE_CLEAR[63] = 15 & ~1
CASTLE_CLEAR[56] = 15 & ~2
CASTLE_CLEAR[4] = 15 & ~12
CASTLE_CLEAR[7] = 15 & ~4
CASTLE_CLEAR[0] = 15 & ~8
_rng = random.Random(20241223)
_Z_PIECE = [[0] * 64 for _ in range(13)]
for _i in range(13):
    for _sq in range(64):
        _Z_PIECE[_i][_sq] = _rng.getrandbits(64)
_Z_SIDE = _rng.getrandbits(64)
_Z_CASTLE = [_rng.getrandbits(64) for _ in range(16)]
_Z_EP = [_rng.getrandbits(64) for _ in range(65)]
_VALUE_BY_TYPE = (0, 100, 320, 330, 500, 900, 20000)
