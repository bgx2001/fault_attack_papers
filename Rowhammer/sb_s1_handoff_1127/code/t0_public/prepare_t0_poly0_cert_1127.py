#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冻结 125 万行 poly0 状态与单批次数值证书验收条件。"""
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "t0_blind_1127"
OUT = ROOT / "t0_poly0_cert_1127"
CACHE = ROOT / "t0_blind_1106" / "cache_full_public.npz"
PK = ROOT / "ml_dsa_pk.bin"
CERT_SCRIPT = ROOT / "certify_t0_blind_poly_1126.py"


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
        raise FileExistsError(f"拒绝覆盖既有证书目录: {OUT}")
    source_json = SOURCE / "state.json"
    source_npz = SOURCE / "state.npz"
    source_hashes = (sha256(source_json), sha256(source_npz))
    meta = json.loads(source_json.read_text(encoding="utf-8"))
    with np.load(source_npz) as arrays:
        rows = arrays["rows_idx"].copy()
        checks = {
            "source_poly_0": int(meta["current_poly"]) == 0,
            "source_next_iter_25": int(meta["next_iter"]) == 25,
            "source_status_review": meta["status"] == "MAX_ITERS_NEEDS_REVIEW",
            "source_json_rows_1250000": int(meta["rows_in_lp"]) == 1250000,
            "source_npz_rows_1250000": len(rows) == 1250000,
            "source_tilde_prev_256": arrays["tilde"].shape == (256,) and
                                     arrays["prev"].shape == (256,),
            "no_completed_poly": meta["completed_polys"] == [],
            "public_only": meta["private_key_read"] is False and
                           meta["existing_t0_candidate_used"] is False,
            "cache_hash_match": sha256(CACHE) == meta["cache_sha256"],
            "pk_hash_match": sha256(PK) == meta["public_key_sha256"],
            "prior_run_exit_zero": "Exit status: 0" in
                (SOURCE / "resume.resource.log").read_text(encoding="utf-8"),
        }
    if not all(checks.values()):
        raise RuntimeError(f"证书输入预检失败: {checks}")

    OUT.mkdir()
    shutil.copy2(source_json, OUT / "state.json")
    shutil.copy2(source_npz, OUT / "state.npz")
    if (sha256(source_json), sha256(source_npz)) != source_hashes:
        raise RuntimeError("复制期间源状态发生变化")
    if sha256(OUT / "state.json") != source_hashes[0] or sha256(OUT / "state.npz") != source_hashes[1]:
        raise RuntimeError("证书隔离状态哈希不一致")

    command = (
        f"wsl.exe -d Ubuntu -- bash -lc 'cd \"{wsl(ROOT)}\" && "
        f"/usr/bin/time -v -o \"{wsl(OUT / 'poly0_cert.resource.log')}\" "
        f"timeout --signal=TERM --kill-after=30s 5700s /usr/bin/python3 "
        f"certify_t0_blind_poly_1126.py --cache \"{wsl(CACHE)}\" --pk \"{wsl(PK)}\" "
        f"--state-prefix \"{wsl(OUT / 'state')}\" "
        f"--cert-prefix \"{wsl(OUT / 'poly0_cert')}\" --poly 0 "
        f"--per-lp-seconds 120 --wall-seconds 5400 "
        f"> \"{wsl(OUT / 'poly0_cert.log')}\" 2>&1'"
    )
    manifest = {
        "event": "t0_blind_poly0_full_coordinate_numeric_certificate_1127",
        "date": "2026-11-27", "poly": 0,
        "mode": "public_inputs_only_no_truth_early_stop",
        "private_key_read": False, "existing_t0_candidate_used": False,
        "allowed_inputs": ["cache_full_public.npz", "ml_dsa_pk.bin",
                           "frozen 1250000-row public LP checkpoint"],
        "forbidden_inputs": ["ml_dsa_sk.bin", "faulty private keys",
                             "t0_recovered.npy", "true complete s1/s2/t0"],
        "source_state": {"json": record(source_json), "npz": record(source_npz)},
        "frozen_state": {"json": record(OUT / "state.json"),
                         "npz": record(OUT / "state.npz")},
        "public_inputs": {"cache": record(CACHE), "public_key": record(PK)},
        "source_code": {
            CERT_SCRIPT.name: record(CERT_SCRIPT),
            "t0_attack.py": record(ROOT / "t0_attack.py"),
            "t0_common.py": record(ROOT / "t0_common.py"),
            "t0_blind_1106/t0_blind_resume_1106.py": record(
                ROOT / "t0_blind_1106" / "t0_blind_resume_1106.py"),
        },
        "run_config": {
            "coordinates": 256, "extrema_lp_count": 512,
            "per_lp_seconds": 120, "wall_seconds": 5400,
            "external_timeout_seconds": 5700,
            "checkpoint_after_each_coordinate": True,
            "freeze_rows_idx_in_certificate": True,
            "automatic_followup": False,
        },
        "command": command,
        "acceptance": {
            "required_status": "POLY_CERTIFIED_NUMERIC_UNIQUE_INTEGER",
            "all_512_lp_optimal": True,
            "all_coordinate_widths_below": 0.999999,
            "rounded_midpoint_inside_interval_and_t0_bounds": True,
            "integer_assignment_max_lp_violation_at_most": 1e-5,
            "output_only_after_all_coordinates": "recovered_poly_0.npy",
            "domain": "declared selected LP rows only; HiGHS numerical optimality, not exact rational proof",
            "no_complete_t0_until_all_4_polys_certified": True,
        },
        "checks": checks,
        "gate": "READY_FOR_ONE_BOUNDED_POLY0_FULL_COORDINATE_CERTIFICATE",
    }
    (OUT / "input_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"gate": manifest["gate"],
                      "manifest": str(OUT / "input_manifest.json"),
                      "manifest_sha256": sha256(OUT / "input_manifest.json"),
                      "state_npz_sha256": source_hashes[1],
                      "command": command}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
