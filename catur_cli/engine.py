import math
import random

from . import bots as bots_mod
from . import ml as ml_mod
from . import opening as opening_mod

papan = []
raja_putih_gerak = False
benteng_putih_kiri_gerak = False
benteng_putih_kanan_gerak = False
raja_hitam_gerak = False
benteng_hitam_kiri_gerak = False
benteng_hitam_kanan_gerak = False
ep_baris = -1
ep_kolom = -1

def reset_papan():
    global papan, raja_putih_gerak, benteng_putih_kiri_gerak, benteng_putih_kanan_gerak
    global raja_hitam_gerak, benteng_hitam_kiri_gerak, benteng_hitam_kanan_gerak
    global ep_baris, ep_kolom

    papan[:] = [
        ['r', 'n', 'b', 'q', 'k', 'b', 'n', 'r'],
        ['p', 'p', 'p', 'p', 'p', 'p', 'p', 'p'],
        ['.', '.', '.', '.', '.', '.', '.', '.'],
        ['.', '.', '.', '.', '.', '.', '.', '.'],
        ['.', '.', '.', '.', '.', '.', '.', '.'],
        ['.', '.', '.', '.', '.', '.', '.', '.'],
        ['P', 'P', 'P', 'P', 'P', 'P', 'P', 'P'],
        ['R', 'N', 'B', 'Q', 'K', 'B', 'N', 'R']
    ]
    raja_putih_gerak = benteng_putih_kiri_gerak = benteng_putih_kanan_gerak = False
    raja_hitam_gerak = benteng_hitam_kiri_gerak = benteng_hitam_kanan_gerak = False
    ep_baris = ep_kolom = -1
    global _tabel_transposisi, _langkah_pembunuh, _riwayat_heuristik
    try:
        _tabel_transposisi.clear()
        _langkah_pembunuh = [[] for _ in range(128)]
        _riwayat_heuristik.clear()
    except Exception:
        pass

def simpan_state():
    return {
        'grid': [baris[:] for baris in papan],
        'rPG': raja_putih_gerak, 'bPKG': benteng_putih_kiri_gerak, 'bPKnG': benteng_putih_kanan_gerak,
        'rHG': raja_hitam_gerak, 'bHKG': benteng_hitam_kiri_gerak, 'bHKnG': benteng_hitam_kanan_gerak,
        'epR': ep_baris, 'epC': ep_kolom
    }

def pulihkan_state(s):
    global papan, raja_putih_gerak, benteng_putih_kiri_gerak, benteng_putih_kanan_gerak
    global raja_hitam_gerak, benteng_hitam_kiri_gerak, benteng_hitam_kanan_gerak
    global ep_baris, ep_kolom

    papan[:] = [baris[:] for baris in s['grid']]
    raja_putih_gerak = s['rPG']
    benteng_putih_kiri_gerak = s['bPKG']
    benteng_putih_kanan_gerak = s['bPKnG']
    raja_hitam_gerak = s['rHG']
    benteng_hitam_kiri_gerak = s['bHKG']
    benteng_hitam_kanan_gerak = s['bHKnG']
    ep_baris = s['epR']
    ep_kolom = s['epC']

def nilai_bidak(b):
    return {'p': 100, 'n': 320, 'b': 330, 'r': 500, 'q': 900, 'k': 20000}.get(b.lower(), 0)

