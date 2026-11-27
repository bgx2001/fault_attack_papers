#!/usr/bin/env python3
"""Build and verify a lightweight, public-input-only SB s1 handoff package."""
from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from pathlib import Path

PKG = Path(__file__).resolve().parent
WORKSPACE = PKG.parent
H3C = WORKSPACE / "h3c-12700"
ZIP_PATH = WORKSPACE / "sb_s1_handoff_1127.zip"
DELIVERY_PATH = WORKSPACE / "sb_s1_handoff_1127.delivery.json"

EXPECTED = {
    "ml_dsa_pk.bin": "991cfd3efb3bf4dd611ecaefb28d6c84f7094c080c922b79b56bf1dd0f51d002",
    "s1flips_current_1126.csv": "759668ff20345680e81e85b3e267b4e55d6c036b2470b0082647d52f48e0163e",
    "sb_input_1126/input_manifest.json": "3b6da5c83468bf47b5bf36250cd5945fdaba87a2a76d799f44e744e307f3e346",
    "sb_input_1126/signature_manifest.jsonl": "1ba3abc195704e594f2f3ff9ca071fbb38d63bd605c6f9ab1e9ad3e21accc8fd",
    "sb_input_1126/base.json": "31397f8931a3d87f3f86216b65a90466bdbe09a22b035e59199d2c5c44706270",
    "sb_input_1126/expanded.jsonl": "0499746a76b30b3ec15bac43102b1e124d6e2b13edefd75613b99fd45bf4bc19",
    "sb_input_1126/consensus.json": "1b3eb49caee170777bfb8ce33c3fc7791fe99814d7fe13d5d1aa7f27423f01ea",
    "sb_input_1126/candidate_package.json": "0034476cf23765dd480892f0e7123e10a1ff8792f5724924f7611c21b0917d23",
    "sb_input_1126/public_audit.json": "e16fc6ed9acd81380ac1fd46c592774f9c0ca2ec25aa0cee609ee8664d00477e",
    "t0_blind_1127/state.json": "c6235fdcaf8a96f98edc45c2627e8cedd73e28f0d4834c94caa067d9043f73f9",
    "t0_blind_1127/state.npz": "1f81fed223cd8bd0c7694b57fbb56262f8cefd6de279c306cf5327deb9d86393",
    "t0_poly0_cert_1127/poly0_cert.npz": "acbb9d5a62230895b6bccf7f77afde78239fe621963bc810c970725803efa6f0",
}

