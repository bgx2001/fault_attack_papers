#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sigcorrect_s1_mb.py — 多比特版 s1 故障校正器

与 sigcorrect_s1.py 的区别:
  老版: 盲搜全 1024 系数 x 3 比特 x 2 方向 (~6144 次验签), 仅支持单比特单系数。
  本版: 利用 victim S1FLIP 日志的 (off, mask, shift) 精确定位受损字 ->
        受损系数集合 + 每系数的翻转比特模式全部已知, 候选空间 <= 5^k (k<=3),
        一次验签判别。多比特/多系数天然支持。

数学 (真值约定与 sigcorrect_s1 selftest 一致):
  z_obs = z_true + sum_k dv_k * (c * x^{j_k})   (负循环 mul_x_pow, 每受损系数一项)
  修正 z 后重打包, 标准验签为预言机; 命中即恢复 (系数位置, 真值 v)。

真值约定: s1 packed 3bit, stored = 2 - v, v in {-2..2}; 翻转 stored ^= f。
"""
import argparse, itertools, sys, time
from pathlib import Path
from dilithium_py.ml_dsa.ml_dsa import ML_DSA
from dilithium_py.ml_dsa.default_parameters import DEFAULT_PARAMETERS

d = ML_DSA(DEFAULT_PARAMETERS["ML_DSA_44"])
N, L, Q = 256, 4, 8380417
S1_LEN = 384          # s1 打包字节数 (1024 系数 x 3bit)


def mul_x_pow(cc, j):
    """乘以 x^j (负循环, Z[x]/(x^n+1)): (c*x^j)[k] = c[(k-j) mod n] * (+1 if k>=j else -1)。
    s1 系数 j 变化 dv 时 z_obs = z_true + dv*(c*x^j) —— sigcorrect_s1 selftest 的真值约定。
    注意: 等于 -rot_r(n-j), 不是 rot_r(j) (初版 bug)。"""
    n = len(cc)
    out = [0] * n
    for i, v in enumerate(cc):
        k = i + j
        if k >= n:
            out[k - n] -= v
        else:
            out[k] += v
    return out


def flatten(v):
    return [p for row in v.rows() for p in row]


def mask_to_coeffs(off, mask, shift):
    """S1FLIP 的 (off, mask, shift) -> {coeff_abs_idx: flip_pattern_3bit}"""
    s1_abs = (off + shift) % S1_LEN
    aff = {}
    for b in range(32):
        if not (mask >> b) & 1:
            continue
        lane, bit = b // 8, b % 8
        abs_byte = (s1_abs + lane) % S1_LEN
        bitpos = abs_byte * 8 + bit
        ci, bic = bitpos // 3, bitpos % 3
        aff[ci] = aff.get(ci, 0) | (1 << bic)
    return aff


def dv_options(flip3):
    """给定系数 3bit 翻转模式, 枚举候选: 返回 [(dv, bits)]，
    bits = 被翻转比特的真值元组 (按 flip3 置位比特位置从小到大)。
    dv = stored - (stored^flip3); dv 唯一决定被翻比特的值 (±2^b 和的唯一性)，
    未被翻的比特不可知 —— 与 Islam'22 一致: 每次翻转恢复 popcount(flip3) 个比特。"""
    seen, res = set(), []
    for v in range(-2, 3):
        st = 2 - v
        st2 = st ^ flip3
        dv = st - st2
        if dv == 0 or dv in seen:
            continue
        seen.add(dv)
        bits = tuple((st >> b) & 1 for b in range(3) if (flip3 >> b) & 1)
        res.append((dv, bits))
    return res


def correct_multibit(pk, msg, sig, off, mask, shift, aff=None):
    """返回 (hits, n_try, secs); hits = [( (idx,...), (bits,...), (dv,...) )]
    aff 可直接给定 {coeff: flip3} (如从故障钥 diff 得到, 绝对坐标);
    否则由 (off, mask, shift) 推算。"""
    if aff is None:
        aff = mask_to_coeffs(off, mask, shift)
    if not aff:
        return [], 0, 0.0
    idxs = sorted(aff.keys())
    opts = [dv_options(aff[i]) for i in idxs]
    ct, z, h = d._unpack_sig(sig)
    cc = d.R.sample_in_ball(ct, d.tau).coeffs
    polys = flatten(z)
    orig = [list(p.coeffs) for p in polys]
    rots = {}
    for i in idxs:
        j = i % N
        if j not in rots:
            rots[j] = mul_x_pow(cc, j)
    hits, n_try = [], 0
    t0 = time.time()
    for combo in itertools.product(*opts):
        dvs = [c[0] for c in combo]
        # 施加修正: z_true = z_obs - sum dv*(c*x^j)
        touched = set()
        for i, dv in zip(idxs, dvs):
            p, j = i // N, i % N
            rot = rots[j]
            po = polys[p].coeffs
            orow = orig[p]
            polys[p].coeffs = [(o - dv * rv) % Q for o, rv in zip(orow, rot)] \
                if p not in touched else [(o - dv * rv) % Q for o, rv in zip(po, rot)]
            touched.add(p)
        n_try += 1
        ok = False
        try:
            sig2 = d._pack_sig(ct, z, h)
            ok = d.verify(pk, msg, sig2)
        except Exception:
            pass
        for p in touched:
            polys[p].coeffs = orig[p]
        if ok:
            hits.append((tuple(idxs), tuple(c[1] for c in combo), tuple(dvs)))
    return hits, n_try, time.time() - t0


def sk_s1_coeffs(sk):
    _, _, _, s1, _, _ = d._unpack_sk(bytes(sk))
    return [list(p.coeffs) for p in flatten(s1)]


def truth_stored_at(skc, idx):
    return 2 - skc[idx // N][idx % N]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pk", required=True)
    ap.add_argument("--sk", help="master 私钥 (真值比对)")
    ap.add_argument("--msg", default="Rowhammer-PQC fault injection demo message")
    ap.add_argument("--sig", required=True)
    ap.add_argument("--off", type=int, required=True)
    ap.add_argument("--mask", required=True, help="如 0x000000d4")
    ap.add_argument("--shift", type=int, required=True)
    a = ap.parse_args()
    pk = Path(a.pk).read_bytes()
    sig = Path(a.sig).read_bytes()
    msg = a.msg.encode()
    mask = int(a.mask, 16)
    aff = mask_to_coeffs(a.off, mask, a.shift)
    print(f"[mb] 受损系数 {sorted(aff.keys())} 翻转模式 "
          f"{ {i: bin(aff[i]) for i in sorted(aff) } }")
    hits, n_try, dt = correct_multibit(pk, msg, sig, a.off, mask, a.shift)
    print(f"[mb] {n_try} 候选 {dt:.1f}s -> {len(hits)} 命中")
    skc = sk_s1_coeffs(Path(a.sk).read_bytes()) if a.sk else None
    for idxs, bits_l, dvs in hits:
        for i, bits, dv in zip(idxs, bits_l, dvs):
            f = aff[i]
            bpos = [b for b in range(3) if (f >> b) & 1]
            line = (f"  poly{i//N} coeff{i%N}: dv={dv:+d} 恢复 stored 比特 "
                    f"{dict(zip(bpos, bits))}")
            if skc:
                tst = truth_stored_at(skc, i)
                tb = tuple((tst >> b) & 1 for b in bpos)
                line += f"  真值比特={tb} {'MATCH' if tb == bits else 'MISMATCH'}"
            print(line)


if __name__ == "__main__":
    main()