PST = {
    'p': (
        (0, 0, 0, 0, 0, 0, 0, 0),
        (50, 50, 50, 50, 50, 50, 50, 50),
        (10, 10, 20, 30, 30, 20, 10, 10),
        (5, 5, 10, 25, 25, 10, 5, 5),
        (0, 0, 0, 20, 20, 0, 0, 0),
        (5, -5, -10, 0, 0, -10, -5, 5),
        (5, 10, 10, -20, -20, 10, 10, 5),
        (0, 0, 0, 0, 0, 0, 0, 0),
    ),
    'n': (
        (-50, -40, -30, -30, -30, -30, -40, -50),
        (-40, -20, 0, 0, 0, 0, -20, -40),
        (-30, 0, 10, 15, 15, 10, 0, -30),
        (-30, 5, 15, 20, 20, 15, 5, -30),
        (-30, 0, 15, 20, 20, 15, 0, -30),
        (-30, 5, 10, 15, 15, 10, 5, -30),
        (-40, -20, 0, 5, 5, 0, -20, -40),
        (-50, -40, -30, -30, -30, -30, -40, -50),
    ),
    'b': (
        (-20, -10, -10, -10, -10, -10, -10, -20),
        (-10, 0, 0, 0, 0, 0, 0, -10),
        (-10, 0, 5, 10, 10, 5, 0, -10),
        (-10, 5, 5, 10, 10, 5, 5, -10),
        (-10, 0, 10, 10, 10, 10, 0, -10),
        (-10, 10, 10, 10, 10, 10, 10, -10),
        (-10, 5, 0, 0, 0, 0, 5, -10),
        (-20, -10, -10, -10, -10, -10, -10, -20),
    ),
    'r': (
        (0, 0, 0, 0, 0, 0, 0, 0),
        (5, 10, 10, 10, 10, 10, 10, 5),
        (-5, 0, 0, 0, 0, 0, 0, -5),
        (-5, 0, 0, 0, 0, 0, 0, -5),
        (-5, 0, 0, 0, 0, 0, 0, -5),
        (-5, 0, 0, 0, 0, 0, 0, -5),
        (-5, 0, 0, 0, 0, 0, 0, -5),
        (0, 0, 0, 5, 5, 0, 0, 0),
    ),
    'q': (
        (-20, -10, -10, -5, -5, -10, -10, -20),
        (-10, 0, 0, 0, 0, 0, 0, -10),
        (-10, 0, 5, 5, 5, 5, 0, -10),
        (-5, 0, 5, 5, 5, 5, 0, -5),
        (0, 0, 5, 5, 5, 5, 0, -5),
        (-10, 5, 5, 5, 5, 5, 0, -10),
        (-10, 0, 5, 0, 0, 0, 0, -10),
        (-20, -10, -10, -5, -5, -10, -10, -20),
    ),
    'k': (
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

def evaluasi_papan(gaya=0, pakai_ml=False):
    skor = 0
    bonus_putih = 0.0
    bonus_hitam = 0.0
    for r in range(8):
        for c in range(8):
            b = papan[r][c]
            if b == '.':
                continue
            putih = b.isupper()
            jenis = b.lower()
            baris_pst = r if putih else 7 - r
            nilai = nilai_bidak(b) + PST[jenis][baris_pst][c]
            skor += -nilai if putih else nilai

            if gaya == 2:
                tambah = 0.0
                if jenis in ('n', 'b'):
                    if (putih and r < 7) or (not putih and r > 0):
                        tambah += 8.0
                elif jenis == 'p':
                    if c in (3, 4) and ((putih and r <= 5) or (not putih and r >= 2)):
                        tambah += 8.0
                elif jenis == 'k':
                    if (putih and r == 7 and c in (6, 2, 7, 0)) or (
                            not putih and r == 0 and c in (6, 2, 7, 0)):
                        tambah += 20.0
                    elif c in (3, 4):
                        tambah -= 12.0
                if putih:
                    bonus_putih += tambah
                else:
                    bonus_hitam += tambah
            elif gaya == 3:
                tambah = 0.0
                if jenis == 'p':
                    tambah += (max(0, 6 - r) * 3.0) if putih else (max(0, r - 1) * 3.0)
                elif jenis == 'r':
                    tambah += 12.0 if (putih and r <= 3) or (not putih and r >= 4) else 0.0
                elif jenis == 'q':
                    tambah += 8.0 if (putih and r <= 5) or (not putih and r >= 2) else 0.0
                if putih:
                    bonus_putih += tambah
                else:
                    bonus_hitam += tambah

    if gaya == 3:
        kpb = posisi_raja(False)
        kpw = posisi_raja(True)
        bobot_serang = {'n': 5.0, 'b': 5.0, 'r': 9.0, 'q': 14.0}
        for r in range(8):
            for c in range(8):
                b = papan[r][c]
                if b == '.' or b.lower() not in bobot_serang:
                    continue
                putih = b.isupper()
                raja_lawan = kpb if putih else kpw
                if not raja_lawan:
                    continue
                jarak = abs(r - raja_lawan[0]) + abs(c - raja_lawan[1])
                serang = max(0, 10 - jarak) * bobot_serang[b.lower()] / 5.0
                if putih:
                    bonus_putih += serang
                else:
                    bonus_hitam += serang

    eval_bonus_putih = 0.0
    eval_bonus_hitam = 0.0

    bw = sum(1 for r in range(8) for c in range(8)
             if papan[r][c] == 'B')
    bb = sum(1 for r in range(8) for c in range(8)
             if papan[r][c] == 'b')
    if bw >= 2:
        eval_bonus_putih += 30.0
    if bb >= 2:
        eval_bonus_hitam += 30.0

    for putih_flag in (True, False):
        files = [0] * 8
        posisi_pion = []
        for r in range(8):
            for c in range(8):
                b = papan[r][c]
                if b == '.' or b.lower() != 'p' or b.isupper() != putih_flag:
                    continue
                files[c] += 1
                posisi_pion.append((r, c))

        for c in range(8):
            if files[c] > 1:
                pen = 15.0 * (files[c] - 1)
                if putih_flag:
                    eval_bonus_putih -= pen
                else:
                    eval_bonus_hitam -= pen

        for r, c in posisi_pion:
            kiri = files[c - 1] if c > 0 else 0
            kanan = files[c + 1] if c < 7 else 0
            if kiri == 0 and kanan == 0:
                if putih_flag:
                    eval_bonus_putih -= 20.0
                else:
                    eval_bonus_hitam -= 20.0

    for r in range(8):
        for c in range(8):
            b = papan[r][c]
            if b.lower() != 'p':
                continue
            putih_flag = b.isupper()

            musuh_ada = False
            if putih_flag:
                for cc in (c - 1, c, c + 1):
                    if 0 <= cc < 8:
                        for rr in range(r - 1, -1, -1):
                            if papan[rr][cc].lower() == 'p' and not papan[rr][cc].isupper():
                                musuh_ada = True
                                break
                    if musuh_ada:
                        break
                if not musuh_ada:
                    eval_bonus_putih += (6 - r) * 15.0
            else:
                for cc in (c - 1, c, c + 1):
                    if 0 <= cc < 8:
                        for rr in range(r + 1, 8):
                            if papan[rr][cc].lower() == 'p' and papan[rr][cc].isupper():
                                musuh_ada = True
                                break
                    if musuh_ada:
                        break
                if not musuh_ada:
                    eval_bonus_hitam += (r - 1) * 15.0

    for r in range(8):
        for c in range(8):
            b = papan[r][c]
            if b.lower() != 'r':
                continue
            putih_flag = b.isupper()
            own_pawn = False
            enemy_pawn = False
            for rr in range(8):
                if papan[rr][c].lower() == 'p':
                    if papan[rr][c].isupper() == putih_flag:
                        own_pawn = True
                    else:
                        enemy_pawn = True
            if not own_pawn and not enemy_pawn:
                if putih_flag:
                    eval_bonus_putih += 25.0
                else:
                    eval_bonus_hitam += 25.0
            elif (not own_pawn) and enemy_pawn:
                if putih_flag:
                    eval_bonus_putih += 12.0
                else:
                    eval_bonus_hitam += 12.0

    for putih_flag in (True, False):
        rk = ck = None
        for r in range(8):
            for c in range(8):
                if (putih_flag and papan[r][c] == 'K') or (not putih_flag and papan[r][c] == 'k'):
                    rk, ck = r, c
        if rk is None:
            continue

        front = rk - 1 if putih_flag else rk + 1
        if 0 <= front < 8:
            shield = 0
            for cc in (ck - 1, ck, ck + 1):
                if 0 <= cc < 8 and papan[front][cc].lower() == 'p' and papan[front][cc].isupper() == putih_flag:
                    shield += 1
            if shield < 2:
                pen = (2 - shield) * 20.0
                if putih_flag:
                    eval_bonus_putih -= pen
                else:
                    eval_bonus_hitam -= pen

    skor += eval_bonus_hitam - eval_bonus_putih
    skor += bonus_hitam - bonus_putih

    if pakai_ml:
        try:
            cp_ml, alpha = ml_mod.nilai_ml_putih(papan, level=gaya)
            if alpha > 0.0:
                putih_tangan = -float(skor)
                putih_campur = (1.0 - alpha) * putih_tangan + alpha * cp_ml
                skor = -putih_campur
        except Exception:
            pass
    return int(round(skor))

def jalur_bebas(r1, c1, r2, c2):
    dr = 1 if r2 > r1 else (-1 if r2 < r1 else 0)
    dc = 1 if c2 > c1 else (-1 if c2 < c1 else 0)
    r, c = r1 + dr, c1 + dc
    while r != r2 or c != c2:
        if papan[r][c] != '.':
            return False
        r += dr
        c += dc
    return True

def gerak_dasar_valid(r1, c1, r2, c2, giliran_putih):
    if not (0 <= r1 <= 7 and 0 <= c1 <= 7 and 0 <= r2 <= 7 and 0 <= c2 <= 7):
        return False
    if r1 == r2 and c1 == c2:
        return False

    bidak, target = papan[r1][c1], papan[r2][c2]
    if bidak == '.':
        return False
    if giliran_putih and not bidak.isupper():
        return False
    if not giliran_putih and not bidak.islower():
        return False
    if target != '.' and ((giliran_putih and target.isupper()) or (not giliran_putih and target.islower())):
        return False

    dr, dc = r2 - r1, c2 - c1
    jenis = bidak.lower()

    if jenis == 'p':
        if giliran_putih:
            if dc == 0 and dr == -1 and target == '.':
                return True
            if dc == 0 and r1 == 6 and dr == -2 and target == '.' and papan[5][c1] == '.':
                return True
            if abs(dc) == 1 and dr == -1 and (target != '.' or (r2 == ep_baris and c2 == ep_kolom)):
                return True
        else:
            if dc == 0 and dr == 1 and target == '.':
                return True
            if dc == 0 and r1 == 1 and dr == 2 and target == '.' and papan[2][c1] == '.':
                return True
            if abs(dc) == 1 and dr == 1 and (target != '.' or (r2 == ep_baris and c2 == ep_kolom)):
                return True
        return False
    elif jenis == 'r':
        return (dr == 0 or dc == 0) and jalur_bebas(r1, c1, r2, c2)
    elif jenis == 'n':
        return (abs(dr) == 2 and abs(dc) == 1) or (abs(dr) == 1 and abs(dc) == 2)
    elif jenis == 'b':
        return abs(dr) == abs(dc) and jalur_bebas(r1, c1, r2, c2)
    elif jenis == 'q':
        return (dr == 0 or dc == 0 or abs(dr) == abs(dc)) and jalur_bebas(r1, c1, r2, c2)
    elif jenis == 'k':
        return abs(dr) <= 1 and abs(dc) <= 1
    return False

_ARAH_KUDA = ((-2, -1), (-2, 1), (-1, -2), (-1, 2),
              (1, -2), (1, 2), (2, -1), (2, 1))

_ARAH_ORTO = ((-1, 0), (1, 0), (0, -1), (0, 1))

_ARAH_DIAG = ((-1, -1), (-1, 1), (1, -1), (1, 1))

def kotak_diserang(r_target, c_target, oleh_putih):
    pion = 'P' if oleh_putih else 'p'
    r_pion = r_target + (1 if oleh_putih else -1)
    if 0 <= r_pion <= 7:
        for c_pion in (c_target - 1, c_target + 1):
            if 0 <= c_pion <= 7 and papan[r_pion][c_pion] == pion:
                return True

    kuda = 'N' if oleh_putih else 'n'
    for dr, dc in _ARAH_KUDA:
        r, c = r_target + dr, c_target + dc
        if 0 <= r <= 7 and 0 <= c <= 7 and papan[r][c] == kuda:
            return True

    raja = 'K' if oleh_putih else 'k'
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            r, c = r_target + dr, c_target + dc
            if 0 <= r <= 7 and 0 <= c <= 7 and papan[r][c] == raja:
                return True

    benteng = 'RQ' if oleh_putih else 'rq'
    for dr, dc in _ARAH_ORTO:
        r, c = r_target + dr, c_target + dc
        while 0 <= r <= 7 and 0 <= c <= 7:
            b = papan[r][c]
            if b != '.':
                if b in benteng:
                    return True
                break
            r += dr
            c += dc

    gajah = 'BQ' if oleh_putih else 'bq'
    for dr, dc in _ARAH_DIAG:
        r, c = r_target + dr, c_target + dc
        while 0 <= r <= 7 and 0 <= c <= 7:
            b = papan[r][c]
            if b != '.':
                if b in gajah:
                    return True
                break
            r += dr
            c += dc

    return False

def sedang_skak(cek_putih):
    target_raja = 'K' if cek_putih else 'k'
    for r in range(8):
        for c in range(8):
            if papan[r][c] == target_raja:
                return kotak_diserang(r, c, not cek_putih)
    return True

def rokade_sah(r1, c1, r2, c2, giliran_putih):
    if sedang_skak(giliran_putih):
        return False
    if giliran_putih and r1 == 7 and c1 == 4 and r2 == 7 and not raja_putih_gerak:
        if c2 == 6 and not benteng_putih_kanan_gerak and papan[7][7] == 'R' and papan[7][5] == '.' and papan[7][6] == '.':
            return not kotak_diserang(7, 5, False) and not kotak_diserang(7, 6, False)
        if c2 == 2 and not benteng_putih_kiri_gerak and papan[7][0] == 'R' and papan[7][1] == '.' and papan[7][2] == '.' and papan[7][3] == '.':
            return not kotak_diserang(7, 3, False) and not kotak_diserang(7, 2, False)
    elif not giliran_putih and r1 == 0 and c1 == 4 and r2 == 0 and not raja_hitam_gerak:
        if c2 == 6 and not benteng_hitam_kanan_gerak and papan[0][7] == 'r' and papan[0][5] == '.' and papan[0][6] == '.':
            return not kotak_diserang(0, 5, True) and not kotak_diserang(0, 6, True)
        if c2 == 2 and not benteng_hitam_kiri_gerak and papan[0][0] == 'r' and papan[0][1] == '.' and papan[0][2] == '.' and papan[0][3] == '.':
            return not kotak_diserang(0, 3, True) and not kotak_diserang(0, 2, True)
    return False

def langkah_sah(r1, c1, r2, c2, giliran_putih):
    if papan[r1][c1].lower() == 'k' and abs(c2 - c1) == 2 and r1 == r2:
        return rokade_sah(r1, c1, r2, c2, giliran_putih)
    if not gerak_dasar_valid(r1, c1, r2, c2, giliran_putih):
        return False

    asal, tujuan = papan[r1][c1], papan[r2][c2]
    is_ep = (asal.lower() == 'p' and c1 != c2 and tujuan == '.' and r2 == ep_baris and c2 == ep_kolom)
    pion_ep = papan[r1][c2] if is_ep else '.'

    if is_ep:
        papan[r1][c2] = '.'
    papan[r2][c2] = asal
    papan[r1][c1] = '.'

    terancam = sedang_skak(giliran_putih)

    papan[r1][c1] = asal
    papan[r2][c2] = tujuan
    if is_ep:
        papan[r1][c2] = pion_ep

    return not terancam

def eksekusi_langkah(r1, c1, r2, c2, promosi_pilihan='Q'):
    global raja_putih_gerak, benteng_putih_kiri_gerak, benteng_putih_kanan_gerak
    global raja_hitam_gerak, benteng_hitam_kiri_gerak, benteng_hitam_kanan_gerak
    global ep_baris, ep_kolom

    bidak = papan[r1][c1]
    if bidak.lower() == 'k' and abs(c2 - c1) == 2:
        if c2 == 6:
            papan[r1][5], papan[r1][7] = papan[r1][7], '.'
        elif c2 == 2:
            papan[r1][3], papan[r1][0] = papan[r1][0], '.'

    if bidak.lower() == 'p' and c1 != c2 and papan[r2][c2] == '.' and r2 == ep_baris and c2 == ep_kolom:
        papan[r1][c2] = '.'

    if bidak.lower() == 'p' and abs(r2 - r1) == 2:
        ep_baris, ep_kolom = (r1 + r2) // 2, c1
    else:
        ep_baris = ep_kolom = -1

    if bidak == 'K': raja_putih_gerak = True
    if bidak == 'k': raja_hitam_gerak = True
    if (r1 == 7 and c1 == 0) or (r2 == 7 and c2 == 0): benteng_putih_kiri_gerak = True
    if (r1 == 7 and c1 == 7) or (r2 == 7 and c2 == 7): benteng_putih_kanan_gerak = True
    if (r1 == 0 and c1 == 0) or (r2 == 0 and c2 == 0): benteng_hitam_kiri_gerak = True
    if (r1 == 0 and c1 == 7) or (r2 == 0 and c2 == 7): benteng_hitam_kanan_gerak = True

    papan[r2][c2] = bidak
    papan[r1][c1] = '.'

    if papan[r2][c2] == 'P' and r2 == 0:
        papan[r2][c2] = promosi_pilihan.upper()
    elif papan[r2][c2] == 'p' and r2 == 7:
        papan[r2][c2] = promosi_pilihan.lower()

def dapatkan_langkah_bidak(r1, c1, giliran_putih):
    langkah = []
    for r2 in range(8):
        for c2 in range(8):
            if langkah_sah(r1, c1, r2, c2, giliran_putih):
                langkah.append((r2, c2))
    return langkah

def dapatkan_semua_langkah_sah(giliran_putih):
    daftar = []
    for r1 in range(8):
        for c1 in range(8):
            milik_sendiri = papan[r1][c1].isupper() if giliran_putih else papan[r1][c1].islower()
            if milik_sendiri:
                for r2 in range(8):
                    for c2 in range(8):
                        if langkah_sah(r1, c1, r2, c2, giliran_putih):
                            if papan[r2][c2] != '.':
                                daftar.insert(0, (r1, c1, r2, c2))
                            else:
                                daftar.append((r1, c1, r2, c2))
    return daftar

def minimax(kedalaman, alpha, beta, giliran_bot):
    if kedalaman == 0:
        return evaluasi_papan()

    langkah_tersedia = dapatkan_semua_langkah_sah(not giliran_bot)
    if not langkah_tersedia:
        if sedang_skak(not giliran_bot):
            return (-100000 - kedalaman) if giliran_bot else (100000 + kedalaman)
        return 0

    if giliran_bot:
        max_eval = -999999
        for l in langkah_tersedia:
            cadangan = simpan_state()
            eksekusi_langkah(l[0], l[1], l[2], l[3])
            ev = minimax(kedalaman - 1, alpha, beta, False)
            pulihkan_state(cadangan)
            max_eval = max(max_eval, ev)
            alpha = max(alpha, ev)
            if beta <= alpha:
                break
        return max_eval
    else:
        min_eval = 999999
        for l in langkah_tersedia:
            cadangan = simpan_state()
            eksekusi_langkah(l[0], l[1], l[2], l[3])
            ev = minimax(kedalaman - 1, alpha, beta, True)
            pulihkan_state(cadangan)
            min_eval = min(min_eval, ev)
            beta = min(beta, ev)
            if beta <= alpha:
                break
        return min_eval

def _urai_notasi(nota, putih):
    s = str(nota).strip().rstrip('+#')
    if s in ('O-O', 'O-O-O'):
        r = 7 if putih else 0
        return (r, 4, r, 6 if s == 'O-O' else 2, 'Q')
    if s and s[0] in 'KQRBN':
        s = s[1:]
    promosi = 'Q'
    if '=' in s:
        s, p = s.split('=', 1)
        promosi = (p[:1] or 'Q').upper()
    if len(s) < 5 or s[2] not in '-x':
        return None
    asal, tujuan = s[:2], s[3:5]
    if not ('a' <= asal[0] <= 'h' and '1' <= asal[1] <= '8'
            and 'a' <= tujuan[0] <= 'h' and '1' <= tujuan[1] <= '8'):
        return None
    return (8 - int(asal[1]), ord(asal[0]) - 97,
            8 - int(tujuan[1]), ord(tujuan[0]) - 97, promosi)

BUKU_HITAM = {
    (6, 4, 4, 4): ((1, 4, 3, 4), (1, 2, 3, 2), (1, 4, 2, 4), (1, 2, 2, 2),
                    (1, 3, 3, 3), (0, 6, 2, 5), (0, 1, 2, 2), (1, 6, 2, 6)),
    (6, 3, 4, 3): ((1, 3, 3, 3), (1, 2, 3, 2), (0, 6, 2, 5), (1, 4, 2, 4),
                    (1, 6, 2, 6), (0, 1, 2, 2)),
    (6, 6, 5, 6): ((0, 6, 2, 5), (1, 3, 3, 3), (1, 2, 3, 2), (1, 4, 3, 4),
                    (1, 6, 2, 6), (1, 4, 2, 4)),
    (6, 2, 4, 2): ((1, 4, 3, 4), (1, 2, 3, 2), (0, 6, 2, 5), (1, 4, 2, 4),
                    (1, 6, 2, 6), (1, 3, 3, 3)),
    (6, 5, 4, 5): ((1, 4, 3, 4), (1, 3, 3, 3), (1, 2, 3, 2), (0, 6, 2, 5)),
    (6, 4, 5, 4): ((1, 4, 3, 4), (1, 2, 3, 2), (1, 3, 3, 3), (0, 6, 2, 5)),
}

BUKU_PEMBUKAAN = set()

for _pilihan in BUKU_HITAM.values():
    BUKU_PEMBUKAAN.update(_pilihan)

BUKU_PEMBUKAAN.update({
    (6, 4, 4, 4), (6, 3, 4, 3), (6, 6, 5, 6), (6, 2, 4, 2),
    (6, 5, 4, 5), (6, 4, 5, 4), (6, 1, 5, 2), (6, 0, 5, 2),
    (6, 5, 4, 5), (6, 6, 4, 6),
})

def _pilih_acak_atas(dinilai, margin, ambil, suhu=None):
    if not dinilai:
        return None
    data = list(dinilai)
    random.shuffle(data)
    data.sort(key=lambda x: -x[0])
    batas = data[0][0] - max(0, int(margin))
    kandidat = [x for x in data if x[0] >= batas][:max(1, int(ambil))]
    if len(kandidat) == 1:
        return kandidat[0][1]
    if suhu is None:
        suhu = max(1.0, float(margin) / 2.3)
    atas = kandidat[0][0]
    bobot = [math.exp((skor - atas) / suhu) + 0.10 for skor, _ in kandidat]
    undi = random.random() * (sum(bobot) or 1.0)
    akum = 0.0
    for (skor, l), w in zip(kandidat, bobot):
        akum += w
        if undi <= akum:
            return l
    return kandidat[0][1]

def _urai_langkah_riwayat(nota, putih):
    u = _urai_notasi(nota, putih)
    if u is None:
        u = _urai_uci(nota)
    return u

NAMA_RENCANA = {
    'serang_raja': 'Serang raja lawan',
    'tekan_bidak': 'Tekan bidak & ancaman',
    'kuasai_pusat': 'Rebut pusat',
    'ekspansi_sayap': 'Ekspansi sayap',
    'tukar_sederhana': 'Sederhanakan posisi',
}

_PUSAT_UTAMA = {(3, 3), (3, 4), (4, 3), (4, 4)}

_PUSAT_LUAS = {(r, c) for r in (2, 3, 4, 5) for c in (2, 3, 4, 5)}

def _nilai_bot(putih_bot, gaya=0):
    ev = evaluasi_papan(gaya, True)
    return -ev if putih_bot else ev

def _nilai_serangan(putih_penyerang):
    rk = posisi_raja(not putih_penyerang)
    if not rk:
        return 0.0
    bobot = {'q': 4.0, 'r': 2.5, 'b': 1.7, 'n': 1.9, 'p': 0.6}
    total = 0.0
    for r in range(8):
        for c in range(8):
            b = papan[r][c]
            if b == '.' or b.isupper() != putih_penyerang:
                continue
            jenis = b.lower()
            if jenis == 'k':
                continue
            jarak = max(abs(r - rk[0]), abs(c - rk[1]))
            if jarak <= 2:
                total += bobot.get(jenis, 0.4) * 2.2
            elif jarak <= 4:
                total += bobot.get(jenis, 0.4)
            elif jarak <= 6:
                total += bobot.get(jenis, 0.4) * 0.25

    baris_rumah = 7 if putih_penyerang else 0
    if rk[0] != baris_rumah or rk[1] in (3, 4):
        total += 1.8
    return total

def _pilih_rencana_baru(sesi, putih_bot, gaya_info, gaya, gagal_sebelum=None):
    m = _material_putih()
    mat_bot = m if putih_bot else -m
    serang = _nilai_serangan(putih_bot)
    ancaman_lawan = _nilai_serangan(not putih_bot)
    gagal = list(gagal_sebelum or [])
    rk = posisi_raja(not putih_bot)
    target_acak = random.choice(('kiri', 'kanan'))
    if rk:
        target_acak = 'kanan' if rk[1] >= 4 else 'kiri'

    bobot = {
        'serang_raja': 0.55 + min(2.2, serang * 0.085),
        'tekan_bidak': 1.05 + min(0.9, ancaman_lawan * 0.03),
        'kuasai_pusat': 1.0,
        'ekspansi_sayap': 0.85,
        'tukar_sederhana': 0.30,
    }
    if mat_bot <= -150:
        bobot['serang_raja'] += 1.1
        bobot['tekan_bidak'] += 0.4
        bobot['tukar_sederhana'] *= 0.3
    elif mat_bot >= 200:
        bobot['tukar_sederhana'] += 1.55
        bobot['serang_raja'] += 0.25
    if rk and (rk[0] != (0 if putih_bot else 7) or rk[1] in (3, 4)):
        bobot['serang_raja'] += 0.65
    if gaya <= 1:
        bobot['serang_raja'] *= 0.55
        bobot['tukar_sederhana'] *= 0.5
        bobot['kuasai_pusat'] += 0.3
    elif gaya == 3:
        bobot['serang_raja'] += 0.55
        bobot['tekan_bidak'] += 0.2

    for tipe_lama, target_lama in gagal:
        if tipe_lama in bobot:
            bobot[tipe_lama] *= 0.22
            if tipe_lama == 'serang_raja' and target_lama == target_acak:
                bobot[tipe_lama] *= 0.55

    total = sum(bobot.values()) or 1.0
    undi = random.random() * total
    akum = 0.0
    tipe = 'kuasai_pusat'
    for t, w in bobot.items():
        akum += w
        if undi <= akum:
            tipe = t
            break

    target = target_acak
    if tipe == 'ekspansi_sayap':
        kiri = sum(1 for r in range(8) for c in range(4)
                   if papan[r][c] != '.' and papan[r][c].lower() == 'p'
                   and papan[r][c].isupper() == putih_bot)
        kanan = sum(1 for r in range(8) for c in range(4, 8)
                    if papan[r][c] != '.' and papan[r][c].lower() == 'p'
                    and papan[r][c].isupper() == putih_bot)
        if kiri != kanan:
            target = 'kiri' if kiri > kanan else 'kanan'
        else:
            target = target_acak
    elif tipe != 'serang_raja':
        target = None

    skor = _nilai_bot(putih_bot, gaya)
    r = {
        'tipe': tipe,
        'target': target,
        'level': int(gaya),
        'umur': 0,
        'awal': skor,
        'puncak': skor,
        'serang_awal': serang,
        'serang_puncak': serang,
        'gagal': gagal[-3:],
        'nama': NAMA_RENCANA.get(tipe, tipe),
    }
    if sesi is not None:
        sesi._rencana_bot = r
        sesi._rencana_nama = r['nama']
    return r

def _perbarui_rencana(sesi, putih_bot, gaya):
    gaya_info = opening_mod.GAYA_BOT.get(gaya, opening_mod.GAYA_BOT[2])
    r = getattr(sesi, '_rencana_bot', None) if sesi is not None else None
    if not isinstance(r, dict) or r.get('level') != int(gaya):
        return _pilih_rencana_baru(sesi, putih_bot, gaya_info, gaya)
    skor = _nilai_bot(putih_bot, gaya)
    serang = _nilai_serangan(putih_bot)
    r['umur'] = int(r.get('umur', 0)) + 1
    r['serang_puncak'] = max(float(r.get('serang_puncak', serang)), serang)
    puncak = float(r.get('puncak', skor))
    awal = float(r.get('awal', skor))
    tipe = r.get('tipe')
    countered = False
    turun = puncak - skor
    if tipe == 'serang_raja':
        if skor < awal - 65 or turun >= 85:
            countered = True
        elif (r['umur'] >= 2 and serang <= max(1.0, float(r.get('serang_awal', 0))) * 0.62
              and r['serang_puncak'] - serang >= 1.4):
            countered = True
    elif tipe == 'tekan_bidak':
        if skor < awal - 55 or turun >= 75:
            countered = True
    else:
        if skor < awal - 75 or turun >= 95:
            countered = True
    if r['umur'] > int(gaya_info.get('umur_rencana', 4)):
        countered = True
    if countered:
        gagal = list(r.get('gagal') or [])
        gagal.append((tipe, r.get('target')))
        return _pilih_rencana_baru(sesi, putih_bot, gaya_info, gaya,
                                   gagal_sebelum=gagal[-3:])
    r['puncak'] = max(puncak, skor)
    return r

def _bonus_rencana(l, putih, rencana, gaya):
    if not rencana:
        return 0.0
    tipe = rencana.get('tipe')
    target = rencana.get('target')
    r1, c1, r2, c2 = l[:4]
    cadangan = simpan_state()
    bonus = 0.0
    try:
        bidak = papan[r1][c1]
        jenis = bidak.lower()
        target_bidak = papan[r2][c2]
        tangkap = target_bidak != '.'
        if jenis == 'p' and c1 != c2 and target_bidak == '.':
            tangkap = papan[r1][c2] != '.'
        eksekusi_langkah(r1, c1, r2, c2, 'Q')
        skak = sedang_skak(not putih)
        rk = posisi_raja(not putih)

        if tipe == 'serang_raja' and rk:
            if skak:
                bonus += 26.0
            jarak_awal = max(abs(r1 - rk[0]), abs(c1 - rk[1]))
            jarak_baru = max(abs(r2 - rk[0]), abs(c2 - rk[1]))
            if jenis in ('q', 'r', 'b', 'n'):
                bonus += max(-8.0, min(14.0, (jarak_awal - jarak_baru) * 5.0))
                if jarak_baru <= 2:
                    bonus += 16.0
            if jenis == 'p':
                if abs(r2 - rk[0]) + abs(c2 - rk[1]) <= 3:
                    bonus += 13.0
                elif c2 in ((0, 1, 2, 3) if target == 'kiri' else (4, 5, 6, 7)):
                    bonus += 6.0
            if target == 'kiri' and c2 < 4:
                bonus += 4.0
            elif target == 'kanan' and c2 >= 4:
                bonus += 4.0
            if tangkap:
                bonus += 10.0
        elif tipe == 'tekan_bidak':
            if tangkap:
                bonus += 22.0
            if skak:
                bonus += 12.0

            korban = []
            for r in range(8):
                for c in range(8):
                    b = papan[r][c]
                    if b == '.' or b.isupper() == putih or b.lower() == 'k':
                        continue
                    if gerak_dasar_valid(r2, c2, r, c, putih):
                        korban.append(nilai_bidak(b))
            if korban:
                korban.sort(reverse=True)
                bonus += min(16.0, korban[0] / 60.0 + (8.0 if len(korban) >= 2 else 0.0))
        elif tipe == 'kuasai_pusat':
            if (r2, c2) in _PUSAT_UTAMA:
                bonus += 20.0
            elif (r2, c2) in _PUSAT_LUAS:
                bonus += 9.0
            if jenis in ('n', 'b') and ((putih and r1 == 7) or (not putih and r1 == 0)):
                bonus += 11.0
            if jenis == 'p' and c2 in (3, 4) and not tangkap:
                bonus += 11.0
            if skak:
                bonus += 6.0
        elif tipe == 'ekspansi_sayap':
            sisi_ok = (c2 < 4) if target == 'kiri' else (c2 >= 4)
            if sisi_ok:
                if jenis == 'p' and not tangkap:
                    bonus += 15.0
                elif jenis in ('r', 'q', 'b', 'n'):
                    bonus += 12.0
                else:
                    bonus += 4.0
            if tangkap and sisi_ok:
                bonus += 8.0
            if skak:
                bonus += 5.0
        elif tipe == 'tukar_sederhana':
            if tangkap:
                bonus += 26.0
                if nilai_bidak(target_bidak) >= 300:
                    bonus += 6.0
            elif jenis in ('r', 'q') and (r2, c2) in _PUSAT_LUAS:
                bonus += 5.0

        if skak and tipe != 'serang_raja' and tipe != 'tekan_bidak':
            bonus += 5.0
        if jenis == 'k' and abs(c2 - c1) == 2:
            bonus += 7.0
    finally:
        pulihkan_state(cadangan)
    return max(-15.0, min(42.0, bonus))

def _perkiraan_kedalaman(gaya_info, jumlah_langkah, jumlah_bidak):
    kedalaman = max(1, int(gaya_info.get('kedalaman', 2)))
    if kedalaman >= 3:
        if jumlah_langkah > 34 or jumlah_bidak > 24:
            kedalaman = 2
    return kedalaman

def _urai_uci(uci):
    s = str(uci).strip().lower()
    if len(s) not in (4, 5):
        return None
    if not ('a' <= s[0] <= 'h' and '1' <= s[1] <= '8'
            and 'a' <= s[2] <= 'h' and '1' <= s[3] <= '8'):
        return None
    promosi = 'Q'
    if len(s) == 5:
        if s[4] not in 'qrbn':
            return None
        promosi = s[4].upper()
    return (8 - int(s[1]), ord(s[0]) - 97,
            8 - int(s[3]), ord(s[2]) - 97, promosi)

def _uci_dari_urai(urai):
    if not urai:
        return ''
    r1, c1, r2, c2 = urai[:4]
    promosi = urai[4] if len(urai) > 4 else 'Q'
    s = f"{nama_kotak(r1, c1)}{nama_kotak(r2, c2)}"
    if len(urai) > 4 and str(promosi).upper() != 'Q':
        s += str(promosi).lower()
    return s

MATE_SKOR = 100000

def _eval_stm(putih, gaya=0, pakai_ml=False):
    ev = evaluasi_papan(gaya, pakai_ml)
    return -ev if putih else ev

def _kunci_urut(l):
    target = papan[l[2]][l[3]]
    bidak = papan[l[0]][l[1]]
    if target != '.':
        return (0, -(nilai_bidak(target) * 16 - nilai_bidak(bidak)))
    if bidak.lower() == 'p' and l[1] != l[3]:
        return (0, -100)
    if bidak.lower() == 'p' and l[2] in (0, 7):
        return (1, -nilai_bidak('q'))
    return (2, 0)

def _kandidat_pseudo(putih, hanya_tangkapan=False):
    hasil = []
    arah_pion = -1 if putih else 1
    awal_pion = 6 if putih else 1
    for r in range(8):
        baris = papan[r]
        for c in range(8):
            b = baris[c]
            if b == '.' or b.isupper() != putih:
                continue
            jenis = b.lower()
            if jenis == 'p':
                r2 = r + arah_pion
                if 0 <= r2 <= 7:
                    if papan[r2][c] == '.':
                        if not hanya_tangkapan:
                            hasil.append((r, c, r2, c))
                            if r == awal_pion and papan[r + 2 * arah_pion][c] == '.':
                                hasil.append((r, c, r + 2 * arah_pion, c))
                        elif r2 in (0, 7):
                            hasil.append((r, c, r2, c))
                    for dc in (-1, 1):
                        c2 = c + dc
                        if 0 <= c2 <= 7:
                            t = papan[r2][c2]
                            if t != '.' and t.isupper() != putih:
                                hasil.append((r, c, r2, c2))
                            elif (t == '.' and r2 == ep_baris
                                  and c2 == ep_kolom):
                                hasil.append((r, c, r2, c2))
            elif jenis == 'n':
                for dr, dc in _ARAH_KUDA:
                    r2, c2 = r + dr, c + dc
                    if 0 <= r2 <= 7 and 0 <= c2 <= 7:
                        t = papan[r2][c2]
                        if t == '.':
                            if not hanya_tangkapan:
                                hasil.append((r, c, r2, c2))
                        elif t.isupper() != putih:
                            hasil.append((r, c, r2, c2))
            elif jenis in ('b', 'r', 'q'):
                if jenis == 'b':
                    arah = _ARAH_DIAG
                elif jenis == 'r':
                    arah = _ARAH_ORTO
                else:
                    arah = _ARAH_ORTO + _ARAH_DIAG
                for dr, dc in arah:
                    r2, c2 = r + dr, c + dc
                    while 0 <= r2 <= 7 and 0 <= c2 <= 7:
                        t = papan[r2][c2]
                        if t == '.':
                            if not hanya_tangkapan:
                                hasil.append((r, c, r2, c2))
                        else:
                            if t.isupper() != putih:
                                hasil.append((r, c, r2, c2))
                            break
                        r2 += dr
                        c2 += dc
            elif jenis == 'k':
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        r2, c2 = r + dr, c + dc
                        if 0 <= r2 <= 7 and 0 <= c2 <= 7:
                            t = papan[r2][c2]
                            if t == '.':
                                if not hanya_tangkapan:
                                    hasil.append((r, c, r2, c2))
                            elif t.isupper() != putih:
                                hasil.append((r, c, r2, c2))
                if not hanya_tangkapan and c == 4:
                    if putih and r == 7:
                        if not raja_putih_gerak:
                            if not benteng_putih_kanan_gerak:
                                hasil.append((7, 4, 7, 6))
                            if not benteng_putih_kiri_gerak:
                                hasil.append((7, 4, 7, 2))
                    elif not putih and r == 0:
                        if not raja_hitam_gerak:
                            if not benteng_hitam_kanan_gerak:
                                hasil.append((0, 4, 0, 6))
                            if not benteng_hitam_kiri_gerak:
                                hasil.append((0, 4, 0, 2))
    return hasil

def _saring_sah(putih, kandidat):
    hasil = []
    for l in kandidat:
        if len(l) > 4 or langkah_sah(l[0], l[1], l[2], l[3], putih):
            hasil.append(l)
    return hasil

def _langkah_sah_urut(putih):
    daftar = _saring_sah(putih, _kandidat_pseudo(putih, False))
    daftar.sort(key=_kunci_urut)
    return daftar

def _cari_mate_dalam_1(putih, daftar=None):
    if daftar is None:
        daftar = _langkah_sah_urut(putih)
    for l in daftar:
        cadangan = simpan_state()
        eksekusi_langkah(l[0], l[1], l[2], l[3],
                         l[4] if len(l) > 4 else 'Q')
        mate = sedang_skak(not putih) and not _langkah_sah_urut(not putih)
        pulihkan_state(cadangan)
        if mate:
            return l
    return None

def _mate_dalam_2_dipaksa(putih, balasan=None, maks_balasan=4):
    if balasan is None:
        balasan = _langkah_sah_urut(not putih)
    if not balasan or len(balasan) > maks_balasan:
        return False
    cadangan = simpan_state()
    try:
        for bl in balasan:
            cad = simpan_state()
            eksekusi_langkah(bl[0], bl[1], bl[2], bl[3],
                             bl[4] if len(bl) > 4 else 'Q')
            ada = _cari_mate_dalam_1(putih) is not None
            pulihkan_state(cad)
            if not ada:
                return False
        return True
    finally:
        pulihkan_state(cadangan)

def _tangkapan_sah_urut(putih):
    daftar = _saring_sah(putih, _kandidat_pseudo(putih, True))
    daftar.sort(key=_kunci_urut)
    return daftar

def _quiescence(putih, alpha, beta, ply, sisa, gaya=0, pakai_ml=False):
    if sedang_skak(putih):
        ms = _langkah_sah_urut(putih)
        if not ms:
            return -MATE_SKOR + ply
        if sisa <= 0:
            return _eval_stm(putih, gaya, pakai_ml)
        for l in ms:
            cadangan = simpan_state()
            eksekusi_langkah(l[0], l[1], l[2], l[3])
            skor = -_quiescence(not putih, -beta, -alpha, ply + 1, sisa - 1,
                                gaya, pakai_ml)
            pulihkan_state(cadangan)
            if skor >= beta:
                return beta
            if skor > alpha:
                alpha = skor
        return alpha

    stand = _eval_stm(putih, gaya, pakai_ml)
    if sisa <= 0:
        return stand
    if stand >= beta:
        return beta
    if stand > alpha:
        alpha = stand

    for l in _tangkapan_sah_urut(putih):
        target = papan[l[2]][l[3]]
        bidak = papan[l[0]][l[1]]
        gain = nilai_bidak(target) if target != '.' else (
            nilai_bidak('p') if c_gain_ep(bidak, l) else nilai_bidak('q'))
        if stand + gain + 200 < alpha:
            continue
        cadangan = simpan_state()
        eksekusi_langkah(l[0], l[1], l[2], l[3])
        skor = -_quiescence(not putih, -beta, -alpha, ply + 1, sisa - 1,
                            gaya, pakai_ml)
        pulihkan_state(cadangan)
        if skor >= beta:
            return beta
        if skor > alpha:
            alpha = skor
    return alpha

def c_gain_ep(bidak, l):
    return (bidak.lower() == 'p' and l[1] != l[3]
            and papan[l[2]][l[3]] == '.')

_tabel_transposisi = {}

_langkah_pembunuh = [[] for _ in range(128)]

_riwayat_heuristik = {}

def _pos_key():
    cells = []
    for r in range(8):
        cells.extend(papan[r])
    return (tuple(cells), raja_putih_gerak, benteng_putih_kiri_gerak,
            benteng_putih_kanan_gerak, raja_hitam_gerak,
            benteng_hitam_kiri_gerak, benteng_hitam_kanan_gerak,
            ep_baris, ep_kolom)

def _search(putih, kedalaman, alpha, beta, ply, gaya=0, pakai_ml=False):
    if kedalaman <= 0:
        return _quiescence(putih, alpha, beta, ply, 3, gaya, pakai_ml)
    alpha0 = alpha

    key = (_pos_key(), putih, gaya, pakai_ml)
    entry = _tabel_transposisi.get(key)
    if entry is not None and entry[0] >= kedalaman:
        _d, flag, val, _mv = entry
        if flag == 0:
            return val
        if flag == 1 and val >= beta:
            return val
        if flag == 2 and val <= alpha:
            return val
    ms = _langkah_sah_urut(putih)
    if not ms:
        if sedang_skak(putih):
            return -MATE_SKOR + ply
        return 0

    tt_move = entry[3] if entry is not None else None
    def _order_key(l):
        if tt_move is not None and l == tt_move:
            return (-10**9,)
        if ply < len(_langkah_pembunuh) and l in _langkah_pembunuh[ply]:
            return (-10**8,)
        h = _riwayat_heuristik.get((l[0], l[1], l[2], l[3]), 0)
        try:
            base = _kunci_urut(l)
        except Exception:
            base = (2, 0)
        return (-(h),) + tuple(base)
    try:
        ms = sorted(ms, key=_order_key)
    except Exception:
        try:
            ms = sorted(ms, key=_kunci_urut)
        except Exception:
            pass

    if (kedalaman >= 2 and not sedang_skak(putih)):
        try:
            mat = 0
            for r in range(8):
                for c in range(8):
                    b = papan[r][c]
                    if b == '.' or b.lower() in ('p', 'k'):
                        continue
                    mat += nilai_bidak(b)
            if mat >= 800:
                cadangan = simpan_state()
                skor = -_search(not putih, kedalaman - 2, -beta, -beta + 1,
                                ply + 1, gaya, pakai_ml)
                pulihkan_state(cadangan)
                if skor >= beta:
                    return beta
        except Exception:
            pass
    bestscore = -MATE_SKOR * 4
    bestmove = None
    i = 0
    for l in ms:
        i += 1
        cadangan = simpan_state()
        eksekusi_langkah(l[0], l[1], l[2], l[3])

        reduksi = 0
        if (i > 3 and kedalaman >= 3 and not sedang_skak(putih)
                and papan[l[2]][l[3]] == '.' and not (papan[l[0]][l[1]].lower() == 'p' and l[2] in (0, 7))):
            reduksi = 1
        if reduksi:
            skor_lawan = _search(not putih, kedalaman - 1 - reduksi,
                                 -beta, -alpha, ply + 1, gaya, pakai_ml)
            if skor_lawan > -MATE_SKOR * 4 and skor_lawan < MATE_SKOR * 4:
                if skor_lawan > alpha:
                    skor_lawan = _search(not putih, kedalaman - 1,
                                         -beta, -alpha, ply + 1, gaya, pakai_ml)
        else:
            skor_lawan = _search(not putih, kedalaman - 1,
                                 -beta, -alpha, ply + 1, gaya, pakai_ml)
        pulihkan_state(cadangan)
        skor = -skor_lawan
        if skor > bestscore:
            bestscore = skor
            bestmove = l
        if skor >= beta:
            if ply < len(_langkah_pembunuh):
                if l not in _langkah_pembunuh[ply]:
                    _langkah_pembunuh[ply] = ([l] + _langkah_pembunuh[ply])[:2]
            _riwayat_heuristik[(l[0], l[1], l[2], l[3])] = _riwayat_heuristik.get((l[0], l[1], l[2], l[3]), 0) + kedalaman * kedalaman

            if abs(skor) < MATE_SKOR - 1000:
                _tabel_transposisi[key] = (kedalaman, 1, skor, bestmove)
            return skor
        if skor > alpha:
            alpha = skor

    if abs(bestscore) < MATE_SKOR - 1000:
        if bestscore <= alpha0:
            _tabel_transposisi[key] = (kedalaman, 2, bestscore, bestmove)
        elif bestscore >= beta:
            _tabel_transposisi[key] = (kedalaman, 1, bestscore, bestmove)
        else:
            _tabel_transposisi[key] = (kedalaman, 0, bestscore, bestmove)
    return bestscore

def _skor_semua_langkah(putih, kedalaman, gaya=0, pakai_ml=False, daftar=None):
    if daftar is None:
        daftar = _langkah_sah_urut(putih)
    hasil = []
    for l in daftar:
        cadangan = simpan_state()
        eksekusi_langkah(l[0], l[1], l[2], l[3])
        if kedalaman <= 1:
            skor_lawan = _quiescence(not putih, -MATE_SKOR * 4,
                                     MATE_SKOR * 4, 1, 3, gaya, pakai_ml)
        else:
            skor_lawan = _search(not putih, kedalaman - 1,
                                 -MATE_SKOR * 4, MATE_SKOR * 4, 1,
                                 gaya, pakai_ml)
        pulihkan_state(cadangan)
        hasil.append((-skor_lawan, l))
    return hasil

def _cari_root(putih, kedalaman, gaya=0, pakai_ml=False):
    daftar = _langkah_sah_urut(putih)
    if not daftar:
        return None
    try:
        daftar = sorted(daftar, key=_kunci_urut)
    except Exception:
        pass
    terbaik = None
    alpha = -MATE_SKOR * 4
    for l in daftar:
        cadangan = simpan_state()
        eksekusi_langkah(l[0], l[1], l[2], l[3])
        if kedalaman <= 1:
            skor_lawan = _quiescence(not putih, -MATE_SKOR * 4, -alpha, 1,
                                     3, gaya, pakai_ml)
        else:
            skor_lawan = _search(not putih, kedalaman - 1, -MATE_SKOR * 4,
                                 -alpha, 1, gaya, pakai_ml)
        pulihkan_state(cadangan)
        skor = -skor_lawan
        if terbaik is None or skor > terbaik[0]:
            terbaik = (skor, l)
            if skor > alpha:
                alpha = skor
    return terbaik

def _pilih_taktis_bot(dinilai, rencana, putih_bot, gaya, gaya_info):
    if not dinilai:
        return None
    data = list(dinilai)
    random.shuffle(data)
    data.sort(key=lambda x: -x[0])
    margin = max(1, int(gaya_info.get('margin', 55)))
    ambil = max(1, int(gaya_info.get('ambil', 3)))
    batas = data[0][0] - margin
    kandidat = [x for x in data if x[0] >= batas][:ambil]
    if len(kandidat) == 1:
        return kandidat[0][1]

    bobot_rencana = float(gaya_info.get('bobot_rencana', 0.75))
    derau = max(0.0, float(gaya_info.get('derau', 30)))
    nilai = []
    for skor, l in kandidat:
        bonus = 0.0
        if rencana:
            try:
                bonus = _bonus_rencana(l, putih_bot, rencana, gaya) * bobot_rencana
            except Exception:
                bonus = 0.0
        nilai.append((float(skor) + bonus + random.uniform(-derau, derau), l))

    maks = max(v for v, _ in nilai)
    suhu = max(4.0, derau * 0.75 + margin / 6.0)
    bobot = [math.exp((v - maks) / suhu) + 0.06 for v, _ in nilai]
    undi = random.random() * (sum(bobot) or 1.0)
    akum = 0.0
    for (_, l), w in zip(nilai, bobot):
        akum += w
        if undi <= akum:
            return l
    return nilai[0][1]

def pilih_langkah_bot(level_ai, riwayat=None, sesi=None, putih_bot=None):
    if putih_bot is None:
        if sesi is not None and getattr(sesi, 'mode', 'bot') in ('bot', 'coach'):
            putih_bot = (getattr(sesi, 'warna_kamu', 'putih') == 'hitam')
        else:
            putih_bot = False
    putih_bot = bool(putih_bot)
    langkah_bot = dapatkan_semua_langkah_sah(putih_bot)
    if not langkah_bot:
        return None
    gaya_info = opening_mod.GAYA_BOT.get(level_ai, opening_mod.GAYA_BOT[2])
    elo_bot = getattr(sesi, 'elo_bot', None) if sesi is not None else None
    if elo_bot is not None:
        gaya_info = bots_mod.parameter_elo(elo_bot, gaya_info)
    riwayat = list(riwayat or [])

    if len(riwayat) <= 28:
        uci_riwayat = []
        lengkap = True
        for i, nota in enumerate(riwayat):
            urai = _urai_notasi(nota, i % 2 == 0)
            if not urai:
                lengkap = False
                break
            uci_riwayat.append(_uci_dari_urai(urai))
        paritas = 0 if putih_bot else 1
        if lengkap and len(uci_riwayat) % 2 == paritas:
            kandidat = opening_mod.kandidat_buku(
                level_ai, uci_riwayat, sisi=('putih' if putih_bot else 'hitam'))
            sah = set(langkah_bot)
            siap = []
            for line_id, nama, uci in kandidat:
                u = _urai_uci(uci)
                if u and u[:4] in sah:
                    siap.append((line_id, nama, u[:4], uci))
            if siap:
                peta_langkah = {x[0]: x[3] for x in siap}
                kunci_buka = (f"{int(level_ai)}:"
                              f"{'putih' if putih_bot else 'hitam'}")
                pilihan_id = ml_mod.pilih_kandidat(
                    level_ai, [x[0] for x in siap],
                    langkah_map=peta_langkah, kunci=kunci_buka,
                    ingat=(len(uci_riwayat) <= 1))
                terpilih = next((x for x in siap if x[0] == pilihan_id), siap[0])
                if sesi is not None:
                    sesi._buka_id = terpilih[0]
                    sesi.pembukaan_bot = terpilih[1]
                    if getattr(sesi, '_buka_nama_diumumkan', None) != terpilih[1]:
                        sesi._info_buku = terpilih[1]
                        sesi._buka_nama_diumumkan = terpilih[1]
                return terpilih[2]

    rencana = None
    try:
        rencana = _perbarui_rencana(sesi, putih_bot, level_ai)
    except Exception:
        rencana = None

    if random.randint(0, 99) < int(gaya_info.get('peluang_acak', 0)):
        return random.choice(langkah_bot)

    jumlah_bidak = sum(1 for r in range(8) for c in range(8)
                       if papan[r][c] != '.')
    kedalaman = _perkiraan_kedalaman(gaya_info, len(riwayat), jumlah_bidak)
    dinilai = _skor_semua_langkah(putih_bot, kedalaman, gaya=level_ai,
                                  pakai_ml=True, daftar=langkah_bot)
    return _pilih_taktis_bot(dinilai, rencana, putih_bot, level_ai, gaya_info)

NAMA_BIDAK = {'p': 'Pion', 'r': 'Benteng', 'n': 'Kuda', 'b': 'Gajah', 'q': 'Menteri', 'k': 'Raja'}

NILAI_MATERIAL = {'p': 1, 'n': 3, 'b': 3, 'r': 5, 'q': 9, 'k': 0}

NAMA_LEVEL = {1: "EASY", 2: "MEDIUM", 3: "HARD"}

def nama_kotak(r, c):
    return f"{chr(97 + c)}{8 - r}"

def posisi_raja(putih):
    target = 'K' if putih else 'k'
    for r in range(8):
        for c in range(8):
            if papan[r][c] == target:
                return (r, c)
    return None

def notasi_dasar(r1, c1, r2, c2, bidak, tangkap, promosi):
    if bidak.lower() == 'k' and abs(c2 - c1) == 2:
        return "O-O" if c2 == 6 else "O-O-O"
    awalan = '' if bidak.lower() == 'p' else bidak.upper()
    s = f"{awalan}{nama_kotak(r1, c1)}{'x' if tangkap != '.' else '-'}{nama_kotak(r2, c2)}"
    if bidak.lower() == 'p' and r2 in (0, 7):
        s += f"={promosi.upper()}"
    return s

def notasi_langkah_papan(r1, c1, r2, c2, promosi='Q'):
    bidak = papan[r1][c1]
    tangkap = papan[r2][c2]
    if bidak.lower() == 'p' and c1 != c2 and tangkap == '.':
        tangkap = papan[r1][c2]
    return notasi_dasar(r1, c1, r2, c2, bidak, tangkap, promosi)

def _material_putih():
    total = 0
    for baris in papan:
        for b in baris:
            if b == '.':
                continue
            v = nilai_bidak(b)
            total += v if b.isupper() else -v
    return total
