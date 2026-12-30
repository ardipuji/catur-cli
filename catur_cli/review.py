import math

from .i18n import nama_bidak, tr

from . import ml as ml_mod
from . import opening as opening_mod
from . import review_engine as review_engine_mod
from .engine import (
    MATE_SKOR,
    NAMA_BIDAK,
    NILAI_MATERIAL,
    _cari_mate_dalam_1,
    _cari_root,
    _eval_stm,
    _kunci_urut,
    _langkah_sah_urut,
    _mate_dalam_2_dipaksa,
    _material_putih,
    _quiescence,
    _search,
    _skor_semua_langkah,
    _tangkapan_sah_urut,
    _uci_dari_urai,
    _urai_uci,
    c_gain_ep,
    eksekusi_langkah,
    evaluasi_papan,
    gerak_dasar_valid,
    langkah_sah,
    nama_kotak,
    nilai_bidak,
    notasi_langkah_papan,
    papan,
    posisi_raja,
    pulihkan_state,
    reset_papan,
    sedang_skak,
    simpan_state,
)

_WINPCT_SIGMOID = 0.00368208
_AKURASI_BONUS = 120.0
_AKURASI_SKALA = 0.12
_AKURASI_OFFSET = 8.0

def _peluang_menang(cp):
    if cp >= MATE_SKOR - 1000:
        return 100.0
    if cp <= -(MATE_SKOR - 1000):
        return 0.0
    cp = max(-1000.0, min(1000.0, float(cp)))
    return 100.0 / (1.0 + math.exp(-_WINPCT_SIGMOID * cp))

def _akurasi_langkah(wp_sebelum, wp_sesudah, param=None):
    p = param if isinstance(param, dict) else ml_mod.parameter_ulasan()
    bonus = float(p.get('akurasi_bonus', _AKURASI_BONUS) or _AKURASI_BONUS)
    skala = float(p.get('akurasi_skala', _AKURASI_SKALA) or _AKURASI_SKALA)
    offset = float(p.get('akurasi_offset', _AKURASI_OFFSET) or _AKURASI_OFFSET)
    turun = max(0.0, min(100.0, float(wp_sebelum) - float(wp_sesudah)))
    nilai = bonus * math.exp(-skala * turun) - offset
    return max(0.0, min(100.0, nilai))

def _eval_putih_dari_skor(skor_melangkah, putih):
    if skor_melangkah >= MATE_SKOR - 1000:
        return 100.0 if putih else -100.0
    if skor_melangkah <= -(MATE_SKOR - 1000):
        return -100.0 if putih else 100.0
    cp = skor_melangkah if putih else -skor_melangkah
    return max(-99.0, min(99.0, cp / 100.0))

