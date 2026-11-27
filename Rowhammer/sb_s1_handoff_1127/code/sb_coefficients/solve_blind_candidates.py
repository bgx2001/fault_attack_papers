#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对扩展校正的验签候选集做跨批一致性收缩。

只输出所有可行候选共同确定、且不与既有盲证据冲突的比特。
结果先写盘，随后才读取 master/旧真值辅助结果做事后评分。
"""
import argparse
import json
from pathlib import Path

from sigcorrect_s1_mb import N, sk_s1_coeffs

VALID_STORED = set(range(5))


def assignment(candidate):
    return {(c["coeff"], int(bit)): value
            for c in candidate["coeffs"]
            for bit, value in c["bits"].items()}


def base_known(base):
    known = {}
    for batch in base["batches"]:
        if batch["status"] != "hit":
            continue
        for c in batch["coeffs"]:
            known.setdefault(c["coeff"], {}).update(
                {int(bit): value for bit, value in c["bits"].items()})
    return known


def fully_determined(known):
    full = {}
    for coeff, kb in known.items():
        cand = [st for st in VALID_STORED
                if all((st >> bit) & 1 == value for bit, value in kb.items())]
        if len(cand) == 1:
            full[coeff] = 2 - cand[0]
    return full


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sk", help="仅在盲结果写盘后用于真值评分")
    ap.add_argument("--old", help="仅在盲结果写盘后用于旧结果对照")
    args = ap.parse_args()

    base = json.loads(Path(args.base).read_text())
    records = [json.loads(line) for line in open(args.candidates) if line.strip()]
    known = base_known(base)
    candidates = {}
    overflow = []
    for rec in records:
        if rec["overflow"]:
            overflow.append(rec["line"])
            continue
        vals = [assignment(c) for c in rec["candidates"]]
        if vals:
            candidates[rec["line"]] = vals

    forced_by_batch = {line: {} for line in candidates}
    contradictions = []
    rounds = 0
    while True:
        rounds += 1
        changed = False
        newly_forced = {}
        for line, vals in candidates.items():
            consistent = []
            for cand in vals:
                if all(known.get(coeff, {}).get(bit, value) == value
                       for (coeff, bit), value in cand.items()):
                    consistent.append(cand)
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
                if known.get(coeff, {}).get(bit) == value:
                    continue
                newly_forced.setdefault((coeff, bit), []).append((line, value))
                forced_by_batch[line][f"{coeff}:{bit}"] = value
        for (coeff, bit), sources in newly_forced.items():
            values = {value for _, value in sources}
            if len(values) != 1:
                raise RuntimeError(f"候选共同比特之间出现冲突: {(coeff, bit)} {sources}")
            known.setdefault(coeff, {})[bit] = sources[0][1]
            changed = True
        if not changed:
            break

    full = fully_determined(known)
    result = {
        "mode": "blind_candidate_consensus_no_master_in_attack",
        "base": args.base,
        "candidate_file": args.candidates,
        "rounds": rounds,
        "unique_coeffs": len(known),
        "known_bits": sum(len(kb) for kb in known.values()),
        "fully_recovered": {str(k): v for k, v in sorted(full.items())},
        "new_forced_bits": sum(1 for coeff, kb in known.items() for bit in kb
                               if not base_known(base).get(coeff, {}).get(bit) == kb[bit]),
        "candidate_records": len(records),
        "records_with_candidates": len(candidates),
        "overflow_records": overflow,
        "contradiction_records": sorted(set(contradictions)),
        "per_batch": [
            {"line": line,
             "remaining_candidates": len(candidates[line]),
             "forced_bits": forced_by_batch[line]}
            for line in sorted(candidates)
        ],
        "known": {str(coeff): {str(bit): value for bit, value in sorted(kb.items())}
                  for coeff, kb in sorted(known.items())},
    }
    out = Path(args.out)
    out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items()
                      if k not in {"fully_recovered", "per_batch", "known"}}, indent=1))
    print(f"盲一致性结果已写入 {out}；此时尚未读取 master。", flush=True)

    if args.sk:
        base = base_known(base)
        skc = sk_s1_coeffs(Path(args.sk).read_bytes())
        mismatches = []
        new_mismatches = []
        checked = 0
        for coeff, kb in known.items():
            truth_stored = 2 - skc[coeff // N][coeff % N]
            for bit, value in kb.items():
                checked += 1
                truth = (truth_stored >> bit) & 1
                if truth != value:
                    item = {"coeff": coeff, "bit": bit,
                            "recovered": value, "truth": truth}
                    mismatches.append(item)
                    if base.get(coeff, {}).get(bit) != value:
                        new_mismatches.append(item)
        result["truth_evaluation"] = {
            "master_read_after_attack_output": True,
            "checked_unique_bits": checked,
            "mismatch_count": len(mismatches),
            "new_forced_mismatch_count": len(new_mismatches),
            "mismatches": mismatches,
        }
        out.write_text(json.dumps(result, indent=1), encoding="utf-8")
        print(f"真值评分: {checked} 比特，不符 {len(mismatches)}；"
              f"新增强制比特不符 {len(new_mismatches)}。", flush=True)

    if args.old:
        old = json.loads(Path(args.old).read_text())
        old_batches = {b["line"]: b for b in old["batches"]}
        true_included = 0
        comparable = 0
        missing = []
        for rec in records:
            old_rec = old_batches[rec["line"]]
            if old_rec["status"] != "hit" or not rec["candidates"]:
                continue
            comparable += 1
            expected = {(c["coeff"], int(bit)): value
                        for c in old_rec["coeffs"] for bit, value in c["bits"].items()}
            if any(assignment(c) == expected for c in rec["candidates"]):
                true_included += 1
            else:
                missing.append(rec["line"])
        old_full = set(map(int, old["fully_recovered"]))
        new_full = set(full)
        result["old_assisted_posthoc_comparison"] = {
            "comparable_records": comparable,
            "true_assignment_included": true_included,
            "true_assignment_missing_lines": missing,
            "old_full": len(old_full),
            "new_full": len(new_full),
            "full_lost": len(old_full - new_full),
            "full_extra": len(new_full - old_full),
        }
        out.write_text(json.dumps(result, indent=1), encoding="utf-8")
        print(f"旧结果事后对照: 正确分配在候选集中 {true_included}/{comparable}；"
              f"完全确定 {len(new_full)}/{len(old_full)}。", flush=True)


if __name__ == "__main__":
    main()
