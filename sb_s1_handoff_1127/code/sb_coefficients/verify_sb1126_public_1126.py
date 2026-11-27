#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立复核 1126 SB 系数包；不调用原校正器，不读取私钥、TA 系数或旧 t0。"""
import csv
import hashlib
import json
import math
import time
from pathlib import Path

from verify_blind_public_1106 import (
    assignment, verify_correction, fully_determined, flatten_assignment,
)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sb_input_1126"
CSV_PATH = ROOT / "s1flips_current_1126.csv"
PK_PATH = ROOT / "ml_dsa_pk.bin"
SIG_DIR = ROOT / "faulty_sigs_s1"
MANIFEST_PATH = OUT / "input_manifest.json"
SIG_MANIFEST_PATH = OUT / "signature_manifest.jsonl"
BASE_PATH = OUT / "base.json"
EXPANDED_PATH = OUT / "expanded.jsonl"
SOLVED_PATH = OUT / "consensus.json"
AUDIT_PATH = OUT / "public_audit.json"
PACKAGE_PATH = OUT / "candidate_package.json"


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_rows():
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        rows = [row for row in csv.reader(handle) if row and row[0] == "S1FLIP"]
    return {
        i + 1: {"tag": f"r{int(r[2])}_s{int(r[3])}_{r[1]}",
                "off": int(r[4]), "mask": int(r[5], 16),
                "shift": int(r[8]) if len(r) > 8 else 0}
        for i, r in enumerate(rows)
    }