def _deteksi_pengorbanan(urai, putih, state_sebelum, skor_terbaik):
    cadangan = simpan_state()
    try:
        pulihkan_state(state_sebelum)
        bidak = papan[urai[0]][urai[1]]
        if bidak == '.' or bidak.lower() == 'p':
            return 0
        m0 = _material_putih()
        eksekusi_langkah(urai[0], urai[1], urai[2], urai[3],
                         urai[4] if len(urai) > 4 else 'Q')
        daftar_lawan = _langkah_sah_urut(not putih)
        if not daftar_lawan:
            return 0
        state_setelah = simpan_state()

        def _adalah_tangkapan(l):
            target = papan[l[2]][l[3]]
            if target != '.':
                return True
            bidak_l = papan[l[0]][l[1]]
            return bidak_l.lower() == 'p' and l[1] != l[3]

        def _sudah_bisa_ditangkap_sebelum(bl):
            cad = simpan_state()
            try:
                pulihkan_state(state_sebelum)
                if not _adalah_tangkapan(bl):
                    return False
                bidak_l = papan[bl[0]][bl[1]]
                if bidak_l == '.' or bidak_l.isupper() == putih:
                    return False
                return langkah_sah(bl[0], bl[1], bl[2], bl[3], not putih)
            finally:
                pulihkan_state(cad)

        kandidat = []
        terlihat = set()
        for l in daftar_lawan:
            if not _adalah_tangkapan(l):
                continue
            l = tuple(l[:4]) + (l[4] if len(l) > 4 else 'Q',)
            if l in terlihat:
                continue
            terlihat.add(l)
            if _sudah_bisa_ditangkap_sebelum(l):
                continue
            kandidat.append(l)
        if not kandidat:
            return 0

        def _nilai_tangkapan(l):
            t = papan[l[2]][l[3]]
            return nilai_bidak(t) if t != '.' else nilai_bidak('p')

        kandidat.sort(key=lambda l: -_nilai_tangkapan(l))
        kandidat = kandidat[:8]

        korban_maks = 0
        for bl in kandidat:
            pulihkan_state(state_setelah)
            eksekusi_langkah(bl[0], bl[1], bl[2], bl[3],
                             bl[4] if len(bl) > 4 else 'Q')
            state_setelah_tangkap = simpan_state()
            daftar_kita = _langkah_sah_urut(putih)
            if not daftar_kita:
                continue

            pilihan = []
            for jl in daftar_kita:
                bidak_k = papan[jl[0]][jl[1]]
                if _adalah_tangkapan(jl) or (bidak_k.lower() == 'p'
                                             and jl[2] in (0, 7)):
                    pilihan.append(tuple(jl[:4])
                                   + (jl[4] if len(jl) > 4 else 'Q',))
            terlihat2 = set()
            m1 = None
            adv1 = None
            for jl in pilihan:
                if jl in terlihat2:
                    continue
                terlihat2.add(jl)
                cad = simpan_state()
                pulihkan_state(state_setelah_tangkap)
                eksekusi_langkah(jl[0], jl[1], jl[2], jl[3], jl[4])
                m = _material_putih()
                adv = m if putih else -m
                pulihkan_state(cad)
                if adv1 is None or adv > adv1:
                    adv1 = adv
                    m1 = m
            if m1 is None:
                continue
            korban = (m0 - m1) if putih else (m1 - m0)
            if korban > korban_maks:
                korban_maks = korban
        return int(korban_maks) if korban_maks >= 150 else 0
    finally:
        pulihkan_state(cadangan)

