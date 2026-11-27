#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冻结 1126 SB 系数恢复输入；只登记公开允许集，不读取任何私钥。"""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sb_input_1126"
CSV_PATH = ROOT / "s1flips_current_1126.csv"
PK = ROOT / "ml_dsa_pk.bin"
SIG_DIR = ROOT / "faulty_sigs_s1"
EXPECTED_ROWS = 2216
SIG_BYTES = 2420


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def record(path):
    path = Path(path)
    return {"path": str(path), "sha256": sha256(path), "bytes": path.stat().st_size}


def wsl(path):
    text = Path(path).resolve().as_posix()
    return f"/mnt/{text[0].lower()}/{text[3:]}"


def main():
    if OUT.exists():
        raise FileExistsError(f"拒绝覆盖既有 SB 输出目录: {OUT}")
    rows = []
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        for row in csv.reader(handle):
            if row and row[0] == "S1FLIP":
                rows.append(row)
    if len(rows) != EXPECTED_ROWS:
        raise RuntimeError(f"CSV 行数 {len(rows)} != {EXPECTED_ROWS}")
    if len(PK.read_bytes()) != 1312:
        raise RuntimeError("ML-DSA-44 公钥长度错误")

    signatures = []
    seen_tags = set()
    for line, row in enumerate(rows, 1):
        tag = f"r{int(row[2])}_s{int(row[3])}_{row[1]}"
        if tag in seen_tags:
            raise RuntimeError(f"重复签名标签: {tag}")
        seen_tags.add(tag)
        path = SIG_DIR / f"s1sig_{tag}_0.bin"
        if not path.is_file():
            raise FileNotFoundError(f"第 {line} 行缺少公开故障签名: {path}")
        if path.stat().st_size != SIG_BYTES:
            raise RuntimeError(f"签名长度错误: {path}")
        signatures.append({"line": line, "tag": tag, "file": path.name,
                           "sha256": sha256(path), "bytes": SIG_BYTES})

    OUT.mkdir()
    sig_manifest = OUT / "signature_manifest.jsonl"
    sig_manifest.write_text("".join(json.dumps(rec, sort_keys=True) + "\n" for rec in signatures),
                            encoding="utf-8")
    source_names = [
        "sigcorrect_s1_mb_blind.py", "sigcorrect_s1_mb.py",
        "blind_expand_1106.c", "blind_expand_1106", "solve_blind_candidates.py",
    ]
    sources = {name: record(ROOT / name) for name in source_names}
    base_out = OUT / "base.json"
    command = (
        f"wsl.exe -d Ubuntu -- bash -lc 'cd \"{wsl(ROOT)}\" && "
        f"/usr/bin/time -v -o \"{wsl(OUT / 'base.resource.log')}\" "
        f"timeout --signal=TERM --kill-after=30s 1800s /usr/bin/python3 sigcorrect_s1_mb_blind.py "
        f"--csv \"{wsl(CSV_PATH)}\" --dir \"{wsl(SIG_DIR)}\" --pk \"{wsl(PK)}\" "
        f"--out \"{wsl(base_out)}\" > \"{wsl(OUT / 'base.log')}\" 2>&1'"
    )
    manifest = {
        "event": "sb1126_coefficient_candidate_input_freeze",
        "date": "2026-11-26",
        "stage": "SB_COEFFICIENT_AND_CANDIDATE_RECOVERY_ONLY",
        "mode": "declared_public_inputs_only_no_private_key",
        "private_key_read": False,
        "existing_t0_candidate_used": False,
        "ta_coefficient_or_candidate_input_used": False,
        "complete_strict_blind_instance_ready": False,
        "blocking_input": "blind_t0_not_yet_certified",
        "allowed_inputs": ["ML-DSA-44 public key", "faulty signatures", "CSV off/mask/shift"],
        "observability_scope": "本实验声明 CSV 的 off/mask/shift 为攻击者可观测翻转描述；本脚本不额外证明现实攻击者必然可获得这些字段。",
        "forbidden_inputs": [
            "ml_dsa_sk.bin", "faulty private keys / s1key_*.bin",
            "mb_full_1126.json and other TA coefficient products",
            "t0_recovered.npy and other pre-existing t0 products",
        ],
        "rows": len(rows),
        "inputs": {"csv": record(CSV_PATH), "public_key": record(PK),
                   "signature_manifest": record(sig_manifest)},
        "signature_count": len(signatures),
        "signature_bytes_each": SIG_BYTES,
        "source_code_and_binary": sources,
        "base_command": command,
        "base_timeout_seconds": 1800,
        "expansion_scope": "only MISS records; add at most one originally zero byte lane; no uncovered-space exclusion claim",
        "output_plan": [
            "base.json", "base.log", "base.resource.log", "miss_lines.txt",
            "expanded.jsonl", "expanded.log", "consensus.json",
            "candidate_package.json", "public_audit.json",
        ],
        "checks": {
            "csv_row_count_2216": True,
            "all_2216_signatures_present_and_2420_bytes": True,
            "signature_tags_unique": True,
            "public_key_1312_bytes": True,
            "base_command_has_no_sk": "--sk" not in command,
            "outputs_were_absent": True,
        },
        "gate": "READY_FOR_SB1126_BLIND_BASE_REPLAY",
    }
    if not all(manifest["checks"].values()):
        raise RuntimeError("输入冻结检查失败")
    (OUT / "input_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"gate": manifest["gate"], "rows": len(rows),
                      "signatures": len(signatures), "manifest": str(OUT / "input_manifest.json"),
                      "manifest_sha256": sha256(OUT / "input_manifest.json"),
                      "command": command}, ensure_ascii=False))


if __name__ == "__main__":
    main()
