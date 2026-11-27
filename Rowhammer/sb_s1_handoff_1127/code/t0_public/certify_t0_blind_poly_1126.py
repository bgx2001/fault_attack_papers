#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""可恢复的盲 t0 单多项式全坐标数值收敛证书；不读取私钥或旧 t0。

只有 256 个坐标的 512 个极值 LP 全部最优返回、每个区间宽度均小于 1，
且取整整数向量满足声明 LP 域时，才输出 recovered_poly_J.npy。
"""
import argparse
import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parent
from t0_attack import PolyAttack
from t0_common import T0_LO, T0_HI
from t0_blind_1106.t0_blind_resume_1106 import restore_rows


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def atomic_json(path, value):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def atomic_npz(path, **arrays):
    tmp = Path(str(path) + ".tmp.npz")
    np.savez(tmp, **arrays)
    os.replace(tmp, path)


def atomic_npy(path, array):
    tmp = Path(str(path) + ".tmp.npy")
    np.save(tmp, array)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--pk", required=True)
    ap.add_argument("--state-prefix", required=True)
    ap.add_argument("--cert-prefix", required=True)
    ap.add_argument("--poly", type=int, required=True, choices=range(4))
    ap.add_argument("--per-lp-seconds", type=float, default=120.0)
    ap.add_argument("--wall-seconds", type=float, default=5400.0)
    ap.add_argument("--width-margin", type=float, default=1e-6)
    args = ap.parse_args()
    started = time.time()

    cache_path = Path(args.cache).resolve()
    pk_path = Path(args.pk).resolve()
    state_json = Path(args.state_prefix + ".json").resolve()
    state_npz = Path(args.state_prefix + ".npz").resolve()
    cert_json = Path(args.cert_prefix + ".json").resolve()
    cert_npz = Path(args.cert_prefix + ".npz").resolve()
    recovered_path = cert_json.parent / f"recovered_poly_{args.poly}.npy"
    if recovered_path.exists():
        raise FileExistsError(f"拒绝覆盖已恢复多项式: {recovered_path}")

    meta = json.loads(state_json.read_text(encoding="utf-8"))
    if int(meta["current_poly"]) != args.poly:
        raise RuntimeError(f"检查点 poly={meta['current_poly']} 与证书 poly={args.poly} 不符")
    if meta.get("private_key_read") is not False or meta.get("existing_t0_candidate_used") is not False:
        raise RuntimeError("检查点不是公开盲输入")
    if sha256(cache_path) != meta["cache_sha256"] or sha256(pk_path) != meta["public_key_sha256"]:
        raise RuntimeError("缓存或公钥哈希不符")
    state_hash = sha256(state_npz)
    state_meta_hash = sha256(state_json)
    with np.load(state_npz) as source_state:
        source_rows = source_state["rows_idx"].copy()

    if cert_json.exists() != cert_npz.exists():
        raise RuntimeError("证书检查点文件不成对")
    if cert_json.exists():
        cert = json.loads(cert_json.read_text(encoding="utf-8"))
        arrays = np.load(cert_npz)
        if cert["state_npz_sha256"] != state_hash or cert["state_json_sha256"] != state_meta_hash:
            raise RuntimeError("LP 状态已变化，不能续用旧证书")
        if cert["cert_npz_sha256"] != sha256(cert_npz):
            raise RuntimeError("证书 NPZ 哈希不符")
        if int(cert["poly"]) != args.poly or int(cert["rows_in_lp"]) != int(meta["rows_in_lp"]):
            raise RuntimeError("证书 poly 或 LP 行数不符")
        if not np.array_equal(arrays["rows_idx"], source_rows):
            raise RuntimeError("证书 LP 行号与状态不符")
    else:
        cert = {
            "event": "t0_blind_full_coordinate_numerical_certificate",
            "date": "2026-11-26", "poly": args.poly,
            "mode": "public_inputs_only_no_truth_early_stop",
            "private_key_read": False, "existing_t0_candidate_used": False,
            "cache_sha256": sha256(cache_path), "public_key_sha256": sha256(pk_path),
            "state_npz_sha256": state_hash, "state_json_sha256": state_meta_hash,
            "rows_in_lp": int(meta["rows_in_lp"]),
            "per_lp_seconds": args.per_lp_seconds, "wall_seconds": args.wall_seconds,
            "width_margin": args.width_margin,
            "status": "RUNNING", "certified_coordinates": 0,
            "complete": False,
        }
        arrays = {"lo": np.full(256, np.nan), "hi": np.full(256, np.nan),
                  "width": np.full(256, np.nan), "status": np.zeros(256, dtype=np.int16),
                  "candidate": np.zeros(256, dtype=np.int64), "rows_idx": source_rows}

    d = np.load(cache_path)
    c_pos, c_sign = d["c_pos"], d["c_sign"]
    selected = np.nonzero(d["h_j"] == args.poly)[0]
    hints = (d["h_i"][selected], d["h_low"][selected], d["h_sig"][selected])
    atk = PolyAttack(args.poly, hints, c_pos, c_sign, true_t0=None)
    restore_rows(atk, source_rows)
    if len(atk.rows_idx) != int(meta["rows_in_lp"]):
        raise RuntimeError("恢复后的 LP 行数与检查点不符")
    A, b = atk._lp_matrix()
    bounds = [(T0_LO, T0_HI)] * 256

    def save(status):
        cert["status"] = status
        cert["certified_coordinates"] = int(np.count_nonzero(arrays["status"] == 1))
        cert["elapsed_seconds_this_run"] = time.time() - started
        atomic_npz(cert_npz, **arrays)
        cert["cert_npz_sha256"] = sha256(cert_npz)
        atomic_json(cert_json, cert)

    save("RUNNING")
    for coord in range(256):
        if arrays["status"][coord] == 1:
            continue
        if time.time() - started >= args.wall_seconds:
            save("TIME_LIMIT_INCOMPLETE")
            print(f"CERTIFICATE TIME_LIMIT poly={args.poly} certified={cert['certified_coordinates']}/256", flush=True)
            return
        objective = np.zeros(256)
        objective[coord] = 1.0
        t0 = time.time()
        r_hi = linprog(objective, A_ub=A, b_ub=b, bounds=bounds, method="highs",
                       options={"time_limit": args.per_lp_seconds})
        objective[coord] = -1.0
        r_lo = linprog(objective, A_ub=A, b_ub=b, bounds=bounds, method="highs",
                       options={"time_limit": args.per_lp_seconds})
        event = {"poly": args.poly, "coord": coord, "hi_status": int(r_hi.status),
                 "lo_status": int(r_lo.status), "seconds": time.time() - t0}
        if r_hi.status != 0 or r_lo.status != 0:
            arrays["status"][coord] = 2
            save("NUMERIC_LIMIT_INCOMPLETE")
            print("CERTIFICATE_NUMERIC_LIMIT " + json.dumps(event), flush=True)
            return
        hi = float(r_hi.fun)
        lo = float(-r_lo.fun)
        width = hi - lo
        candidate = int(np.rint((hi + lo) / 2))
        arrays["lo"][coord] = lo
        arrays["hi"][coord] = hi
        arrays["width"][coord] = width
        arrays["candidate"][coord] = candidate
        valid = (np.isfinite(width) and width >= -1e-7 and width < 1.0 - args.width_margin
                 and T0_LO <= candidate <= T0_HI
                 and lo - 1e-6 <= candidate <= hi + 1e-6)
        arrays["status"][coord] = 1 if valid else 2
        event.update({"lo": lo, "hi": hi, "width": width, "candidate": candidate,
                      "certified": bool(valid)})
        save("RUNNING" if valid else "NOT_UNIQUE_WITHIN_CURRENT_LP")
        print("CERT_COORD " + json.dumps(event), flush=True)
        if not valid:
            return

    candidate = arrays["candidate"].astype(np.int64)
    violation = np.asarray(A @ candidate).reshape(-1) - b
    max_violation = float(violation.max()) if len(violation) else 0.0
    if max_violation > 1e-5:
        save("INTEGER_ASSIGNMENT_VIOLATES_LP")
        print(f"CERTIFICATE_FAILED max_violation={max_violation}", flush=True)
        return

    atomic_npy(recovered_path, candidate)
    cert["recovered_poly"] = str(recovered_path)
    cert["recovered_poly_sha256"] = sha256(recovered_path)
    cert["integer_assignment_max_lp_violation"] = max_violation
    cert["max_coordinate_width"] = float(np.max(arrays["width"]))
    cert["complete"] = True
    cert["certificate_domain"] = "declared selected LP rows only; numerical HiGHS optimality, not exact rational proof"
    save("POLY_CERTIFIED_NUMERIC_UNIQUE_INTEGER")
    print(json.dumps({"status": cert["status"], "poly": args.poly, "coordinates": 256,
                      "max_width": cert["max_coordinate_width"],
                      "max_violation": max_violation, "recovered": str(recovered_path),
                      "sha256": cert["recovered_poly_sha256"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
