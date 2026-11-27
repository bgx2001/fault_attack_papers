#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冻结 115 万行公开检查点，准备唯一一轮 125 万行复核续跑。"""
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "t0_blind_1126"
OUT = ROOT / "t0_blind_1127"
CACHE = ROOT / "t0_blind_1106" / "cache_full_public.npz"
PK = ROOT / "ml_dsa_pk.bin"
RUNNER = ROOT / "t0_blind_resume_1127.py"
EXPECTED_ROWS = 1150000
EXPECTED_NEXT_ITER = 23
TARGET_ROWS = 1250000


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def record(path):
    return {"path": str(Path(path).resolve()), "sha256": sha256(path),
            "bytes": Path(path).stat().st_size}


def wsl(path):
    text = Path(path).resolve().as_posix()
    return f"/mnt/{text[0].lower()}/{text[3:]}"


def main():
    if OUT.exists():
        raise FileExistsError(f"拒绝覆盖既有 1127 输出目录: {OUT}")
    source_json = SOURCE / "state.json"
    source_npz = SOURCE / "state.npz"
    source_hashes = (sha256(source_json), sha256(source_npz))
    meta = json.loads(source_json.read_text(encoding="utf-8"))
    with np.load(source_npz) as arrays:
        rows = arrays["rows_idx"]
        checks = {
            "source_poly_0": int(meta["current_poly"]) == 0,
            "source_next_iter_23": int(meta["next_iter"]) == EXPECTED_NEXT_ITER,
            "source_json_rows_1150000": int(meta["rows_in_lp"]) == EXPECTED_ROWS,
            "source_npz_rows_1150000": len(rows) == EXPECTED_ROWS,
            "source_tilde_256": arrays["tilde"].shape == (256,),
            "source_prev_256": arrays["prev"].shape == (256,),
            "no_completed_poly": meta["completed_polys"] == [],
            "public_mode": meta["private_key_read"] is False and
                             meta["existing_t0_candidate_used"] is False,
            "cache_hash_match": sha256(CACHE) == meta["cache_sha256"],
            "pk_hash_match": sha256(PK) == meta["public_key_sha256"],
            "prior_external_timeout_124": "Exit status: 124" in
                (SOURCE / "resume.resource.log").read_text(encoding="utf-8"),
        }
    if not all(checks.values()):
        raise RuntimeError(f"源检查点预检失败: {checks}")

    OUT.mkdir()
    shutil.copy2(source_json, OUT / "state.json")
    shutil.copy2(source_npz, OUT / "state.npz")
    if (sha256(source_json), sha256(source_npz)) != source_hashes:
        raise RuntimeError("复制期间源检查点发生变化")
    if sha256(OUT / "state.json") != source_hashes[0] or sha256(OUT / "state.npz") != source_hashes[1]:
        raise RuntimeError("隔离检查点复制哈希不一致")

    command = (
        f"wsl.exe -d Ubuntu -- bash -lc 'cd \"{wsl(ROOT)}\" && "
        f"/usr/bin/time -v -o \"{wsl(OUT / 'resume.resource.log')}\" "
        f"timeout --signal=TERM --kill-after=30s 2100s /usr/bin/python3 "
        f"t0_blind_resume_1127.py --cache \"{wsl(CACHE)}\" --pk \"{wsl(PK)}\" "
        f"--state-prefix \"{wsl(OUT / 'state')}\" --wall-seconds 1800 "
        f"--delta 50000 --max-iters 25 > \"{wsl(OUT / 'resume.log')}\" 2>&1'"
    )
    manifest = {
        "event": "t0_blind_1127_bounded_resume_to_1250000_preregistration",
        "date": "2026-11-27",
        "mode": "public_inputs_only_no_truth_early_stop",
        "private_key_read": False,
        "existing_t0_candidate_used": False,
        "allowed_inputs": ["cache_full_public.npz", "ml_dsa_pk.bin",
                           "1150000-row public LP checkpoint"],
        "forbidden_inputs": ["ml_dsa_sk.bin", "faulty private keys",
                             "t0_recovered.npy", "true complete s1/s2/t0"],
        "source_checkpoint": {"json": record(source_json), "npz": record(source_npz)},
        "isolated_checkpoint": {"json": record(OUT / "state.json"),
                                "npz": record(OUT / "state.npz")},
        "public_inputs": {"cache": record(CACHE), "public_key": record(PK)},
        "source_code": {"t0_blind_resume_1127.py": record(RUNNER)},
        "initial_state": {"current_poly": 0, "next_iter": EXPECTED_NEXT_ITER,
                          "rows_in_lp": EXPECTED_ROWS},
        "run_config": {
            "delta": 50000, "max_iters": 25, "target_rows": TARGET_ROWS,
            "wall_seconds": 1800, "external_timeout_seconds": 2100,
            "sample_diameter": False,
            "sample_deferral_effect": "只推迟提前证书触发；不改变 LP 行、猜测值或迭代计数",
            "checkpoint_order": "每轮迭代先保存，再进入可选长耗时判定",
            "automatic_followup": False,
        },
        "command": command,
        "checks": checks,
        "success_criteria": {
            "review_checkpoint": "完整保存 next_iter=25 且 rows_in_lp=1250000，或如实记录提前停止",
            "not_a_success_claim": "到达125万行不是t0恢复成功；只有全坐标数值证书合格才可认证单多项式",
        },
        "gate": "READY_FOR_ONE_BOUNDED_PUBLIC_T0_REVIEW_RUN",
    }
    (OUT / "input_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"gate": manifest["gate"], "target_rows": TARGET_ROWS,
                      "manifest": str(OUT / "input_manifest.json"),
                      "manifest_sha256": sha256(OUT / "input_manifest.json"),
                      "command": command}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