def _ide_langkah(state_sebelum, state_sesudah, urai, putih, nota):
    cadangan = simpan_state()
    r1, c1, r2, c2 = urai[:4]
    promosi = urai[4] if len(urai) > 4 else 'Q'
    tujuan = nama_kotak(r2, c2)
    ide = []
    try:
        pulihkan_state(state_sebelum)
        bidak = papan[r1][c1]
        jenis = bidak.lower()
        nama = nama_bidak(jenis)
        target = papan[r2][c2]
        captured = target
        if jenis == 'p' and c1 != c2 and target == '.':
            captured = papan[r1][c2]
        nota_s = str(nota or '')

        if nota_s.endswith('#'):
            ide.append(tr("Checkmate! The game ends immediately",
                          "Skakmat! Permainan langsung berakhir"))
        elif nota_s.endswith('+'):
            ide.append(tr("Giving check to the enemy king",
                          "Memberi skak kepada raja lawan"))

        if captured != '.':
            ide.append(tr(f"Capturing {nama_bidak(captured.lower())} on {tujuan}",
                          f"Merebut {nama_bidak(captured.lower())} di {tujuan}"))

        if jenis == 'p' and r2 in (0, 7):
            nama_promosi = nama_bidak(promosi or 'q')
            ide.append(tr(f"Promoting the pawn to {nama_promosi}",
                          f"Promosi pion menjadi {nama_promosi}"))

        if jenis == 'k' and abs(c2 - c1) == 2:
            sisi = tr("kingside", "sayap raja") if c2 == 6 else tr("queenside", "sayap menteri")
            ide.append(tr(f"Castling {sisi}: king safe & rook active",
                          f"Rokade {sisi}: raja aman & benteng aktif"))

        pulihkan_state(state_sesudah)
        ancaman = []
        for r in range(8):
            for c in range(8):
                b = papan[r][c]
                if b == '.' or b.isupper() == putih:
                    continue
                if b.lower() == 'k':
                    continue
                if gerak_dasar_valid(r2, c2, r, c, putih):
                    ancaman.append((nilai_bidak(b), nama_bidak(b.lower()),
                                    nama_kotak(r, c)))
        ancaman.sort(reverse=True)
        if ancaman:
            if len(ancaman) >= 2 and ancaman[1][0] >= 300:
                ide.append(tr(f"Fork: attacking {ancaman[0][1]} & {ancaman[1][1]}",
                              f"Garpu: menyerang {ancaman[0][1]} & {ancaman[1][1]}"))
            elif ancaman[0][0] >= 300:
                ide.append(tr(f"Threatening {ancaman[0][1]} on {ancaman[0][2]}",
                              f"Mengancam {ancaman[0][1]} di {ancaman[0][2]}"))
            elif len(ide) < 2:
                ide.append(tr(f"Pressuring {ancaman[0][1]} on {ancaman[0][2]}",
                              f"Menekan {ancaman[0][1]} di {ancaman[0][2]}"))

        if jenis in ('n', 'b') and ((putih and r1 == 7) or (not putih and r1 == 0)) and captured == '.':
            ide.append(tr(f"Developing {nama.lower()} to {tujuan}",
                          f"Mengembangkan {nama.lower()} ke {tujuan}"))
        elif (r2, c2) in ((3, 3), (3, 4), (4, 3), (4, 4)) and jenis != 'k':
            if not ide:
                ide.append(tr(f"Controlling the center from {tujuan}",
                              f"Menguasai pusat dari {tujuan}"))
        elif jenis == 'r' and captured == '.' and len(ide) < 2:
            ide.append(tr(f"Activating the rook to {tujuan}",
                          f"Mengaktifkan benteng ke {tujuan}"))
        elif jenis == 'q' and captured == '.' and len(ide) < 2:
            ide.append(tr(f"Activating the queen to {tujuan}",
                          f"Mengaktifkan menteri ke {tujuan}"))
        elif jenis == 'k' and abs(c2 - c1) != 2 and not ide:
            ide.append(tr(f"Safeguarding the king on {tujuan}",
                          f"Mengamankan raja ke {tujuan}"))
        elif jenis == 'p' and c2 in (3, 4) and captured == '.' and not ide:
            ide.append(tr(f"Supporting center control with the pawn on {tujuan}",
                          f"Mendukung kontrol pusat dengan pion {tujuan}"))

        if not ide:
            if jenis == 'p':
                ide.append(tr(f"Pushing the pawn to {tujuan} to improve the position",
                          f"Mendorong pion ke {tujuan} untuk memperbaiki posisi"))
            else:
                ide.append(tr(f"Improving the {nama.lower()} on {tujuan}",
                          f"Memperbaiki posisi {nama.lower()} ke {tujuan}"))
    finally:
        pulihkan_state(cadangan)
    return "; ".join(ide[:2])

