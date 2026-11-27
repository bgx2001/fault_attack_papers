"""Oliveira et al. 2024 (ePrint 2024/1373) t0 恢复攻击 —— Algorithm 6 实现。

子命令：
  cache   : 从签名文件流式构建不等式缓存（每条 hint 记 (j,i,low)，每签名记 c 的 39 个非零元）
  attack  : 迭代 LP（HiGHS）逐多项式恢复 t0[j]，支持真值回归监控
"""
import numpy as np
import sys
import os
import time
from scipy import sparse
from scipy.optimize import linprog
from t0_common import *

CACHE_NPZ = "t0_cache.npz"


# ================= 阶段 1：缓存构建 =================
def build_cache(sig_files, out_path=CACHE_NPZ, limit=None):
    rho, t1 = load_pk_t1("ml_dsa_pk.bin")
    A_ntt = expand_A_ntt(rho)
    t1_ntt = ntt_batch(t1)

    c_pos_all, c_sign_all = [], []
    h_j_all, h_i_all, h_low_all, h_sig_all = [], [], [], []
    B = 8192
    n_sig = 0
    t0_ = time.time()
    for path in sig_files:
        size = os.path.getsize(path)
        nsig = size // SIG_LEN
        for s in range(0, nsig, B):
            if limit is not None and n_sig >= limit:
                break
            nb = min(B, nsig - s)
            if limit is not None:
                nb = min(nb, limit - n_sig)
            raw = np.fromfile(path, np.uint8, nb * SIG_LEN, offset=s * SIG_LEN).reshape(nb, SIG_LEN)
            z = unpack_z_batch(raw[:, 32:2336])
            c_pos, c_sign, c_dense = sample_c_batch(raw[:, :32])
            w = compute_w_batch(z, c_dense, A_ntt, t1_ntt)
            low = lowbits_centered(w).astype(np.int32)
            h_parsed = unpack_h_batch(raw[:, 2336:2420])
            base = n_sig
            for b in range(nb):
                for j in range(K):
                    idx = h_parsed[b][j]
                    if len(idx) == 0:
                        continue
                    lv = low[b, j, idx]
                    nz = lv != 0
                    if not nz.any():
                        continue
                    h_j_all.append(np.full(nz.sum(), j, np.uint8))
                    h_i_all.append(idx[nz].astype(np.uint8))
                    h_low_all.append(lv[nz])
                    h_sig_all.append(np.full(nz.sum(), base + b, np.uint32))
            c_pos_all.append(c_pos.astype(np.uint8))
            c_sign_all.append(c_sign)
            n_sig += nb
            if n_sig % (B * 20) == 0:
                dt = time.time() - t0_
                print(f"  cached {n_sig} sigs ({n_sig/dt:.0f}/s), hints so far {sum(len(x) for x in h_low_all)}", flush=True)
        if limit is not None and n_sig >= limit:
            break

    np.savez_compressed(
        out_path,
        n_sig=np.array([n_sig]),
        c_pos=np.concatenate(c_pos_all),
        c_sign=np.concatenate(c_sign_all),
        h_j=np.concatenate(h_j_all),
        h_i=np.concatenate(h_i_all),
        h_low=np.concatenate(h_low_all),
        h_sig=np.concatenate(h_sig_all),
    )
    print(f"cache saved: {out_path}, {n_sig} sigs, {sum(len(x) for x in h_low_all)} hints")