def main():
    started = time.time()
    for path in (AUDIT_PATH, PACKAGE_PATH):
        if path.exists():
            raise FileExistsError(f"拒绝覆盖: {path}")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    base = json.loads(BASE_PATH.read_text(encoding="utf-8"))
    solved = json.loads(SOLVED_PATH.read_text(encoding="utf-8"))
    expanded = [json.loads(line) for line in EXPANDED_PATH.read_text(encoding="utf-8").splitlines()
                if line.strip()]
    rows = read_rows()
    pk = PK_PATH.read_bytes()
    failures = []
    checks = {}

    # 冻结输入、源码、二进制与全部签名哈希链。
    frozen_inputs_ok = True
    for key, path in (("csv", CSV_PATH), ("public_key", PK_PATH),
                      ("signature_manifest", SIG_MANIFEST_PATH)):
        rec = manifest["inputs"][key]
        frozen_inputs_ok &= sha256(path) == rec["sha256"] and path.stat().st_size == rec["bytes"]
    checks["frozen_public_input_hash_chain"] = bool(frozen_inputs_ok)

    frozen_code_ok = True
    for name, rec in manifest["source_code_and_binary"].items():
        path = ROOT / name
        frozen_code_ok &= path.is_file() and sha256(path) == rec["sha256"] and path.stat().st_size == rec["bytes"]
    checks["frozen_code_and_binary_hash_chain"] = bool(frozen_code_ok)

    sig_records = [json.loads(line) for line in SIG_MANIFEST_PATH.read_text(encoding="utf-8").splitlines()
                   if line.strip()]
    sig_ok = len(sig_records) == len(rows) == 2216
    for rec in sig_records:
        line = int(rec["line"])
        path = SIG_DIR / rec["file"]
        expected_name = f"s1sig_{rows[line]['tag']}_0.bin"
        sig_ok &= rec["file"] == expected_name and rec["tag"] == rows[line]["tag"]
        sig_ok &= path.is_file() and path.stat().st_size == 2420 and sha256(path) == rec["sha256"]
    checks["signature_manifest_2216_exact"] = bool(sig_ok)

    checks["no_private_or_ta_evaluation_fields"] = (
        manifest["private_key_read"] is False and manifest["existing_t0_candidate_used"] is False
        and manifest["ta_coefficient_or_candidate_input_used"] is False
        and "--sk" not in manifest["base_command"]
        and "truth_evaluation" not in base and "truth_evaluation" not in solved
        and "old_assisted_posthoc_comparison" not in solved)

    base_known = {}
    base_verified = 0
    for batch in base["batches"]:
        if batch.get("status") != "hit":
            continue
        line = int(batch["line"])
        try:
            parsed = assignment(batch["coeffs"], rows[line]["off"], rows[line]["mask"],
                                rows[line]["shift"])
            sig = (SIG_DIR / f"s1sig_{rows[line]['tag']}_0.bin").read_bytes()
            valid = verify_correction(pk, sig, batch["coeffs"])
        except Exception as exc:
            failures.append({"stage": "base", "line": line, "error": str(exc)})
            continue
        if not valid:
            failures.append({"stage": "base_public_verify", "line": line})
            continue
        base_verified += 1
        for coeff, bits in parsed.items():
            for bit, value in bits.items():
                old = base_known.setdefault(coeff, {}).get(bit)
                if old is not None and old != value:
                    failures.append({"stage": "base_conflict", "line": line,
                                     "coeff": coeff, "bit": bit})
                base_known[coeff][bit] = value

    checks["base_row_accounting"] = (
        len(rows) == base["rows"] == 2216 and len(base["batches"]) == 2216
        and base["hit"] + base["miss"] + base["avalanche"] + base["conflict"] == 2216)
    checks["base_all_hits_publicly_verified"] = base_verified == base["hit"]
    base_full = fully_determined(base_known)
    checks["base_counts_independently_match"] = (
        len(base_known) == base["unique_coeffs"]
        and sum(len(v) for v in base_known.values()) == base["known_bits"]
        and base_full == base["fully_recovered"])

    expected_misses = {int(b["line"]) for b in base["batches"] if b.get("status") == "miss"}
    expanded_lines = [int(rec["line"]) for rec in expanded]
    checks["expansion_exactly_all_base_misses"] = (
        len(expanded_lines) == len(set(expanded_lines)) and set(expanded_lines) == expected_misses)

    valid_candidates = {}
    candidate_total = 0
    candidate_verified = 0
    expansion_hit_records = 0
    for rec in expanded:
        line = int(rec["line"])
        original = rows[line]["mask"]
        vals = []
        if rec.get("status") == "hit":
            expansion_hit_records += 1
        for candidate in rec.get("candidates", []):
            candidate_total += 1
            mask = int(candidate["mask"], 16)
            added = mask & ~original & 0xFFFFFFFF
            added_lanes = sum(bool((added >> (8 * lane)) & 0xFF) for lane in range(4))
            original_zero_lanes = sum(not ((original >> (8 * lane)) & 0xFF) for lane in range(4))
            if (mask & original) != original or added_lanes != 1 or original_zero_lanes < 1:
                failures.append({"stage": "expanded_mask_scope", "line": line})
                continue
            try:
                assignment(candidate["coeffs"], rows[line]["off"], mask, rows[line]["shift"])
                sig = (SIG_DIR / f"s1sig_{rows[line]['tag']}_0.bin").read_bytes()
                valid = verify_correction(pk, sig, candidate["coeffs"])
            except Exception as exc:
                failures.append({"stage": "expanded_candidate", "line": line, "error": str(exc)})
                continue
            if not valid:
                failures.append({"stage": "expanded_public_verify", "line": line})
                continue
            candidate_verified += 1
            vals.append(flatten_assignment(candidate))
        if vals:
            valid_candidates[line] = vals

    checks["all_expanded_candidates_publicly_verified"] = candidate_verified == candidate_total
    checks["expansion_no_overflow_or_error"] = (
        not any(rec.get("overflow") or rec.get("status") == "error" for rec in expanded))

    known = {coeff: dict(bits) for coeff, bits in base_known.items()}
    candidates = {line: vals for line, vals in valid_candidates.items()}
    contradictions = []
    rounds = 0
    while True:
        rounds += 1
        newly = {}
        changed = False
        for line, vals in candidates.items():
            consistent = [cand for cand in vals
                          if all(known.get(coeff, {}).get(str(bit), value) == value
                                 for (coeff, bit), value in cand.items())]
            if not consistent:
                contradictions.append(line)
                candidates[line] = []
                continue
            candidates[line] = consistent
            common = dict(consistent[0])
            for cand in consistent[1:]:
                common = {key: value for key, value in common.items()
                          if key in cand and cand[key] == value}
            for (coeff, bit), value in common.items():
                sbit = str(bit)
                if sbit in known.get(coeff, {}):
                    continue
                newly.setdefault((coeff, sbit), set()).add(value)
        for (coeff, bit), values in newly.items():
            if len(values) != 1:
                failures.append({"stage": "consensus_value_conflict",
                                 "coeff": coeff, "bit": bit, "values": sorted(values)})
                continue
            known.setdefault(coeff, {})[bit] = next(iter(values))
            changed = True
        if not changed:
            break

    recomputed_full = fully_determined(known)
    normalized_known = {str(coeff): dict(sorted(bits.items()))
                        for coeff, bits in sorted(known.items())}
    checks["consensus_known_and_full_exact_match"] = (
        normalized_known == solved["known"] and recomputed_full == solved["fully_recovered"]
        and len(known) == solved["unique_coeffs"]
        and sum(len(v) for v in known.values()) == solved["known_bits"]
        and rounds == solved["rounds"])
    checks["no_cross_batch_contradictions"] = not contradictions and not solved["contradiction_records"]
    checks["all_independent_checks_passed_without_failures"] = not failures

    all_pass = all(checks.values())
    result = {
        "event": "sb1126_independent_public_key_only_audit",
        "date": "2026-11-26",
        "mode": "independent_public_key_only_audit",
        "private_key_read": False,
        "ta_coefficient_or_candidate_input_used": False,
        "existing_t0_candidate_used": False,
        "original_corrector_called": False,
        "input_manifest_sha256": sha256(MANIFEST_PATH),
        "inputs": {name: sha256(path) for name, path in (
            ("s1flips_current_1126.csv", CSV_PATH), ("ml_dsa_pk.bin", PK_PATH),
            ("sb_input_1126/base.json", BASE_PATH),
            ("sb_input_1126/expanded.jsonl", EXPANDED_PATH),
            ("sb_input_1126/consensus.json", SOLVED_PATH))},
        "base": {"rows": base["rows"], "hit_records": base["hit"],
                 "verified_hit_records": base_verified, "miss_records": base["miss"],
                 "unique_coeffs": len(base_known), "known_bits": sum(len(v) for v in base_known.values()),
                 "fully_determined": len(base_full)},
        "expansion": {"records": len(expanded), "hit_records": expansion_hit_records,
                      "candidate_total": candidate_total,
                      "public_verified_candidates": candidate_verified,
                      "overflow_records": [r["line"] for r in expanded if r.get("overflow")],
                      "records_with_valid_candidates": len(valid_candidates)},
        "consensus": {"rounds": rounds, "unique_coeffs": len(known),
                      "known_bits": sum(len(v) for v in known.values()),
                      "fully_determined": len(recomputed_full),
                      "new_forced_bits": solved["new_forced_bits"],
                      "contradiction_records": sorted(set(contradictions))},
        "checks": checks, "check_count": len(checks), "all_checks_pass": all_pass,
        "failure_count": len(failures), "failures": failures,
        "complete_strict_blind_instance_ready": False,
        "blocking_input": "blind_t0_not_yet_certified",
        "elapsed_seconds": time.time() - started,
    }
    AUDIT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if not all_pass:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        raise SystemExit(1)

    # 仅由已经独立复核的 known bits 构造完整 1024 坐标候选包。
    package_candidates = {}
    for coeff in range(1024):
        bits = known.get(coeff, {})
        values = [2 - stored for stored in range(5)
                  if all(((stored >> int(bit)) & 1) == value for bit, value in bits.items())]
        if not values:
            raise RuntimeError(f"空候选集: coeff={coeff}")
        package_candidates[str(coeff)] = values
    full_count = sum(len(values) == 1 for values in package_candidates.values())
    distribution = {}
    for values in package_candidates.values():
        distribution[str(len(values))] = distribution.get(str(len(values)), 0) + 1
    package = {
        "event": "sb1126_fully_blind_coefficient_candidate_package",
        "date": "2026-11-26",
        "mode": "SB_coefficient_candidates_only_no_private_key_no_TA",
        "private_key_read": False,
        "ta_coefficient_or_candidate_input_used": False,
        "existing_t0_candidate_used": False,
        "input_manifest_sha256": sha256(MANIFEST_PATH),
        "public_audit_sha256": sha256(AUDIT_PATH),
        "source_hashes": {"base": sha256(BASE_PATH), "expanded": sha256(EXPANDED_PATH),
                          "consensus": sha256(SOLVED_PATH), "public_key": sha256(PK_PATH),
                          "csv": sha256(CSV_PATH)},
        "coefficient_count": 1024,
        "coefficients_with_any_known_bit": len(known),
        "known_bits": sum(len(v) for v in known.values()),
        "fully_determined_count": full_count,
        "not_fully_determined_count": 1024 - full_count,
        "candidate_distribution_all_1024": dict(sorted(distribution.items(), key=lambda item: int(item[0]))),
        "candidate_log2_cartesian_product": sum(math.log2(len(values)) for values in package_candidates.values()),
        "known": normalized_known,
        "fully_recovered": recomputed_full,
        "candidates": package_candidates,
        "complete_strict_blind_instance_ready": False,
        "blocking_input": "blind_t0_not_yet_certified",
        "limitations": [
            "这是 SB 系数与候选输入包，不是完整 s1 恢复结果。",
            "off/mask/shift 的可观测性按本实验威胁模型声明，未在此额外证明。",
            "候选包未读取真值或 TA 结果；真实目标成员资格不得作为求解前门禁。",
        ],
    }
    PACKAGE_PATH.write_text(json.dumps(package, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"all_checks_pass": True, "checks": len(checks),
                      "base_fully_determined": len(base_full),
                      "final_fully_determined": full_count,
                      "unique_coeffs": len(known), "known_bits": sum(len(v) for v in known.values()),
                      "candidate_distribution": package["candidate_distribution_all_1024"],
                      "candidate_log2_cartesian_product": package["candidate_log2_cartesian_product"],
                      "audit": str(AUDIT_PATH), "audit_sha256": sha256(AUDIT_PATH),
                      "package": str(PACKAGE_PATH), "package_sha256": sha256(PACKAGE_PATH),
                      "blocking_input": package["blocking_input"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