def _rencana_setelah(state_sesudah, putih):
    cadangan = simpan_state()
    try:
        pulihkan_state(state_sesudah)
        belum_berkembang = 0
        raja_di_awal = False
        for r in range(8):
            for c in range(8):
                b = papan[r][c]
                if b == '.':
                    continue
                milik = b.isupper() == putih
                if not milik:
                    continue
                jenis = b.lower()
                if jenis in ('n', 'b') and ((putih and r == 7) or (not putih and r == 0)):
                    belum_berkembang += 1
                if jenis == 'k':
                    if (putih and r == 7 and c == 4) or (not putih and r == 0 and c == 4):
                        raja_di_awal = True
        material = _material_putih()
        selisih = material if putih else -material
        rencana = []
        if belum_berkembang > 0:
            rencana.append(tr("develop minor pieces", "kembangkan bidak ringan"))
        if raja_di_awal:
            rencana.append(tr("safeguard the king", "amankan raja"))
        if selisih >= 200:
            rencana.append(tr("trade pieces & simplify", "tukar bidak & sederhanakan"))
        elif selisih <= -200:
            rencana.append(tr("create tactical complications", "ciptakan komplikasi taktis"))
        if not rencana:
            rencana.append(tr("seize the center & improve coordination", "rebut pusat & perbaiki koordinasi"))
        return ", ".join(rencana[:2])
    finally:
        pulihkan_state(cadangan)

