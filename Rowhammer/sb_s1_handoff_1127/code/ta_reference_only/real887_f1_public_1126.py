#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""真实 887 F1 的轻量公开函数；不读取私钥，不依赖历史 Linux 辅助模块。"""
import hashlib
from pathlib import Path

import numpy as np
from dilithium_py.ml_dsa import ML_DSA_44

ROOT = Path(__file__).resolve().parent
Q, D, ETA, N, K, L, TOTAL = 8380417, 6, 2, 256, 4, 4, 1024


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_candidates(path):
    data = Path(path).read_text(encoding="utf-8")
    import json
    source = json.loads(data)
    known = {}
    for batch in source["batches"]:
        if batch.get("status") != "hit":
            continue
        for rec in batch["coeffs"]:
            coeff = int(rec["coeff"])
            bits = known.setdefault(coeff, {})
            for bit, value in rec["bits"].items():
                bit, value = int(bit), int(value)
                if bit in bits and bits[bit] != value:
                    raise ValueError(f"跨批冲突: coeff={coeff} bit={bit}")
                bits[bit] = value
    full, unknown = {}, []
    for coeff in range(TOTAL):
        bits = known.get(coeff, {})
        values = tuple(2 - state for state in range(5)
                       if all(((state >> bit) & 1) == value for bit, value in bits.items()))
        if len(values) == 1:
            full[coeff] = values[0]
        else:
            unknown.append({"coeff": coeff, "candidates": values})
    if len(full) + len(unknown) != TOTAL:
        raise ValueError("候选坐标划分不完整")
    return source, full, unknown


def load_scaled_instance(path):
    with np.load(path, allow_pickle=False) as archive:
        inst = {key: np.asarray(archive[key]) for key in archive.files}
    forbidden = {"target", "secret", "secret_residual", "true_values", "error", "s1", "s2"}
    if not forbidden.isdisjoint(inst):
        raise ValueError("公开实例包含禁止的真值数组")
    return inst


def candidate_options(inst):
    output, offset = [], 0
    for count0 in inst["candidate_counts"]:
        count = int(count0)
        output.append({int(x) for x in inst["candidate_values_flat"][offset:offset + count]})
        offset += count
    if offset != len(inst["candidate_values_flat"]):
        raise ValueError("候选值展开长度错误")
    return output


def selected_scale(values, lower_bound=3):
    total, count = sum(map(int, values)), len(values)
    minimum = next(scale for scale in (1, 2, 3, 6) if (scale * total) % count == 0)
    return next(scale for scale in (1, 2, 3, 6)
                if scale >= lower_bound and scale % minimum == 0)


def centered(values):
    center_num = D * sum(map(int, values))
    if center_num % len(values):
        raise ValueError("旧统一 D=6 中心不是整数")
    return center_num // len(values)


def load_pk_t1(path):
    pk = Path(path).read_bytes()
    if len(pk) != 1312:
        raise ValueError("ML-DSA-44 公钥长度错误")
    bits = np.unpackbits(np.frombuffer(pk[32:], dtype=np.uint8), bitorder="little").reshape(TOTAL, 10)
    t1 = (bits * (1 << np.arange(10, dtype=np.int64))).sum(axis=1).reshape(K, N)
    return pk[:32], t1


def public_convolution_matrix(rho):
    matrix = ML_DSA_44._expand_matrix_from_seed(rho)
    a = np.zeros((K, L, N), dtype=np.int64)
    for k in range(K):
        for ell in range(L):
            a[k, ell] = np.asarray(matrix[k, ell].from_ntt().coeffs, dtype=np.int64) % Q
    result = np.zeros((TOTAL, TOTAL), dtype=np.int64)
    ii = np.arange(N)
    delta = ii[:, None] - ii[None, :]
    signs = np.where(delta >= 0, 1, -1).astype(np.int64)
    for k in range(K):
        for ell in range(L):
            result[k * N:(k + 1) * N, ell * N:(ell + 1) * N] = a[k, ell, delta % N] * signs
    return result


def build_scaled_array(inst):
    a = inst["A"].astype(object)
    b = inst["b_public_selected"].astype(object)
    centers = inst["centers"].astype(object)
    scales = inst["secret_scales"].astype(object)
    m, n = a.shape
    raw = np.zeros((n + m + 1, n + m + 1), dtype=object)
    for j in range(n):
        raw[j, j] = int(scales[j])
        for i in range(m):
            raw[j, n + i] = D * int(a[i, j])
    for i in range(m):
        raw[n + i, n + i] = D * Q
        value = (D * int(b[i])) % (D * Q)
        if value > (D * Q) // 2:
            value -= D * Q
        raw[-1, n + i] = -value
    for j in range(n):
        raw[-1, j] = -int(centers[j])
    raw[-1, -1] = D
    return raw


def write_fplll_array(raw, path):
    with Path(path).open("w", encoding="ascii") as handle:
        handle.write("[[")
        for i, row in enumerate(raw):
            if i:
                handle.write("]\n[")
            handle.write(" ".join(str(int(value)) for value in row))
        handle.write("]\n]\n")