# (source relative to h3c-12700, package destination, role)
COPIES = [
    ("ml_dsa_pk.bin", "data/public/ml_dsa_pk.bin", "public_key"),
    ("s1flips_current_1126.csv", "data/public/s1flips_current_1126.csv", "declared_observable_fault_metadata"),
    ("sb_input_1126/candidate_package.json", "data/sb_input_1126/candidate_package.json", "SB817_candidate_package"),
    ("sb_input_1126/base.json", "data/sb_input_1126/base.json", "SB_public_base_corrections"),
    ("sb_input_1126/expanded.jsonl", "data/sb_input_1126/expanded.jsonl", "SB_public_expansion"),
    ("sb_input_1126/consensus.json", "data/sb_input_1126/consensus.json", "SB_public_consensus"),
    ("sb_input_1126/input_manifest.json", "data/sb_input_1126/input_manifest.json", "SB_input_manifest"),
    ("sb_input_1126/signature_manifest.jsonl", "data/sb_input_1126/signature_manifest.jsonl", "SB_signature_hash_manifest"),
    ("sb_input_1126/public_audit.json", "data/sb_input_1126/public_audit.json", "SB_public_audit_13_of_13"),
    ("sb_input_1126/recovery_readiness.json", "data/sb_input_1126/recovery_readiness.json", "SB_readiness_T0_blocked"),
    ("sb_input_1126/miss_lines.txt", "data/sb_input_1126/miss_lines.txt", "SB_expansion_scope"),
    ("t0_blind_1127/state.json", "data/t0_blind_1127/state.json", "latest_public_LP_state_not_certified_t0"),
    ("t0_blind_1127/state.npz", "data/t0_blind_1127/state.npz", "latest_public_LP_arrays_not_certified_t0"),
    ("t0_blind_1127/input_manifest.json", "data/t0_blind_1127/input_manifest.json", "public_LP_run_manifest"),
    ("t0_blind_1127/resume.log", "data/t0_blind_1127/resume.log", "public_LP_run_log"),
    ("t0_blind_1127/resume.resource.log", "data/t0_blind_1127/resume.resource.log", "public_LP_resources"),
    ("t0_poly0_cert_1127/poly0_cert.json", "data/t0_poly0_cert_1127/poly0_cert.json", "NUMERIC_LIMIT_INCOMPLETE_certificate_status"),
    ("t0_poly0_cert_1127/poly0_cert.npz", "data/t0_poly0_cert_1127/poly0_cert.npz", "incomplete_public_numeric_certificate"),
    ("t0_poly0_cert_1127/poly0_cert.log", "data/t0_poly0_cert_1127/poly0_cert.log", "incomplete_certificate_log"),
    ("t0_poly0_cert_1127/poly0_cert.resource.log", "data/t0_poly0_cert_1127/poly0_cert.resource.log", "incomplete_certificate_resources"),
    ("t0_poly0_cert_1127/input_manifest.json", "data/t0_poly0_cert_1127/input_manifest.json", "poly0_certificate_manifest"),
    ("t0_blind_1106/public_audit.json", "data/t0_blind_1106/public_audit.json", "limited_scope_public_t0_audit"),
    ("sigcorrect_s1_mb_blind.py", "code/sb_coefficients/sigcorrect_s1_mb_blind.py", "SB_public_entrypoint"),
    ("sigcorrect_s1_mb.py", "code/sb_coefficients/sigcorrect_s1_mb.py", "SB_correction_core_review_required"),
    ("blind_expand_1106.c", "code/sb_coefficients/blind_expand_1106.c", "SB_expansion_source"),
    ("solve_blind_candidates.py", "code/sb_coefficients/solve_blind_candidates.py", "SB_consensus_source"),
    ("verify_blind_public_1106.py", "code/sb_coefficients/verify_blind_public_1106.py", "SB_public_verification_dependency"),
    ("verify_sb1126_public_1126.py", "code/sb_coefficients/verify_sb1126_public_1126.py", "SB_independent_public_audit"),
    ("prepare_sb1126_inputs_1126.py", "code/sb_coefficients/prepare_sb1126_inputs_1126.py", "SB_manifest_preparation"),
    ("finalize_sb1126_readiness_1126.py", "code/sb_coefficients/finalize_sb1126_readiness_1126.py", "SB_readiness_summary"),
    ("prepare_t0_blind_1127.py", "code/t0_public/prepare_t0_blind_1127.py", "public_t0_checkpoint_preparation"),
    ("t0_blind_resume_1127.py", "code/t0_public/t0_blind_resume_1127.py", "public_t0_resume_entrypoint"),
    ("prepare_t0_poly0_cert_1127.py", "code/t0_public/prepare_t0_poly0_cert_1127.py", "public_t0_certificate_preparation"),
    ("certify_t0_blind_poly_1126.py", "code/t0_public/certify_t0_blind_poly_1126.py", "numeric_certificate_review_required"),
    ("t0_common.py", "code/t0_public/t0_common.py", "public_math_common"),
    ("t0_attack.py", "code/t0_public/t0_attack_LEGACY_TRUTH_CAPABLE.py", "legacy_truth_capable_do_not_use_default_for_SB"),
    ("t0_blind_1106/t0_blind_resume_1106.py", "code/t0_public/t0_blind_resume_1106.py", "earlier_public_t0_resume"),
    ("real887_f1_public_1126.py", "code/ta_reference_only/real887_f1_public_1126.py", "public_math_reference_not_SB_input"),
    ("research_evidence_chain_and_remaining_gaps_1127.md", "docs/research_evidence_chain_and_remaining_gaps_1127.md", "evidence_chain_audit"),
    ("t0_route_static_review_1127.md", "docs/t0_route_static_review_1127.md", "conditional_48_coordinate_route_review"),
    ("t0_outer_certificate_math_acceptance_prereg_1127.md", "docs/t0_outer_certificate_math_acceptance_prereg_1127.md", "outer_certificate_preregistration"),
    ("t0_proposition2_static_evidence_audit_1127.md", "docs/t0_proposition2_static_evidence_audit_1127.md", "proposition2_evidence_audit"),
    ("t0_paper_theory_review_1127.md", "docs/t0_paper_theory_review_1127.md", "paper_theory_review"),
    ("synthetic_outer_acceptance_1127/acceptance_report.md", "docs/synthetic_outer_acceptance_report.md", "FAIL_SOUNDNESS_record"),
    ("real824_full_s1_recovery_feasibility_protocol_1125.md", "docs/real824_full_s1_recovery_feasibility_protocol_1125.md", "E0_E3_and_TA_SB_definitions"),
    ("real887_E1_E3_end_to_end_evidence_1126.md", "docs/real887_E1_E3_end_to_end_evidence_1126_TA_REFERENCE_ONLY.md", "TA_positive_control_not_SB_evidence"),
    ("real824_f2_structural_gate_static_review_1126.md", "docs/real824_f2_structural_gate_static_review_1126.md", "structural_gate_failure_review"),
    ("fips204.pdf", "docs/fips204.pdf", "standard_reference"),
    ("paper_uncompressing_dilithium_crypto2025.pdf", "docs/paper_uncompressing_dilithium_crypto2025.pdf", "paper_reference"),
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def record(path: Path, package_path: str, role: str, source: Path | None) -> dict:
    return {
        "package_path": package_path,
        "role": role,
        "source_path": str(source) if source else None,
        "bytes": path.stat().st_size,
        "sha256": sha256(path),
    }


def main() -> None:
    included = []
    for source_rel, dest_rel, role in COPIES:
        source = H3C / source_rel
        if not source.is_file():
            raise FileNotFoundError(source)
        actual_hash = sha256(source)
        if source_rel in EXPECTED and actual_hash != EXPECTED[source_rel]:
            raise RuntimeError(f"Frozen source hash mismatch: {source_rel}")
        destination = PKG / dest_rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        if sha256(destination) != actual_hash:
            raise RuntimeError(f"Copy hash mismatch: {dest_rel}")
        included.append(record(destination, dest_rel, role, source))

    for generated, role in (("PROMPT.txt", "new_window_prompt"),
                            ("START_HERE.md", "handoff_guide"),
                            ("build_sb_s1_handoff_1127.py", "reproducible_packaging_script")):
        included.append(record(PKG / generated, generated, role, None))

    cache = H3C / "t0_blind_1106/cache_full_public.npz"
    cache_hash = sha256(cache)
    if cache.stat().st_size != 1109403960 or cache_hash != EXPECTED.get(
        "cache_full_public.npz", "97e3c3dac293b09953e676138f02a4d6baa48ffd37a2f8cf05766899ea69bde4"
    ):
        raise RuntimeError("External public LP cache identity mismatch")

    sig_dir = H3C / "faulty_sigs_s1"
    sig_manifest = H3C / "sb_input_1126/signature_manifest.jsonl"
    sig_records = [json.loads(line) for line in sig_manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(sig_records) != 2216:
        raise RuntimeError("Unexpected SB signature manifest count")
    sig_bytes = 0
    for rec in sig_records:
        path = sig_dir / rec["file"]
        if not path.is_file() or path.stat().st_size != 2420 or sha256(path) != rec["sha256"]:
            raise RuntimeError(f"Signature identity mismatch: {rec['file']}")
        sig_bytes += path.stat().st_size

    candidate = json.loads((PKG / "data/sb_input_1126/candidate_package.json").read_text(encoding="utf-8"))
    state = json.loads((PKG / "data/t0_blind_1127/state.json").read_text(encoding="utf-8"))
    cert = json.loads((PKG / "data/t0_poly0_cert_1127/poly0_cert.json").read_text(encoding="utf-8"))
    if candidate["fully_determined_count"] != 817 or candidate["not_fully_determined_count"] != 207:
        raise RuntimeError("SB817 count mismatch")
    if candidate["coefficient_count"] != 1024 or sum(candidate["candidate_distribution_all_1024"].values()) != 1024:
        raise RuntimeError("Candidate coordinate accounting mismatch")
    if state["rows_in_lp"] != 1250000 or state["next_iter"] != 25 or state["current_poly"] != 0:
        raise RuntimeError("Latest t0 state mismatch")
    if cert["status"] != "NUMERIC_LIMIT_INCOMPLETE" or cert["certified_coordinates"] != 0 or cert["complete"] is not False:
        raise RuntimeError("poly0 incomplete status mismatch")

    forbidden_exact = {"ml_dsa_sk.bin", "t0_recovered.npy"}
    forbidden_hits = []
    for path in PKG.rglob("*"):
        if not path.is_file():
            continue
        name = path.name
        if name in forbidden_exact or name.startswith("s1key_") or name.startswith("mb_full_"):
            forbidden_hits.append(str(path.relative_to(PKG)))
        if name.endswith((".instance.npz", ".raw.lat", ".recovery.json")):
            forbidden_hits.append(str(path.relative_to(PKG)))
    if forbidden_hits:
        raise RuntimeError(f"Forbidden TA/private artifacts packaged: {forbidden_hits}")

    manifest = {
        "event": "strict_blind_full_s1_research_handoff",
        "date": "2026-11-27",
        "package_mode": "lightweight_local_workspace_handoff",
        "self_contained_offline": False,
        "workspace": str(WORKSPACE),
        "goal": "SB full s1 recovery; current blocker is public t0 provenance and numeric certification",
        "current_state": {
            "TA887_full_s1_recovered_twice_but_not_SB": True,
            "SB_fully_determined": 817,
            "SB_not_fully_determined": 207,
            "SB_known_bits": candidate["known_bits"],
            "SB_candidate_log2_product": candidate["candidate_log2_cartesian_product"],
            "blind_t0_current_poly": state["current_poly"],
            "blind_t0_next_iter": state["next_iter"],
            "blind_t0_rows": state["rows_in_lp"],
            "blind_t0_state_status": state["status"],
            "poly0_certificate_status": cert["status"],
            "poly0_certified_coordinates": cert["certified_coordinates"],
            "SB_lattice_constructed": False,
            "SB_s1_solver_run": False,
            "SB_s1_recovered": False,
        },
        "included_files": included,
        "external_public_inputs": {
            "cache_full_public.npz": {
                "path": str(cache),
                "bytes": cache.stat().st_size,
                "sha256": cache_hash,
                "included_in_zip": False,
                "reason": "avoid duplicating 1.11 GB; required separately for offline transfer",
            },
            "faulty_sigs_s1": {
                "path": str(sig_dir),
                "listed_files": len(sig_records),
                "bytes_each": 2420,
                "listed_total_bytes": sig_bytes,
                "manifest_sha256": EXPECTED["sb_input_1126/signature_manifest.jsonl"],
                "included_in_zip": False,
                "all_listed_hashes_verified": True,
            },
        },
        "forbidden_SB_inputs": [
            "ml_dsa_sk.bin and faulty private keys",
            "s1key_*.bin",
            "t0_recovered.npy and other pre-existing/TA t0 products",
            "mb_full_*.json and other TA coefficient products",
            "TA887/824 instances, bases, checkpoints, recovery candidates and truth audits",
            "true complete s1/s2/t0, truth targets, truth distances, truth early stop",
        ],
        "known_failure_states": ["FAIL_SOUNDNESS", "STRUCTURAL_GATE_FAILURE", "NUMERIC_LIMIT_INCOMPLETE"],
        "validation": {
            "all_selected_sources_present": True,
            "all_copy_hashes_match": True,
            "all_expected_frozen_hashes_match": True,
            "external_cache_hash_match": True,
            "signature_manifest_2216_hashes_match": True,
            "forbidden_private_or_TA_data_files_packaged": False,
            "candidate_coordinate_accounting_pass": True,
            "t0_state_and_incomplete_certificate_match": True,
        },
        "limitations": [
            "This package does not certify blind t0 or SB s1 recovery.",
            "TA887 documentation/code is reference only and does not convert TA inputs into SB inputs.",
            "The 12-case outer-certificate acceptance remains FAIL_SOUNDNESS.",
            "Large external public inputs must be carried separately for offline transfer.",
        ],
    }
    manifest_path = PKG / "PACKAGE_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(PKG.rglob("*")):
            if path.is_file():
                archive.write(path, arcname=str(Path(PKG.name) / path.relative_to(PKG)))
    with zipfile.ZipFile(ZIP_PATH, "r") as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise RuntimeError(f"ZIP CRC failure: {bad_member}")
        names = set(archive.namelist())
        for path in PKG.rglob("*"):
            if path.is_file():
                name = str(Path(PKG.name) / path.relative_to(PKG)).replace("\\", "/")
                if name not in names or hashlib.sha256(archive.read(name)).hexdigest() != sha256(path):
                    raise RuntimeError(f"ZIP content mismatch: {name}")

    delivery = {
        "event": "strict_blind_s1_handoff_delivery_verification",
        "date": "2026-11-27",
        "package_directory": str(PKG),
        "prompt": str(PKG / "PROMPT.txt"),
        "manifest": str(manifest_path),
        "zip": str(ZIP_PATH),
        "zip_bytes": ZIP_PATH.stat().st_size,
        "zip_sha256": sha256(ZIP_PATH),
        "zip_crc_and_content_check": "PASS",
        "package_file_count": sum(1 for path in PKG.rglob("*") if path.is_file()),
        "package_uncompressed_bytes": sum(path.stat().st_size for path in PKG.rglob("*") if path.is_file()),
        "external_cache_verified_not_packaged": True,
        "external_signatures_2216_verified_not_packaged": True,
        "new_recovery_experiment_run": False,
        "private_key_truth_read_for_this_handoff": False,
    }
    DELIVERY_PATH.write_text(json.dumps(delivery, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(delivery, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
