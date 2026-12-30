import time

from .review_tables import (
    P, N, B, R, Q, K, MATE_SKOR, INF, _CHAR_KE_BIDAK, _HURUF_KE_BIDAK, _PST_W, _PST_B,
    _PST_W_K_MG, _PST_B_K_MG, _VAL_W, _VAL_B, PAWN_ATTACKS_W, PAWN_ATTACKS_B,
    PAWN_ATTACKERS_W, PAWN_ATTACKERS_B, KNIGHT_MOVES, KING_MOVES, BISHOP_RAYS,
    ROOK_RAYS, FILE_MASK, ADJ_FILE_MASK, PASSED_MASK_W, PASSED_MASK_B, CASTLE_CLEAR,
    _Z_PIECE, _Z_SIDE, _Z_CASTLE, _Z_EP, _VALUE_BY_TYPE,
)

def _sq_dari_rc(r, c):
    return r * 8 + c

def kode_langkah(frm, to, promo=0):
    return frm | (to << 6) | (promo << 12)

def urai_langkah(mv):
    return mv & 63, (mv >> 6) & 63, mv >> 12

def papan_dari_state(state):
    grid = state['grid']
    board = [0] * 64
    for r in range(8):
        row = grid[r]
        for c in range(8):
            board[r * 8 + c] = _CHAR_KE_BIDAK.get(row[c], 0)
    hak = 0
    if not state.get('rPG', False):
        hak |= 3
    if not state.get('rHG', False):
        hak |= 12

    if not state.get('bPKG', False) and not state.get('rPG', False):
        hak |= 2
    if not state.get('bPKnG', False) and not state.get('rPG', False):
        hak |= 1
    if not state.get('bHKG', False) and not state.get('rHG', False):
        hak |= 8
    if not state.get('bHKnG', False) and not state.get('rHG', False):
        hak |= 4
    ep_r = state.get('epR', -1)
    ep_c = state.get('epC', -1)
    ep = ep_r * 8 + ep_c if (0 <= ep_r < 8 and 0 <= ep_c < 8) else -1
    return board, hak, ep

