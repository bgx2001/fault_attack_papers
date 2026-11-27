"""
ML-DSA-44 t0 恢复 —— 公共数学库（numpy 批量版）
依据 Oliveira et al. 2024 (ePrint 2024/1373) Proposition 2：
每条签名的每个 h[j][i]=1 位置给出 t0[j] 系数的一条线性不等式。
所有原语先用 dilithium_py 交叉验证后再投入使用。
"""
import numpy as np
from dilithium_py.ml_dsa import ML_DSA_44

# ---------- ML-DSA-44 参数 ----------
Q = 8380417
N = 256
K = 4
L = 4
D = 13
GAMMA1 = 1 << 17          # 131072
GAMMA2 = (Q - 1) // 88    # 95232
BETA = 78                 # tau * eta = 39 * 2
TAU = 39
OMEGA = 80
SIG_LEN = 2420
T0_LO, T0_HI = -4095, 4096   # t0 系数范围 (-2^12, 2^12]

# ---------- NTT（逐层取模，int64 安全；与 dilithium_py 逐系数验证）----------
_ZETAS = np.array(ML_DSA_44.R.ntt_zetas, dtype=np.int64)
_NTT_F = ML_DSA_44.R.ntt_f


def ntt_batch(a: np.ndarray) -> np.ndarray:
    """正向 NTT，输入 (...,256) int64（任意整数值，内部取模），输出同形状 bit-reversed NTT 域。"""
    coeffs = a.astype(np.int64) % Q
    k, l = 0, 128
    while l > 0:
        start = 0
        while start < 256:
            k += 1
            zeta = _ZETAS[k]
            lo = coeffs[..., start:start + l]
            hi = coeffs[..., start + l:start + 2 * l]
            t = (zeta * hi) % Q
            new_lo = lo + t
            new_hi = lo - t
            coeffs[..., start:start + l] = new_lo
            coeffs[..., start + l:start + 2 * l] = new_hi
            start += 2 * l
        l >>= 1
    return coeffs % Q


def intt_batch(a: np.ndarray) -> np.ndarray:
    """逆向 NTT，输入 bit-reversed NTT 域 (...,256)，输出标准序系数（mod Q）。"""
    coeffs = a.astype(np.int64) % Q
    l, k = 1, 256
    while l < 256:
        start = 0
        while start < 256:
            k -= 1
            zeta = -_ZETAS[k]
            lo = coeffs[..., start:start + l]
            hi = coeffs[..., start + l:start + 2 * l]
            new_lo = lo + hi
            new_hi = (zeta * (lo - hi)) % Q
            coeffs[..., start:start + l] = new_lo
            coeffs[..., start + l:start + 2 * l] = new_hi
            start += 2 * l
        l <<= 1
    return (coeffs * _NTT_F) % Q


# ---------- 签名/密钥解析（批量）----------
def unpack_z_batch(zbytes: np.ndarray) -> np.ndarray:
    """zbytes: (B, L*576) uint8 -> (B, L, 256) int64 系数（mod Q 表示）。"""
    B = zbytes.shape[0]
    bits = np.unpackbits(zbytes, bitorder='little')          # (B, L*4608)
    bits = bits.reshape(B, L * 256, 18)
    vals = (bits * (1 << np.arange(18, dtype=np.int64))).sum(axis=2)  # γ1 - z
    z = GAMMA1 - vals
    return (z % Q).reshape(B, L, 256)


def unpack_h_batch(hbytes: np.ndarray):
    """hbytes: (B, 84) uint8 -> 每签名每多项式的 hint 位置列表。"""
    B = hbytes.shape[0]
    pos = hbytes[:, :OMEGA]
    offs = np.concatenate([np.zeros((B, 1), np.uint8), hbytes[:, OMEGA:OMEGA + K]], axis=1)
    out = []  # list over B of list over K of np.ndarray positions
    for b in range(B):
        per_poly = []
        o = offs[b]
        for j in range(K):
            per_poly.append(pos[b, o[j]:o[j + 1]].astype(np.int64))
        out.append(per_poly)
    return out