# ================= 阶段 2：迭代 LP 攻击 =================
class PolyAttack:
    """单个 t0[j]（256 系数）的迭代 LP 恢复。"""

    def __init__(self, j, hints, c_pos, c_sign, true_t0=None):
        self.j = j
        # hints: (M,) 每条 (i, low, sig_idx)
        self.h_i, self.h_low, self.h_sig = hints
        self.c_pos = c_pos
        self.c_sign = c_sign
        self.true_t0 = true_t0
        self.rows_idx = []      # 已入 LP 的不等式（缓存下标）
        self.A_rows = []        # (indices, values)
        self.b_ub = []
        self.tilde = np.zeros(256)
        self.C = float(T0_HI)

    def _row(self, m):
        """不等式行：返回 (idx(39,), val(39,), kind, b)。"""
        i = int(self.h_i[m])
        low = int(self.h_low[m])
        sig = self.h_sig[m]
        p = self.c_pos[sig].astype(np.int64)
        sgn = self.c_sign[sig]
        idx = (i - p) % 256
        val = np.where(p <= i, -sgn, sgn).astype(np.int64)
        kind, b = bound_from_hint(low)
        return idx, val, kind, b

    def _dots(self, ms):
        """a·tilde 批量计算。"""
        i = self.h_i[ms].astype(np.int64)
        p = self.c_pos[self.h_sig[ms]].astype(np.int64)       # (M,39)
        sgn = self.c_sign[self.h_sig[ms]].astype(np.int64)
        idx = (i[:, None] - p) % 256
        val = np.where(p <= i[:, None], -sgn, sgn)
        return (self.tilde[idx] * val).sum(axis=1)

    def collect_useful(self, delta):
        """按 Prop 3 筛 δ 条有用不等式加入 LP。"""
        # 候选：未用过的
        M = len(self.h_low)
        mask = np.ones(M, bool)
        mask[self.rows_idx] = False
        cand = np.nonzero(mask)[0]
        added = 0
        CH = 1_000_000
        for s in range(0, len(cand), CH):
            ms = cand[s:s + CH]
            dots = self._dots(ms)
            lows = self.h_low[ms]
            # kind=+1 (a·x >= b): 有用 iff a·tilde - C*39 < b
            # kind=-1 (a·x <= b): 有用 iff a·tilde + C*39 > b
            b_pos = GAMMA2 + BETA + 1 - lows        # low>0 的 b
            b_neg = -(GAMMA2 + BETA + 1) - lows     # low<0 的 b
            useful = ((lows > 0) & (dots - self.C * TAU < b_pos)) | \
                     ((lows < 0) & (dots + self.C * TAU > b_neg))
            take = ms[useful][:delta - added]
            for m in take:
                idx, val, kind, b = self._row(int(m))
                if kind == 1:   # a·x >= b  ->  -a·x <= -b
                    self.A_rows.append((idx, -val))
                    self.b_ub.append(-b)
                else:           # a·x <= b
                    self.A_rows.append((idx, val))
                    self.b_ub.append(b)
                self.rows_idx.append(int(m))
            added += len(take)
            if added >= delta:
                break
        return added

    def _lp_matrix(self):
        n = len(self.b_ub)
        indptr = np.zeros(n + 1, np.int64)
        indices = np.zeros(n * TAU, np.int64)
        data = np.zeros(n * TAU, np.float64)
        for r, (idx, val) in enumerate(self.A_rows):
            indptr[r + 1] = indptr[r] + TAU
            indices[indptr[r]:indptr[r + 1]] = idx
            data[indptr[r]:indptr[r + 1]] = val
        A = sparse.csr_matrix((data, indices, indptr), shape=(n, 256))
        return A, np.array(self.b_ub, np.float64)

    def solve_guess(self):
        A, b = self._lp_matrix()
        res = linprog(np.zeros(256), A_ub=A, b_ub=b,
                      bounds=[(T0_LO, T0_HI)] * 256, method="highs")
        if res.status != 0:
            return None
        return res.x

    def diameter(self, sample=None):
        """逐坐标 min/max LP。sample=None 全量 256（512 次求解）；
        sample=k 则随机抽 k 个坐标估计（快）。返回 (C, center, width_vec)。"""
        A, b = self._lp_matrix()
        lo = np.zeros(256)
        hi = np.zeros(256)
        coords = np.arange(256)
        if sample:
            coords = np.random.default_rng(0).choice(256, sample, replace=False)
        c = np.zeros(256)
        for i in coords:
            c[i] = 1
            r1 = linprog(c, A_ub=A, b_ub=b, bounds=[(T0_LO, T0_HI)] * 256, method="highs")
            c[i] = -1
            r2 = linprog(c, A_ub=A, b_ub=b, bounds=[(T0_LO, T0_HI)] * 256, method="highs")
            c[i] = 0
            if r1.status != 0 or r2.status != 0:
                return None
            lo[i] = -r2.fun
            hi[i] = r1.fun
        w = hi - lo
        C = float(w.max() / 2)
        center = (hi + lo) / 2
        return C, center, w

    def true_err(self):
        if self.true_t0 is None:
            return None
        return int(np.abs(np.round(self.tilde) - self.true_t0[self.j]).max())