def _rating_dari_skor_langkah(param, i, snap, info, urai, putih, played,
                              terbaik, skor_terbaik, skor_dimainkan,
                              skor_kedua, selisih_kedua, nama_buka):
    t_excellent = float(param.get('t_excellent', 2.0))
    t_good = float(param.get('t_good', 5.0))
    t_inaccuracy = float(param.get('t_inaccuracy', 10.0))
    t_mistake = float(param.get('t_mistake', 20.0))
    kerugian = max(0, skor_terbaik - skor_dimainkan)
    wp_terbaik = _peluang_menang(skor_terbaik)
    wp_dimainkan = _peluang_menang(skor_dimainkan)
    wp_kedua = (_peluang_menang(skor_kedua)
                if skor_kedua > -MATE_SKOR + 1 else 0.0)
    selisih_wp = max(0.0, wp_terbaik - wp_kedua)
    loss_wp = max(0.0, wp_terbaik - wp_dimainkan)
    akurasi_langkah = _akurasi_langkah(wp_terbaik, wp_dimainkan, param)
    if kerugian <= 12:
        kode = 'best'
    elif loss_wp <= t_excellent:
        kode = 'excellent'
    elif loss_wp <= t_good:
        kode = 'good'
    elif loss_wp <= t_inaccuracy:
        kode = 'inaccuracy'
    elif loss_wp <= t_mistake:
        kode = 'mistake'
    else:
        kode = 'blunder'

    if (nama_buka and i < 18 and kerugian <= 80
            and kode not in ('blunder', 'mistake')):
        kode = 'book'

    mate_dimainkan = skor_dimainkan >= MATE_SKOR - 20
    mate_paksa = skor_dimainkan >= MATE_SKOR - 1000
    mate_akhir = (mate_paksa
                  or skor_dimainkan <= -(MATE_SKOR - 1000))

    if (kode == 'best' and not mate_dimainkan
            and selisih_wp >= 15.0 and selisih_kedua >= 100):
        kode = 'great'

    korban = 0
    if (kode in ('best', 'great') and not mate_dimainkan
            and kerugian <= 12
            and (mate_paksa
                 or (skor_terbaik >= -20 and skor_terbaik < 800
                     and skor_kedua < 800
                     and wp_terbaik < 97.0
                     and selisih_wp >= 5.0
                     and selisih_kedua >= 40))):
        korban = _deteksi_pengorbanan(urai, putih, snap['state'],
                                       skor_terbaik)
        if korban >= 150:
            kode = 'brilliant'

    best_nota = notasi_langkah_papan(
        terbaik[0], terbaik[1], terbaik[2], terbaik[3],
        urai[4] if terbaik == played and len(urai) > 4 else 'Q')
    dimainkan_nota = str(info.get('nota') or '')
    if kode == 'book':
        penjelasan = tr(f"Sound opening move ({nama_buka}).",
                        f"Langkah pembukaan yang sehat ({nama_buka}).")
    elif kode == 'brilliant':
        penjelasan = tr(
            f"Brilliant sacrifice! About {korban / 100:.1f} points of material "
            "were given up, but the position stays winning.",
            f"Pengorbanan brilian! Material ±{korban / 100:.1f} "
            "poin dikorbankan tetapi posisi tetap unggul.")
    elif kode == 'great':
        penjelasan = tr("Strong move, the only one that keeps the advantage.",
                        "Langkah kuat, satu-satunya yang menjaga keunggulan.")
    elif kode == 'best':
        penjelasan = (tr("Checkmate! The best move and an immediate win.",
                         "Skakmat! Langkah terbaik dan langsung menang.")
                      if mate_dimainkan else
                      tr("The best move in this position.",
                         "Langkah terbaik di posisi ini."))
    elif kode == 'excellent':
        penjelasan = tr("Very accurate, almost perfect.",
                        "Sangat akurat, hampir sempurna.")
    elif kode == 'good':
        penjelasan = tr("A safe and sensible move.",
                        "Langkah aman dan masuk akal.")
    elif kode == 'inaccuracy':
        penjelasan = tr(
            f"Inaccuracy (gave up about {kerugian / 100:.1f} points); "
            f"{best_nota} was better.",
            f"Kurang akurat (melepas ±{kerugian / 100:.1f} poin); "
            f"{best_nota} lebih baik.")
    elif kode == 'mistake':
        penjelasan = tr(
            f"Mistake (gave up about {kerugian / 100:.1f} points); "
            f"{best_nota} was better.",
            f"Melepas keunggulan ±{kerugian / 100:.1f} poin; "
            f"sebaiknya {best_nota}.")
    else:
        if skor_dimainkan <= -(MATE_SKOR - 1000):
            penjelasan = tr("Blunder! Allowing the opponent to deliver checkmate.",
                            "Blunder! Membiarkan lawan mendapat skakmat.")
        else:
            penjelasan = tr(
                f"Blunder! Lost about {kerugian / 100:.1f} points; "
                f"{best_nota} was better.",
                f"Blunder! Kehilangan ±{kerugian / 100:.1f} poin; "
                f"sebaiknya {best_nota}.")

    ide = _ide_langkah(snap['state'], info['state'], urai, putih,
                       dimainkan_nota)
    rencana = _rencana_setelah(info['state'], putih)
    eval_sebelum = _eval_putih_dari_skor(skor_terbaik, putih)
    eval_sesudah = _eval_putih_dari_skor(skor_dimainkan, putih)
    return {
        'kode': kode,
        'oleh': info['oleh'],
        'loss': kerugian,
        'loss_wp': loss_wp,
        'akurasi': akurasi_langkah,
        'eval_putih': eval_sesudah,
        'eval_sebelum': eval_sebelum,
        'mate': mate_akhir,
        'best': best_nota,
        'dimainkan': dimainkan_nota,
        'terbaik': tuple(int(x) for x in terbaik[:4]),
        'dimainkan_urai': tuple(int(x) for x in played[:4]),
        'penjelasan': penjelasan,
        'ide': ide,
        'rencana': rencana,
        'pembukaan': nama_buka,
        'skor_terbaik': skor_terbaik,
        'skor_dimainkan': skor_dimainkan,
        'skor_kedua': skor_kedua,
        'selisih_kedua': selisih_kedua,
        'selisih_wp': selisih_wp,
        'wp_kedua': wp_kedua,
        'korban': korban,
    }

