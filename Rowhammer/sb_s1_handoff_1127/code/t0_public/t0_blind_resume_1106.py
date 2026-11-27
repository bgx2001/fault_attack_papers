#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""可恢复的严格盲 t0 LP 迭代；不读取任何私钥或既有 t0 结果。

每轮保存检查点。达到墙钟上限时安全退出，下一次从同一公开缓存继续。
只有无真值收敛证书完成后才可标记 poly 完成；本脚本不生成虚假完整结果。
"""
import argparse
import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from t0_attack import PolyAttack
from t0_common import K, T0_HI


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def atomic_json(path, value):
    tmp = str(path) + ".tmp"
    Path(tmp).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def atomic_npz(path, **arrays):
    tmp = str(path) + ".tmp.npz"
    np.savez(tmp, **arrays)
    os.replace(tmp, path)


def restore_rows(atk, rows_idx):
    for m in rows_idx:
        idx, val, kind, b = atk._row(int(m))
        if kind == 1:
            atk.A_rows.append((idx, -val))
            atk.b_ub.append(-b)
        else:
            atk.A_rows.append((idx, val))
            atk.b_ub.append(b)
        atk.rows_idx.append(int(m))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--pk", required=True)
    ap.add_argument("--state-prefix", required=True)
    ap.add_argument("--wall-seconds", type=float, default=120)
    ap.add_argument("--delta", type=int, default=50000)
    ap.add_argument("--max-iters", type=int, default=60)
    args = ap.parse_args()

    started = time.time()
    cache = Path(args.cache).resolve()
    pk = Path(args.pk).resolve()
    prefix = Path(args.state_prefix).resolve()
    prefix.parent.mkdir(parents=True, exist_ok=True)
    state_json = Path(str(prefix) + ".json")
    state_npz = Path(str(prefix) + ".npz")
    cache_hash = sha256(cache)
    pk_hash = sha256(pk)

    if state_json.exists() != state_npz.exists():
        raise RuntimeError("检查点文件不成对，停止以免误恢复")
    if state_json.exists():
        meta = json.loads(state_json.read_text(encoding="utf-8"))
        if meta["cache_sha256"] != cache_hash or meta["public_key_sha256"] != pk_hash:
            raise RuntimeError("缓存或公钥哈希与检查点不符")
        arrays = np.load(state_npz)
    else:
        meta = {
            "version": 1,
            "mode": "public_inputs_only_no_truth_early_stop",
            "private_key_read": False,
            "existing_t0_candidate_used": False,
            "cache": str(cache), "cache_sha256": cache_hash,
            "public_key": str(pk), "public_key_sha256": pk_hash,
            "current_poly": 0, "next_iter": 0, "C": float(T0_HI),
            "has_prev": False, "status": "RUNNING", "completed_polys": [],
            "poly_hint_counts": {}, "history": [],
        }
        arrays = None

    d = np.load(cache)
    required = {"c_pos", "c_sign", "h_j", "h_i", "h_low", "h_sig", "n_sig"}
    if not required.issubset(d.files):
        raise RuntimeError(f"公开缓存字段缺失: {required - set(d.files)}")
    c_pos, c_sign = d["c_pos"], d["c_sign"]
    n_sig = int(d["n_sig"][0])
    if n_sig != c_pos.shape[0] or c_pos.shape != c_sign.shape:
        raise RuntimeError("公开缓存签名计数或挑战数组形状不一致")

    def save(atk, status):
        atomic_npz(state_npz,
                   rows_idx=np.asarray(atk.rows_idx, dtype=np.int64),
                   tilde=np.asarray(atk.tilde, dtype=np.float64),
                   prev=np.asarray(atk.tilde if not meta["has_prev"] else prev,
                                   dtype=np.float64))
        meta["status"] = status
        meta["C"] = float(atk.C)
        meta["rows_in_lp"] = len(atk.rows_idx)
        meta["elapsed_seconds_this_run"] = time.time() - started
        meta["last_saved_unix"] = time.time()
        atomic_json(state_json, meta)

    while meta["current_poly"] < K:
        if time.time() - started >= args.wall_seconds:
            meta["status"] = "TIME_LIMIT_BEFORE_POLY"
            atomic_json(state_json, meta)
            print("STOP TIME_LIMIT_BEFORE_POLY", flush=True)
            return
        j = int(meta["current_poly"])
        sel = np.nonzero(d["h_j"] == j)[0]
        hints = (d["h_i"][sel], d["h_low"][sel], d["h_sig"][sel])
        meta["poly_hint_counts"][str(j)] = int(len(sel))
        atk = PolyAttack(j, hints, c_pos, c_sign, true_t0=None)
        atk.C = float(meta["C"])
        if arrays is not None:
            restore_rows(atk, arrays["rows_idx"])
            atk.tilde = arrays["tilde"].copy()
        prev = None
        if meta["has_prev"]:
            if arrays is None:
                raise RuntimeError("检查点缺少 prev")
            prev = arrays["prev"].copy()
        print(f"POLY {j} hints={len(sel)} restored_rows={len(atk.rows_idx)} "
              f"next_iter={meta['next_iter']} C={atk.C}", flush=True)

        while meta["next_iter"] < args.max_iters:
            if time.time() - started >= args.wall_seconds:
                save(atk, "TIME_LIMIT")
                print(f"STOP TIME_LIMIT poly={j} next_iter={meta['next_iter']} "
                      f"rows={len(atk.rows_idx)}", flush=True)
                return
            it = int(meta["next_iter"])
            t0 = time.time()
            added = atk.collect_useful(args.delta)
            x = atk.solve_guess()
            if x is None:
                save(atk, "LP_INFEASIBLE")
                print(f"STOP LP_INFEASIBLE poly={j} iter={it}", flush=True)
                return
            atk.tilde = x
            move = float(np.abs(atk.tilde - prev).max()) if prev is not None else 1e9
            prev = atk.tilde.copy()
            meta["has_prev"] = True
            if move < 5.0:
                atk.C = max(atk.C / 4, 1.0)
            meta["next_iter"] = it + 1
            event = {"poly": j, "iter": it, "added": int(added),
                     "rows": len(atk.rows_idx), "move": move,
                     "C_after": float(atk.C), "seconds": time.time() - t0}
            meta["history"].append(event)
            print("ITER " + json.dumps(event), flush=True)

            if added == 0:
                save(atk, "NEEDS_FULL_DIAMETER_NO_MORE_ROWS")
                print("STOP NEEDS_FULL_DIAMETER_NO_MORE_ROWS", flush=True)
                return
            if move < 1.0 or added < args.delta // 2:
                # 抽样只用于决定是否值得做全量证书，绝不覆盖当前猜测。
                dm = atk.diameter(sample=16)
                if dm is None:
                    save(atk, "DIAMETER_LP_FAILURE")
                    print("STOP DIAMETER_LP_FAILURE", flush=True)
                    return
                _, _, widths = dm
                max_sample_width = float(widths.max())
                meta["last_sample_max_width"] = max_sample_width
                print(f"SAMPLE_DIAMETER poly={j} max_width={max_sample_width}", flush=True)
                if max_sample_width < 1.0:
                    save(atk, "NEEDS_FULL_DIAMETER")
                    print("STOP NEEDS_FULL_DIAMETER", flush=True)
                    return
            save(atk, "RUNNING")
            arrays = np.load(state_npz)

        save(atk, "MAX_ITERS_NEEDS_REVIEW")
        print("STOP MAX_ITERS_NEEDS_REVIEW", flush=True)
        return

    meta["status"] = "ALL_POLYS_ITERATED_BUT_NOT_CERTIFIED"
    atomic_json(state_json, meta)
    print("STOP ALL_POLYS_ITERATED_BUT_NOT_CERTIFIED", flush=True)


if __name__ == "__main__":
    main()
