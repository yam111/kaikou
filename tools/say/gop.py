# 每一個音有多像：該念的那個音 vs 換成別的音、或根本沒念，哪個比較像（CTC 前後加總）
import numpy as np
NEG = -1e30
def la(a, b): return np.logaddexp(a, b)
def fwd(z, y):
    """回傳每一格：前 i 個音剛好講完、停在那個音上(nb) / 停在空白上(bl)。大小 T+1 × N+1"""
    T, N = len(z), len(y); nb = np.full((T + 1, N + 1), NEG); bl = np.full((T + 1, N + 1), NEG); bl[0, 0] = 0
    same = np.array([False] + [y[i] == y[i - 1] for i in range(1, N)])
    for t in range(1, T + 1):
        bl[t] = la(nb[t - 1], bl[t - 1]) + z[t - 1, 0]
        frm = np.where(same, bl[t - 1, :-1], la(nb[t - 1, :-1], bl[t - 1, :-1])); nb[t, 1:] = la(nb[t - 1, 1:], frm) + z[t - 1, y]
    return nb, bl
def gop(z, y):
    """z：T×V 的 log 機率。回傳 (整句 log 機率, N×(V) 每個位置換成每個音的 log 機率；第 0 欄＝沒念這個音)"""
    y = np.asarray(y); T, V = z.shape; N = len(y); nb, bl = fwd(z, y); rb, rl = fwd(z[::-1], y[::-1]); rb, rl = rb[::-1, ::-1], rl[::-1, ::-1]      # rb[t,i]：從第 t 格開始，剩下第 i.. 個音
    S = np.full((N, V), NEG)
    for i in range(N):
        A = la(nb[:, i], bl[:, i]); B = la(rb[:, i + 1], rl[:, i + 1]); pv = y[i - 1] if i else -1; nx = y[i + 1] if i + 1 < N else -1
        F = np.full(V, NEG); tot = np.full(V, NEG)
        for t in range(1, T + 1):
            a = np.full(V, A[t - 1]); 
            if pv >= 0: a[pv] = bl[t - 1, i]
            F = la(F, a) + z[t - 1]
            b = np.full(V, B[t]); 
            if nx >= 0: b[nx] = rl[t, i + 1]
            tot = la(tot, F + b)
        S[i] = tot
        w = np.delete(y, i)
        if len(w): n2, b2 = fwd(z, w); S[i, 0] = la(n2[T, -1], b2[T, -1])
        else: S[i, 0] = z[:, 0].sum()
    return la(nb[T, N], bl[T, N]), S
def score(z, y, tau=1.0):
    L, S = gop(z, y); N = len(y); o = np.arange(N); me = S[o, y]; R = S.copy(); R[o, y] = NEG; m = R.max(1); oth = m + np.log(np.exp(R - m[:, None]).sum(1)); return (me - oth) / tau, S.argmax(1), L