def _analisis_riwayat_python(snapshots, param=None, progress=None):
    ratings = []
    cadangan = simpan_state()
    uci_sejauh = []
    if param is None:
        param = ml_mod.parameter_ulasan()
    n_moves = max(1, len(snapshots) - 1)

    total_budget = min(4.2, max(0.68, n_moves * 0.032))
    per_time = max(0.009, min(0.070, total_budget / n_moves))
    per_nodes = 14000
    tt = {}
    try:
        for i in range(len(snapshots) - 1):
            snap = snapshots[i]
            info = snapshots[i + 1]
            urai = info['urai']
            if not urai:
                break
            putih = (info['oleh'] == 'putih')
            played = tuple(int(x) for x in urai[:4])
            uci_sejauh.append(_uci_dari_urai(urai))
            nama_buka = None
            if len(uci_sejauh) <= 24:
                nama_buka = opening_mod.nama_pembukaan(uci_sejauh)
                if nama_buka is None:
                    nama_buka = opening_mod.prefix_pembukaan(uci_sejauh)

            eng = review_engine_mod.buat_mesin(snap['state'], putih, tt=tt)
            legal_rc = eng.langkah_sah_rc()
            promo_played = str(urai[4] if len(urai) > 4 else 'Q').upper()
            played_mv = None
            for rc, mv in legal_rc:
                if rc[:4] != played:
                    continue
                if (mv >> 12):
                    if rc[4].upper() == promo_played:
                        played_mv = mv
                        break
                else:
                    played_mv = mv
                    break
            if played_mv is None:
                for rc, mv in legal_rc:
                    if rc[:4] == played:
                        played_mv = mv
                        break
            if played_mv is None:
                break

            hasil = eng.cari_posisi(
                played_mv, batas_waktu=per_time, batas_node=per_nodes)
            if not hasil:
                break
            best_mv = hasil['terbaik']
            bf, bt, _bp = review_engine_mod.urai_langkah(best_mv)
            best4 = (bf >> 3, bf & 7, bt >> 3, bt & 7)

            pulihkan_state(snap['state'])
            ratings.append(_rating_dari_skor_langkah(
                param, i, snap, info, urai, putih, played,
                best4, hasil['skor_terbaik'], hasil['skor_dimainkan'],
                hasil['skor_kedua'], hasil['selisih_kedua'], nama_buka))
            if ratings:
                try:
                    ratings[-1]['best_line'] = ratings[-1].get('best', '')
                    ratings[-1]['kedalaman'] = hasil.get('kedalaman', 1)
                except Exception:
                    pass
            if progress is not None:
                try:
                    progress(i + 1, max(1, len(snapshots) - 1))
                except Exception:
                    pass
            if len(tt) > 80000:
                tt.clear()
    finally:
        pulihkan_state(cadangan)
    return ratings

def analisis_riwayat(snapshots, progress=None):
    param = ml_mod.parameter_ulasan()
    return _analisis_riwayat_python(snapshots, param, progress=progress)

def _akurasi_ulasan(ratings, oleh):
    data = [r for r in ratings if r['oleh'] == oleh]
    if not data:
        return None
    param = ml_mod.parameter_ulasan()
    total = 0.0
    for r in data:
        akurasi = r.get('akurasi')
        if akurasi is None:
            loss_wp = max(0.0, min(100.0, float(r.get('loss_wp', 0.0) or 0.0)))
            akurasi = _akurasi_langkah(100.0, 100.0 - loss_wp, param)
        total += max(0.0, min(100.0, float(akurasi)))
    nilai = total / len(data)
    return max(1, min(100, round(nilai)))

def _ringkasan_ulasan(ratings, oleh):
    hasil = {'blunder': 0, 'mistake': 0, 'inaccuracy': 0}
    for r in ratings:
        if r['oleh'] == oleh and r['kode'] in hasil:
            hasil[r['kode']] += 1
    return hasil

peluang_menang = _peluang_menang
akurasi_langkah = _akurasi_langkah
eval_putih_dari_skor = _eval_putih_dari_skor
deteksi_pengorbanan = _deteksi_pengorbanan
ide_langkah = _ide_langkah
rencana_setelah = _rencana_setelah
rating_dari_skor_langkah = _rating_dari_skor_langkah
akurasi_ulasan = _akurasi_ulasan
ringkasan_ulasan = _ringkasan_ulasan

WINPCT_SIGMOID = _WINPCT_SIGMOID
