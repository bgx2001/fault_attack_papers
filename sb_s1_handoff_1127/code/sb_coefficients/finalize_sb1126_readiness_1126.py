#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 SB1126 候选包数值并冻结恢复就绪状态；不读取私钥或旧 t0 产物。"""
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sb_input_1126"
PACKAGE_PATH = OUT / "candidate_package.json"
AUDIT_PATH = OUT / "public_audit.json"
MANIFEST_PATH = OUT / "input_manifest.json"
T0_STATE_PATH = ROOT / "t0_blind_1106" / "state.json"
RESULT_PATH = OUT / "recovery_readiness.json"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def resource(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    elapsed = re.search(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\):\s*(\S+)", text).group(1)
    parts = [float(x) for x in elapsed.split(":")]
    seconds = parts[-1] + 60 * parts[-2] + (3600 * parts[-3] if len(parts) == 3 else 0)
    rss = int(re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", text).group(1))
    status = int(re.search(r"Exit status:\s*(\d+)", text).group(1))
    return {"wall_seconds": seconds, "maximum_rss_kib": rss,
            "maximum_rss_mib": rss / 1024, "exit_status": status, "sha256": sha256(path)}


def main():
    if RESULT_PATH.exists():
        raise FileExistsError(RESULT_PATH)
    package = json.loads(PACKAGE_PATH.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    t0 = json.loads(T0_STATE_PATH.read_text(encoding="utf-8"))

    candidates = {int(coeff): values for coeff, values in package["candidates"].items()}
    distribution = {}
    for values in candidates.values():
        distribution[len(values)] = distribution.get(len(values), 0) + 1
    recomputed_full = {str(coeff): values[0] for coeff, values in candidates.items() if len(values) == 1}
    known_bits = sum(len(bits) for bits in package["known"].values())
    log2_product = sum(math.log2(len(values)) for values in candidates.values())

    ta887_expected = {
        "real887_f1_1126.manifest.json": "9a37b13276c0dae8d9af8bf1e2255f84ff44af3a5b3782e5484a620a9b850550",
        "real887_f3_flatter_b40_1126.result.json": "4ab356420ca83a201c57e3134e95eb82246deb5e85fea8ef859d00c417a10f89",
        "real887_f5_flatter_b40_repro1_1126.result.json": "78ce34f884295702d50c3ee188b2797bcdbcad93913c2f68f4415bd1a1d71c32",
    }
    ta887_actual = {name: sha256(ROOT / name) for name in ta887_expected}
    resources = {name: resource(OUT / f"{name}.resource.log")
                 for name in ("base", "expanded", "consensus", "public_audit")}

    checks = {
        "public_audit_13_of_13_pass": audit["all_checks_pass"] and audit["check_count"] == 13,
        "package_references_exact_audit": package["public_audit_sha256"] == sha256(AUDIT_PATH),
        "manifest_hash_chain_exact": package["input_manifest_sha256"] == sha256(MANIFEST_PATH) == audit["input_manifest_sha256"],
        "all_1024_coordinates_nonempty": len(candidates) == 1024 and all(candidates[i] for i in range(1024)),
        "candidate_distribution_recomputed": distribution == {int(k): v for k, v in package["candidate_distribution_all_1024"].items()},
        "fully_determined_817_recomputed": len(recomputed_full) == package["fully_determined_count"] == 817,
        "unknown_207_recomputed": len(candidates) - len(recomputed_full) == package["not_fully_determined_count"] == 207,
        "known_bits_2690_recomputed": known_bits == package["known_bits"] == 2690,
        "candidate_log2_recomputed": math.isclose(log2_product, package["candidate_log2_cartesian_product"], rel_tol=0, abs_tol=1e-12),
        "full_values_match_candidate_singletons": recomputed_full == package["fully_recovered"],
        "no_private_ta_or_old_t0_inputs": not package["private_key_read"] and not package["ta_coefficient_or_candidate_input_used"] and not package["existing_t0_candidate_used"],
        "all_stage_processes_exit_zero": all(rec["exit_status"] == 0 for rec in resources.values()),
        "ta887_evidence_untouched": ta887_actual == ta887_expected,
        "blind_t0_explicitly_not_ready": t0["status"] == "TIME_LIMIT" and not t0["completed_polys"],
    }
    all_pass = all(checks.values())
    output = {
        "event": "sb1126_coefficient_track_complete_recovery_blocked_on_blind_t0",
        "date": "2026-11-26",
        "mode": "SB_coefficient_track_only",
        "private_key_read": False,
        "ta_coefficient_or_candidate_input_used": False,
        "existing_t0_candidate_used": False,
        "counts": {"fully_determined": len(recomputed_full),
                   "not_fully_determined": 1024 - len(recomputed_full),
                   "coefficients_with_any_known_bit": len(package["known"]),
                   "known_bits": known_bits,
                   "candidate_distribution_all_1024": {str(k): distribution[k] for k in sorted(distribution)},
                   "candidate_log2_cartesian_product": log2_product},
        "artifacts": {"input_manifest": {"path": str(MANIFEST_PATH), "sha256": sha256(MANIFEST_PATH)},
                      "candidate_package": {"path": str(PACKAGE_PATH), "sha256": sha256(PACKAGE_PATH)},
                      "public_audit": {"path": str(AUDIT_PATH), "sha256": sha256(AUDIT_PATH)}},
        "resources_by_stage": resources,
        "recorded_stage_wall_sum_seconds": sum(rec["wall_seconds"] for rec in resources.values()),
        "resource_note": "四阶段墙钟之和仅供输入恢复核算，不包含冻结准备，也不是完整 SB 攻击时间或 s1 求解时间。",
        "ta887_evidence_hashes_unchanged": ta887_actual,
        "blind_t0": {"state_path": str(T0_STATE_PATH), "state_sha256": sha256(T0_STATE_PATH),
                     "status": t0["status"], "current_poly": t0["current_poly"],
                     "next_iter": t0["next_iter"], "rows_in_lp": t0["rows_in_lp"],
                     "completed_polys": t0["completed_polys"], "complete_t0_recovered": False,
                     "ready_for_sb_instance": False},
        "sb_lattice_constructed": False,
        "sb_s1_solver_run": False,
        "sb_s1_recovered": False,
        "posthoc_truth_audit_run": False,
        "checks": checks, "check_count": len(checks), "all_checks_pass": all_pass,
        "next_gate": [
            "完成并独立认证公开输入恢复的完整 4x256 blind t0；不得读取 t0_recovered.npy 或用真值早停。",
            "由公钥、当前 SB 候选包和合格 blind t0 新建 SB 格实例与 manifest；重新确定维度和预算后再运行求解。",
        ],
        "limitations": [
            "817 是当前 1126 快照的盲完全确定系数数量，不是通用恢复阈值。",
            "887 档成功仍只属于 TA；当前 SB 候选包不构成完整 s1 恢复。",
            "off/mask/shift 的 attacker-observable 假设沿用声明威胁模型。",
        ],
        "decision": "SB_COEFFICIENT_PACKAGE_VALIDATED_T0_BLOCKED" if all_pass else "SB_READINESS_CHECK_FAILED",
    }
    RESULT_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"decision": output["decision"], "checks": len(checks),
                      "all_checks_pass": all_pass, "counts": output["counts"],
                      "blind_t0": output["blind_t0"], "output": str(RESULT_PATH),
                      "sha256": sha256(RESULT_PATH)}, ensure_ascii=False))
    if not all_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