class MesinUlasan:
    def __init__(self, board, putih, hak_rokade=15, ep=-1, tt=None):
        self.board = list(board)
        self.putih = bool(putih)
        self.hak_rokade = hak_rokade & 15
        self.ep = ep
        self.kings = [-1, -1]
        key = 0
        for sq, pc in enumerate(self.board):
            if pc:
                key ^= _Z_PIECE[pc + 6][sq]
                if pc == K:
                    self.kings[0] = sq
                elif pc == -K:
                    self.kings[1] = sq
        key ^= _Z_CASTLE[self.hak_rokade]
        if self.ep >= 0:
            key ^= _Z_EP[self.ep]
        if not self.putih:
            key ^= _Z_SIDE
        self.key = key
        self.undo = []
        self.tt = tt if tt is not None else {}
        self.history = [0] * (1 << 15)
        self.killers = [[0, 0] for _ in range(96)]
        self.nodes = 0
        self.deadline = None
        self.node_limit = 10**9
        self.aborted = False
        self.qdepth = 4

    def _serang(self, sq, oleh_putih):
        board = self.board
        if oleh_putih:
            for src in PAWN_ATTACKERS_W[sq]:
                if board[src] == P:
                    return True
            kuda, raja = N, K
            diag1, diag2 = B, Q
            orto1, orto2 = R, Q
        else:
            for src in PAWN_ATTACKERS_B[sq]:
                if board[src] == -P:
                    return True
            kuda, raja = -N, -K
            diag1, diag2 = -B, -Q
            orto1, orto2 = -R, -Q
        for s in KNIGHT_MOVES[sq]:
            if board[s] == kuda:
                return True
        for s in KING_MOVES[sq]:
            if board[s] == raja:
                return True
        for ray in BISHOP_RAYS[sq]:
            for s in ray:
                pc = board[s]
                if pc:
                    if pc == diag1 or pc == diag2:
                        return True
                    break
        for ray in ROOK_RAYS[sq]:
            for s in ray:
                pc = board[s]
                if pc:
                    if pc == orto1 or pc == orto2:
                        return True
                    break
        return False

    def _skak(self):
        idx = 0 if self.putih else 1
        return self._serang(self.kings[idx], not self.putih)

    def _langkah_pseudo(self, hanya_tangkapan=False):
        board = self.board
        putih = self.putih
        hasil = []
        append = hasil.append

        for sq in range(64):
            pc = board[sq]
            if pc == 0 or (pc > 0) != putih:
                continue
            t = pc if pc > 0 else -pc
            if t == P:
                arah = -8 if putih else 8
                r = sq >> 3
                r2 = r + (-1 if putih else 1)
                if 0 <= r2 < 8:
                    to1 = sq + arah
                    if board[to1] == 0:
                        if r2 == (0 if putih else 7):
                            for pr in (Q, R, B, N):
                                append(sq | (to1 << 6) | (pr << 12))
                        elif not hanya_tangkapan:
                            append(sq | (to1 << 6))
                            if (r == 6 if putih else r == 1):
                                to2 = sq + 2 * arah
                                if board[to2] == 0:
                                    append(sq | (to2 << 6))
                    for to in (PAWN_ATTACKS_W[sq] if putih else PAWN_ATTACKS_B[sq]):
                        target = board[to]
                        if target != 0 and (target > 0) != putih:
                            if r2 == (0 if putih else 7):
                                for pr in (Q, R, B, N):
                                    append(sq | (to << 6) | (pr << 12))
                            else:
                                append(sq | (to << 6))
                        elif target == 0 and to == self.ep:
                            append(sq | (to << 6))
            elif t == N:
                for to in KNIGHT_MOVES[sq]:
                    target = board[to]
                    if target == 0:
                        if not hanya_tangkapan:
                            append(sq | (to << 6))
                    elif (target > 0) != putih:
                        append(sq | (to << 6))
            elif t == K:
                for to in KING_MOVES[sq]:
                    target = board[to]
                    if target == 0:
                        if not hanya_tangkapan:
                            append(sq | (to << 6))
                    elif (target > 0) != putih:
                        append(sq | (to << 6))
                if not hanya_tangkapan:
                    if putih:
                        if sq == 60:
                            if (self.hak_rokade & 1) and board[63] == R and board[61] == 0 and board[62] == 0:
                                if not self._serang(60, False) and not self._serang(61, False):
                                    append(sq | (62 << 6))
                            if (self.hak_rokade & 2) and board[56] == R and board[59] == 0 and board[58] == 0 and board[57] == 0:
                                if not self._serang(60, False) and not self._serang(59, False):
                                    append(sq | (58 << 6))
                    else:
                        if sq == 4:
                            if (self.hak_rokade & 4) and board[7] == -R and board[5] == 0 and board[6] == 0:
                                if not self._serang(4, True) and not self._serang(5, True):
                                    append(sq | (6 << 6))
                            if (self.hak_rokade & 8) and board[0] == -R and board[3] == 0 and board[2] == 0 and board[1] == 0:
                                if not self._serang(4, True) and not self._serang(3, True):
                                    append(sq | (2 << 6))
            else:
                if t == B:
                    rays = BISHOP_RAYS[sq]
                elif t == R:
                    rays = ROOK_RAYS[sq]
                else:
                    rays = BISHOP_RAYS[sq] + ROOK_RAYS[sq]
                for ray in rays:
                    for to in ray:
                        target = board[to]
                        if target == 0:
                            if not hanya_tangkapan:
                                append(sq | (to << 6))
                        else:
                            if (target > 0) != putih:
                                append(sq | (to << 6))
                            break
        return hasil

    def _make(self, mv):
        board = self.board
        frm = mv & 63
        to = (mv >> 6) & 63
        promo = mv >> 12
        pc = board[frm]
        putih = pc > 0
        captured = board[to]
        cap_sq = to if captured else -1

        if abs(pc) == P and (to & 7) != (frm & 7) and captured == 0:
            cap_sq = (frm & ~7) | (to & 7)
            captured = board[cap_sq]

        self.undo.append((mv, pc, captured, cap_sq, self.hak_rokade,
                          self.ep, self.key))

        key = self.key
        if captured:
            key ^= _Z_PIECE[captured + 6][cap_sq]
            board[cap_sq] = 0

        key ^= _Z_PIECE[pc + 6][frm]
        board[frm] = 0

        if abs(pc) == K and abs(to - frm) == 2:
            if to > frm:
                rf, rt = frm + 3, frm + 1
            else:
                rf, rt = frm - 4, frm - 1
            rook = board[rf]
            key ^= _Z_PIECE[rook + 6][rf] ^ _Z_PIECE[rook + 6][rt]
            board[rf] = 0
            board[rt] = rook

        if promo:
            new_pc = promo if putih else -promo
        else:
            new_pc = pc
        board[to] = new_pc
        key ^= _Z_PIECE[new_pc + 6][to]
        if abs(pc) == K:
            self.kings[0 if putih else 1] = to

        hak_baru = self.hak_rokade & CASTLE_CLEAR[frm] & CASTLE_CLEAR[to]
        if hak_baru != self.hak_rokade:
            key ^= _Z_CASTLE[self.hak_rokade] ^ _Z_CASTLE[hak_baru]
            self.hak_rokade = hak_baru
        if self.ep >= 0:
            key ^= _Z_EP[self.ep]
            self.ep = -1
        if abs(pc) == P and abs(to - frm) == 16:
            ep_baru = (frm + to) >> 1
            self.ep = ep_baru
            key ^= _Z_EP[ep_baru]
        key ^= _Z_SIDE
        self.key = key
        self.putih = not self.putih

    def _unmake(self):
        mv, pc, captured, cap_sq, hak_lama, ep_lama, key_lama = self.undo.pop()
        board = self.board
        frm = mv & 63
        to = (mv >> 6) & 63
        promo = mv >> 12
        putih = pc > 0
        if abs(pc) == K and abs(to - frm) == 2:
            if to > frm:
                rf, rt = frm + 3, frm + 1
            else:
                rf, rt = frm - 4, frm - 1
            board[rf] = board[rt]
            board[rt] = 0
        board[to] = 0
        if cap_sq >= 0:
            board[cap_sq] = captured
        board[frm] = pc
        if abs(pc) == K:
            self.kings[0 if putih else 1] = frm
        self.hak_rokade = hak_lama
        self.ep = ep_lama
        self.key = key_lama
        self.putih = not self.putih

    def _langkah_sah(self, hanya_tangkapan=False):
        putih = self.putih
        pseudo = self._langkah_pseudo(hanya_tangkapan)
        if not pseudo:
            return []
        idx = 0 if putih else 1
        king = self.kings[idx]
        if not self._serang(king, not putih):
            pinned = 0
            board = self.board
            musuh = -1 if putih else 1
            b_musuh = musuh * B
            r_musuh = musuh * R
            q_musuh = musuh * Q
            for ray in BISHOP_RAYS[king]:
                blok = -1
                for sq in ray:
                    pc = board[sq]
                    if pc:
                        if blok < 0:
                            if (pc > 0) == putih:
                                blok = sq
                            else:
                                break
                        else:
                            if pc == b_musuh or pc == q_musuh:
                                pinned |= 1 << blok
                            break
            for ray in ROOK_RAYS[king]:
                blok = -1
                for sq in ray:
                    pc = board[sq]
                    if pc:
                        if blok < 0:
                            if (pc > 0) == putih:
                                blok = sq
                            else:
                                break
                        else:
                            if pc == r_musuh or pc == q_musuh:
                                pinned |= 1 << blok
                            break
            sah = []
            for mv in pseudo:
                frm = mv & 63
                pc = board[frm]
                if (pc == K or pc == -K or (pinned >> frm) & 1
                        or (pc == P or pc == -P) and self.ep >= 0
                        and ((mv >> 6) & 63) == self.ep):
                    self._make(mv)
                    if not self._serang(self.kings[idx], not putih):
                        sah.append(mv)
                    self._unmake()
                else:
                    sah.append(mv)
            return sah
        sah = []
        for mv in pseudo:
            self._make(mv)
            if not self._serang(self.kings[idx], not putih):
                sah.append(mv)
            self._unmake()
        return sah

    def evaluasi(self):
        board = self.board
        score = 0
        wp = bp = 0
        file_w = file_b = 0
        pawns_w = []
        pawns_b = []
        rooks_w = []
        rooks_b = []
        bishop_w = bishop_b = 0
        nonpawn = 0
        val_w = _VAL_W
        val_b = _VAL_B
        P_ = P
        N_ = N
        B_ = B
        R_ = R
        Q_ = Q
        K_ = K

        for sq in range(64):
            pc = board[sq]
            if pc > 0:
                if pc == K_:
                    continue
                score += val_w[pc][sq]
                if pc == P_:
                    wp |= 1 << sq
                    pawns_w.append(sq)
                    fb = 1 << (sq & 7)
                    if file_w & fb:
                        score -= 15
                    else:
                        file_w |= fb
                elif pc == N_:
                    nonpawn += 320
                elif pc == B_:
                    nonpawn += 330
                    bishop_w += 1
                elif pc == R_:
                    nonpawn += 500
                    rooks_w.append(sq)
                elif pc == Q_:
                    nonpawn += 900
            elif pc < 0:
                t = -pc
                if t == K_:
                    continue
                score -= val_b[t][sq]
                if t == P_:
                    bp |= 1 << sq
                    pawns_b.append(sq)
                    fb = 1 << (sq & 7)
                    if file_b & fb:
                        score += 15
                    else:
                        file_b |= fb
                elif t == N_:
                    nonpawn += 320
                elif t == B_:
                    nonpawn += 330
                    bishop_b += 1
                elif t == R_:
                    nonpawn += 500
                    rooks_b.append(sq)
                elif t == Q_:
                    nonpawn += 900

        kw = self.kings[0]
        kb = self.kings[1]
        if nonpawn <= 2400:
            if kw >= 0:
                score += _PST_W[K_][kw]
            if kb >= 0:
                score -= _PST_B[K_][kb]
        else:
            if kw >= 0:
                score += _PST_W_K_MG[kw]
            if kb >= 0:
                score -= _PST_B_K_MG[kb]

        if bishop_w >= 2:
            score += 30
        if bishop_b >= 2:
            score -= 30

        for sq in pawns_w:
            c = sq & 7
            if not (wp & ADJ_FILE_MASK[c]):
                score -= 20
            if not (bp & PASSED_MASK_W[sq]):
                score += (6 - (sq >> 3)) * 15
        for sq in pawns_b:
            c = sq & 7
            if not (bp & ADJ_FILE_MASK[c]):
                score += 20
            if not (wp & PASSED_MASK_B[sq]):
                score -= ((sq >> 3) - 1) * 15

        fm = FILE_MASK
        for sq in rooks_w:
            c = sq & 7
            if not (wp & fm[c]):
                score += 25 if not (bp & fm[c]) else 12
        for sq in rooks_b:
            c = sq & 7
            if not (bp & fm[c]):
                score -= 25 if not (wp & fm[c]) else 12

        if kw >= 0:
            rk = kw >> 3
            front = rk - 1
            if 0 <= front < 8:
                ck = kw & 7
                base = front * 8
                shield = 0
                if ck > 0 and board[base + ck - 1] == P_:
                    shield += 1
                if board[base + ck] == P_:
                    shield += 1
                if ck < 7 and board[base + ck + 1] == P_:
                    shield += 1
                if shield < 2:
                    score -= (2 - shield) * 20
        if kb >= 0:
            rk = kb >> 3
            front = rk + 1
            if 0 <= front < 8:
                ck = kb & 7
                base = front * 8
                shield = 0
                if ck > 0 and board[base + ck - 1] == -P_:
                    shield += 1
                if board[base + ck] == -P_:
                    shield += 1
                if ck < 7 and board[base + ck + 1] == -P_:
                    shield += 1
                if shield < 2:
                    score += (2 - shield) * 20

        return score

    def _eval_stm(self):
        ev = self.evaluasi()
        return ev if self.putih else -ev

    def _cek_waktu(self):
        self.nodes += 1
        if self.nodes >= self.node_limit:
            self.aborted = True
            return
        if self.deadline is not None and (self.nodes & 63) == 0:
            if time.perf_counter() >= self.deadline:
                self.aborted = True

    def _urutkan(self, moves, ply, tt_move=0):
        board = self.board
        killers = self.killers[ply] if ply < len(self.killers) else (0, 0)
        k1, k2 = killers[0], killers[1]
        history = self.history
        nilai = _VALUE_BY_TYPE
        skor = []
        for mv in moves:
            if mv == tt_move:
                s = 2_000_000
            else:
                frm = mv & 63
                to = (mv >> 6) & 63
                promo = mv >> 12
                target = board[to]
                if target:
                    s = 1_000_000 + nilai[abs(target)] * 10 - nilai[abs(board[frm])]
                elif promo:
                    s = 900_000 + promo * 100
                elif abs(board[frm]) == P and (to & 7) != (frm & 7):
                    s = 900_000 + 100
                elif mv == k1:
                    s = 800_000
                elif mv == k2:
                    s = 790_000
                else:
                    s = history[mv] if mv < len(history) else 0
            skor.append((s, mv))
        skor.sort(key=lambda x: x[0], reverse=True)
        return [mv for _, mv in skor]

    def _quiescence(self, alpha, beta, ply, sisa):
        self._cek_waktu()
        if self.aborted:
            return alpha
        if self._skak():
            moves = self._langkah_sah(False)
            if not moves:
                return -MATE_SKOR + ply
            if sisa <= 0:
                return self._eval_stm()
            moves = self._urutkan(moves, ply)
            for mv in moves:
                self._make(mv)
                skor = -self._quiescence(-beta, -alpha, ply + 1, sisa - 1)
                self._unmake()
                if self.aborted:
                    return alpha
                if skor >= beta:
                    return beta
                if skor > alpha:
                    alpha = skor
            return alpha

        stand = self._eval_stm()
        if sisa <= 0:
            return stand
        if stand >= beta:
            return beta
        if stand > alpha:
            alpha = stand

        moves = self._langkah_sah(True)
        if not moves:
            return stand
        board = self.board
        nilai = _VALUE_BY_TYPE

        skor_moves = []
        for mv in moves:
            to = (mv >> 6) & 63
            frm = mv & 63
            target = board[to]
            gain = nilai[abs(target)] if target else 100
            skor_moves.append((gain * 16 - nilai[abs(board[frm])], mv, gain))
        skor_moves.sort(key=lambda x: x[0], reverse=True)
        for _, mv, gain in skor_moves:
            if stand + gain + 150 < alpha:
                continue
            self._make(mv)
            skor = -self._quiescence(-beta, -alpha, ply + 1, sisa - 1)
            self._unmake()
            if self.aborted:
                return alpha
            if skor >= beta:
                return beta
            if skor > alpha:
                alpha = skor
        return alpha

    def _negamax(self, depth, alpha, beta, ply):
        self._cek_waktu()
        if self.aborted:
            return alpha
        if depth <= 0:
            return self._quiescence(alpha, beta, ply, self.qdepth)

        key = self.key
        tt = self.tt
        entry = tt.get(key)
        alpha0 = alpha
        tt_move = 0
        if entry is not None:
            e_depth, e_flag, e_score, e_move = entry
            if e_depth >= depth:
                if e_flag == 0:
                    return e_score
                if e_flag == 1 and e_score >= beta:
                    return e_score
                if e_flag == 2 and e_score <= alpha:
                    return e_score
            tt_move = e_move

        moves = self._langkah_sah(False)
        if not moves:
            if self._skak():
                return -MATE_SKOR + ply
            return 0

        moves = self._urutkan(moves, ply, tt_move)
        best = -INF
        best_mv = 0
        index = 0
        for mv in moves:
            index += 1
            self._make(mv)

            reduksi = 0
            if (depth >= 3 and index > 4 and mv != tt_move
                    and (mv >> 12) == 0 and self.undo[-1][2] == 0):
                reduksi = 1
            new_depth = depth - 1 - reduksi
            if new_depth < 0:
                new_depth = 0
            if reduksi:
                skor = -self._negamax(new_depth, -beta, -alpha, ply + 1)
                if not self.aborted and skor > alpha:
                    skor = -self._negamax(depth - 1, -beta, -alpha, ply + 1)
            else:
                skor = -self._negamax(new_depth, -beta, -alpha, ply + 1)
            self._unmake()
            if self.aborted:
                return best if best > -INF else alpha
            if skor > best:
                best = skor
                best_mv = mv
            if skor >= beta:
                if ply < len(self.killers):
                    k = self.killers[ply]
                    if mv != k[0]:
                        k[1] = k[0]
                        k[0] = mv
                if mv < len(self.history):
                    self.history[mv] += depth * depth
                if abs(skor) < MATE_SKOR - 1000:
                    tt[key] = (depth, 1, skor, best_mv)
                return skor
            if skor > alpha:
                alpha = skor

        if abs(best) < MATE_SKOR - 1000 and best_mv:
            if best <= alpha0:
                flag = 2
            elif best >= beta:
                flag = 1
            else:
                flag = 0
            tt[key] = (depth, flag, best, best_mv)
        return best

    def langkah_sah_rc(self):
        hasil = []
        for mv in self._langkah_sah(False):
            frm, to, promo = urai_langkah(mv)
            pr = 'Q'
            if promo:
                for ch, val in _HURUF_KE_BIDAK.items():
                    if val == promo:
                        pr = ch
                        break
            hasil.append(((frm >> 3, frm & 7, to >> 3, to & 7, pr), mv))
        return hasil

    def cari_posisi(self, played_mv, batas_waktu=0.08, batas_node=30000,
                    maks_kedalaman=None, kandidat=5):
        self.nodes = 0
        self.aborted = False
        self.node_limit = max(500, int(batas_node))
        self.deadline = time.perf_counter() + max(0.005, float(batas_waktu))
        if self.killers:
            self.killers = [[0, 0] for _ in range(96)]
        self.history = [0] * (1 << 15)

        legal = self._langkah_sah(False)
        if not legal:
            return None
        if played_mv not in legal:
            pf, pt, pp = urai_langkah(played_mv)
            cocok = None
            for mv in legal:
                f, t, pr = urai_langkah(mv)
                if f != pf or t != pt:
                    continue
                if pr == pp or (pr == 0 and pp == Q) or pr != 0:
                    cocok = mv
                    break
            if cocok is None:
                return None
            played_mv = cocok

        n_legal = len(legal)
        if maks_kedalaman is None:
            if n_legal <= 8:
                maks_kedalaman = 5
            elif n_legal <= 16:
                maks_kedalaman = 4
            else:
                maks_kedalaman = 3

        self.qdepth = 3
        skor_ringan = {}
        for mv in legal:
            if self.aborted or (self.nodes >= batas_node):
                self.aborted = True
                break
            self._make(mv)
            nilai = -self._quiescence(-INF, INF, 1, 3)
            self._unmake()
            skor_ringan[mv] = nilai

        if self.aborted or not skor_ringan:
            for mv in legal:
                if mv in skor_ringan:
                    continue
                self._make(mv)
                nilai = -self._eval_stm()
                self._unmake()
                skor_ringan[mv] = nilai

        urut = sorted(legal, key=lambda m: skor_ringan.get(m, -INF), reverse=True)
        pilihan = urut[:max(2, int(kandidat))]
        if played_mv not in pilihan:
            pilihan.append(played_mv)

        skor = dict((mv, skor_ringan[mv]) for mv in pilihan)
        kedalaman_tercapai = 1
        self.qdepth = 4

        for depth in range(2, int(maks_kedalaman) + 1):
            if self.aborted or self.nodes >= batas_node:
                break
            baru = {}
            gagal = False
            for mv in pilihan:
                if self.nodes >= batas_node:
                    gagal = True
                    break
                self._make(mv)
                nilai = -self._negamax(depth - 1, -INF, INF, 1)
                self._unmake()
                if self.aborted:
                    gagal = True
                    break
                baru[mv] = nilai
            if gagal or len(baru) != len(pilihan):
                break

            skor = baru
            kedalaman_tercapai = depth

        for mv in pilihan:
            skor.setdefault(mv, skor_ringan.get(mv, 0))

        if played_mv not in skor:
            skor[played_mv] = skor_ringan.get(played_mv, 0)

        terbaik = max(skor, key=lambda m: skor[m])
        skor_terbaik = skor[terbaik]
        skor_dimainkan = skor[played_mv]
        if len(skor) > 1:
            nilai_urut = sorted(skor.values(), reverse=True)

            skor_kedua = nilai_urut[1]
            selisih_kedua = max(0, skor_terbaik - skor_kedua)
        else:
            skor_kedua = -MATE_SKOR
            selisih_kedua = 9999

        return {
            'terbaik': terbaik,
            'skor_terbaik': skor_terbaik,
            'skor_dimainkan': skor_dimainkan,
            'skor_kedua': skor_kedua,
            'selisih_kedua': selisih_kedua,
            'kedalaman': kedalaman_tercapai,
            'nodes': self.nodes,
        }

def buat_mesin(state, putih, tt=None):
    board, hak, ep = papan_dari_state(state)
    return MesinUlasan(board, putih, hak, ep, tt=tt)

__all__ = [
    'MesinUlasan', 'buat_mesin', 'papan_dari_state',
    'kode_langkah', 'urai_langkah', 'MATE_SKOR',
]