def sample_c_batch(c_tildes: np.ndarray):
    """c_tildes: (B,32) uint8 -> (c_pos (B,TAU) int64, c_sign (B,TAU) int8, c_dense (B,256) int8)"""
    B = c_tildes.shape[0]
    c_pos = np.zeros((B, TAU), np.int64)
    c_sign = np.zeros((B, TAU), np.int8)
    c_dense = np.zeros((B, 256), np.int8)
    for b in range(B):
        c = ML_DSA_44.R.sample_in_ball(bytes(c_tildes[b]), TAU)
        nz = [(i, v) for i, v in enumerate(c.coeffs) if v != 0]
        for t, (i, v) in enumerate(nz):
            c_pos[b, t] = i
            c_sign[b, t] = v
            c_dense[b, i] = v
    return c_pos, c_sign, c_dense


def load_pk_t1(pk_path: str):
    """返回 (rho bytes, t1 coeffs (K,256) int64)。"""
    pk = open(pk_path, 'rb').read()
    assert len(pk) == 1312
    rho = pk[:32]
    t1b = np.frombuffer(pk[32:], np.uint8)
    bits = np.unpackbits(t1b, bitorder='little').reshape(K * 256, 10)
    t1 = (bits * (1 << np.arange(10, dtype=np.int64))).sum(axis=1).reshape(K, 256)
    return rho, t1


def load_sk_t0(sk_path: str) -> np.ndarray:
    """从 2560 字节 sk 提取真值 t0 -> (K,256) int64（中心表示，可正可负）。"""
    sk = open(sk_path, 'rb').read()
    assert len(sk) == 2560
    t0b = np.frombuffer(sk[2560 - 416 * K:], np.uint8)
    bits = np.unpackbits(t0b, bitorder='little').reshape(K * 256, 13)
    stored = (bits * (1 << np.arange(13, dtype=np.int64))).sum(axis=1)
    t0 = (1 << 12) - stored          # bit_pack_t0 存的是 2^12 - coeff
    return t0.reshape(K, 256)


def expand_A_ntt(rho: bytes) -> np.ndarray:
    """用 dilithium_py 展开 A（一次性），返回 NTT 域 (K,L,256) int64。"""
    A = ML_DSA_44._expand_matrix_from_seed(rho)
    a = np.zeros((K, L, 256), np.int64)
    for j in range(K):
        for l in range(L):
            poly = A._data[j][l]
            a[j, l] = np.array(poly.coeffs, dtype=np.int64) % Q
    return a


# ---------- 每签名核心计算 ----------
def lowbits_centered(w: np.ndarray) -> np.ndarray:
    """LowBits_q(w, 2γ2)，中心表示 (-γ2, γ2]，含 decompose 边界特判（rp-r0==q-1 时 r0 减 1）。"""
    rp = w % Q
    r0 = rp % (2 * GAMMA2)
    r0 = np.where(r0 > GAMMA2, r0 - 2 * GAMMA2, r0)
    r0 = np.where(rp - r0 == Q - 1, r0 - 1, r0)
    return r0


def compute_w_batch(z_coeffs: np.ndarray, c_dense: np.ndarray,
                    A_ntt: np.ndarray, t1_ntt: np.ndarray) -> np.ndarray:
    """w = Az - c·t1·2^13 (mod Q)。z_coeffs (B,L,256)，c_dense (B,256) -> (B,K,256)。"""
    z_ntt = ntt_batch(z_coeffs)                                   # (B,L,256)
    az = np.einsum('jlK,BlK->BjK', A_ntt, z_ntt) % Q              # (B,K,256)
    az = intt_batch(az)
    c_ntt = ntt_batch(c_dense.astype(np.int64))                   # (B,256)
    ct1 = (c_ntt[:, None, :] * t1_ntt[None, :, :]) % Q            # (B,K,256)
    ct1 = intt_batch(ct1)
    return (az - (ct1 << D)) % Q


# ---------- 不等式行生成 ----------
def ineq_row_from_hint(i: int, c_pos: np.ndarray, c_sign: np.ndarray):
    """返回 (row_idx (TAU,) int64, row_val (TAU,) int8)：
    (-c·t0)[j]_i = Σ_m a_m · t0[j]_m 的稀疏表示。
    m = (i - p) mod 256；p <= i 无折返 a_m = -c_p；p > i 折返 a_m = +c_p。"""
    p = c_pos
    m = (i - p) % 256
    val = np.where(p <= i, -c_sign, c_sign).astype(np.int8)
    return m.astype(np.int64), val


def bound_from_hint(low: int):
    """返回 (kind, b)：kind=+1 表示 a·x >= b；kind=-1 表示 a·x <= b。low==0 返回 None。"""
    if low > 0:
        return 1, GAMMA2 + BETA + 1 - low
    if low < 0:
        return -1, -(GAMMA2 + BETA + 1) - low
    return None
