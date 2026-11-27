#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公开盲 t0 限定预算续跑；每轮先落盘，再决定是否做抽样直径。

与 1106 版本的唯一流程差别：抽样直径改为显式 --sample-diameter 才运行。
抽样只用于提前触发证书，不改变 rows_idx、tilde、prev、C 或 next_iter。
不读取私钥、完整真实 s1/s2/t0 或既有 t0 恢复结果。
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

from t0_attack import PolyAttack
from t0_common import K, T0_HI
from t0_blind_1106.t0_blind_resume_1106 import (
    atomic_json, atomic_npz, restore_rows, sha256,
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--pk", required=True)
    ap.add_argument("--state-prefix", required=True)
    ap.add_argument("--wall-seconds", type=float, default=1800)
    ap.add_argument("--delta", type=int, default=50000)
    ap.add_argument("--max-iters", type=int, default=25)
    ap.add_argument("--sample-diameter", action="store_true",
                    help="显式启用旧版16坐标抽样；默认推迟到复核阶段")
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
        if meta.get("private_key_read") is not False or meta.get("existing_t0_candidate_used") is not False:
            raise RuntimeError("检查点不是公开盲输入")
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
        meta["sample_diameter_deferred"] = not args.sample_diameter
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

            # 关键修复：先保存完整迭代，再进入任何可选的长耗时判定。
            save(atk, "RUNNING")
            arrays = np.load(state_npz)

            if added == 0:
                save(atk, "NEEDS_FULL_DIAMETER_NO_MORE_ROWS")
                print("STOP NEEDS_FULL_DIAMETER_NO_MORE_ROWS", flush=True)
                return
            if move < 1.0 or added < args.delta // 2:
                if not args.sample_diameter:
                    print(f"SAMPLE_DIAMETER_DEFERRED poly={j} iter={it} "
                          f"rows={len(atk.rows_idx)}", flush=True)
                    continue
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