def run_attack(cache_path=CACHE_NPZ, delta=50000, max_iters=60, sk_path="ml_dsa_sk.bin",
               out_path="t0_recovered.npy"):
    d = np.load(cache_path)
    c_pos, c_sign = d["c_pos"], d["c_sign"]
    true_t0 = load_sk_t0(sk_path) if sk_path else None
    rec_all = np.zeros((K, 256), np.int64)

    for j in range(K):
        sel = np.nonzero(d["h_j"] == j)[0]
        hints = (d["h_i"][sel], d["h_low"][sel], d["h_sig"][sel])
        print(f"\n===== t0[{j}]：{len(sel)} 条候选不等式 =====", flush=True)
        atk = PolyAttack(j, hints, c_pos, c_sign, true_t0)
        prev = None
        for it in range(max_iters):
            t = time.time()
            added = atk.collect_useful(delta)
            x = atk.solve_guess()
            if x is None:
                print(f"  iter {it}: LP 不可行（数值异常，不应发生）", flush=True)
                break
            atk.tilde = x
            move = float(np.abs(atk.tilde - prev).max()) if prev is not None else 1e9
            prev = atk.tilde.copy()
            msg = f"  iter {it}: +{added} ineq (总 {len(atk.b_ub)}), move={move:.2f}, C={atk.C:.1f}"
            if true_t0 is not None:
                msg += f", 真值误差={atk.true_err()}"
            msg += f", {time.time()-t:.0f}s"
            print(msg, flush=True)
            # 步长停滞 -> 收缩 C 加紧筛选
            if move < 5.0:
                atk.C = max(atk.C / 4, 1.0)
            # 真值模式：精确命中即收工（最快路径，跳过昂贵的直径计算）
            if true_t0 is not None and atk.true_err() == 0:
                break
            if added == 0:
                break
            # 收敛判定：抽样直径（仅无真值模式）
            if true_t0 is None and (move < 1.0 or added < delta // 2):
                dm = atk.diameter(sample=16)
                if dm:
                    C_est, center, w = dm
                    print(f"    抽样直径: 最大宽度≈{w.max():.2f}", flush=True)
                    if w.max() < 1.0:
                        # 注意：抽样直径的 center 只有抽样坐标有值，
                        # 未抽样坐标为 0，绝不能直接覆盖 tilde；
                        # 改用全量直径取中心
                        dm_full = atk.diameter(sample=None)
                        if dm_full:
                            atk.C, atk.tilde, _ = dm_full
                        break
        # 收尾：真值模式下直接判定；否则做全量直径并取中心
        if true_t0 is not None:
            rec = np.round(atk.tilde).astype(np.int64)
            nbad = int((rec != true_t0[j]).sum())
            print(f"==> t0[{j}] 不符系数 {nbad}/256", flush=True)
            rec_all[j] = rec
        else:
            dm = atk.diameter(sample=None)
            if dm:
                atk.C, atk.tilde, w = dm
                print(f"    全量直径: C={atk.C:.3f}, max width={w.max():.3f}", flush=True)
            rec_all[j] = np.round(atk.tilde).astype(np.int64)
    np.save(out_path, rec_all)
    if true_t0 is not None:
        total_bad = int((rec_all != true_t0).sum())
        print(f"\n#### 总体：不符系数 {total_bad}/1024，{'完整恢复 t0 成功' if total_bad == 0 else '未完全恢复'} ####", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "cache":
        files = sys.argv[2].split(",")
        out = sys.argv[3] if len(sys.argv) > 3 else CACHE_NPZ
        limit = int(sys.argv[4]) if len(sys.argv) > 4 else None
        build_cache(files, out, limit)
    elif cmd == "attack":
        cache = sys.argv[2] if len(sys.argv) > 2 else CACHE_NPZ
        delta = int(sys.argv[3]) if len(sys.argv) > 3 else 50000
        run_attack(cache, delta=delta)
