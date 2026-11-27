#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""仅用公钥独立复核 1106 基础盲校正、扩展候选与跨批收缩。

不调用 correct_multibit，不读取任何私钥；按 JSON 中记录的 dv 直接修正 z，
重新打包并用 ML-DSA-44 公钥验签，再独立重算候选一致性收缩。
"""
import csv
import hashlib
import json
import time
from pathlib import Path

from dilithium_py.ml_dsa.ml_dsa import ML_DSA
from dilithium_py.ml_dsa.default_parameters import DEFAULT_PARAMETERS

ROOT = Path(__file__).resolve().parent
MSG = b"Rowhammer-PQC fault injection demo message"
N = 256
Q = 8380417
S1_LEN = 384
D = ML_DSA(DEFAULT_PARAMETERS["ML_DSA_44"])


def sha256(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read_rows():
    with (ROOT / "s1flips_current_1106.csv").open(newline="", encoding="utf-8") as f:
        rows = [r for r in csv.reader(f) if r and r[0] == "S1FLIP"]
    return {
        i + 1: {"tag": f"r{int(r[2])}_s{int(r[3])}_{r[1]}",
                "off": int(r[4]), "mask": int(r[5], 16),
                "shift": int(r[8]) if len(r) > 8 else 0}
        for i, r in enumerate(rows)
    }


def signature(rows, line):
    return (ROOT / "faulty_sigs" / f"s1sig_{rows[line]['tag']}_0.bin").read_bytes()


def affected(off, mask, shift):
    out = {}
    start = (off + shift) % S1_LEN
    for bit in range(32):
        if not ((mask >> bit) & 1):
            continue
        lane, lane_bit = divmod(bit, 8)
        bitpos = ((start + lane) % S1_LEN) * 8 + lane_bit
        coeff, pos = divmod(bitpos, 3)
        out[coeff] = out.get(coeff, 0) | (1 << pos)
    return out


def assignment(records, off, mask, shift):
    """同时核对 mask 到系数的映射、dv 到原始存储比特的映射。"""
    aff = affected(off, mask, shift)
    out = {}
    seen_coeffs = set()
    for rec in records:
        coeff = int(rec["coeff"])
        dv = int(rec["dv"])
        if coeff not in aff:
            raise ValueError(f"系数 {coeff} 不在 mask 映射中")
        flip = aff[coeff]
        recorded = {str(k): int(v) for k, v in rec["bits"].items()}
        # dv 可以对应多个仅在未翻转比特上不同的 stored 值；这里只需验证
        # 至少一个合法原值与记录的被翻比特一致，不能要求完整 stored 唯一。
        stored = [st for st in range(5)
                  if st - (st ^ flip) == dv
                  and all(((st >> int(b)) & 1) == v for b, v in recorded.items())]
        if not stored:
            raise ValueError(f"系数 {coeff} 的 dv={dv} 与记录比特不匹配")
        st = stored[0]
        expected = {str(b): (st >> b) & 1 for b in range(3) if (flip >> b) & 1}
        if recorded != expected:
            raise ValueError(f"系数 {coeff} 的记录比特位置与 mask 不符")
        out[coeff] = expected
        seen_coeffs.add(coeff)
    if seen_coeffs != set(aff):
        raise ValueError(f"记录系数集合不完整: got={sorted(seen_coeffs)} expected={sorted(aff)}")
    return out


def verify_correction(pk, sig, records):
    """独立施加 dv：z_corrected = z_observed - dv*c*x^j。"""
    ct, z, h = D._unpack_sig(sig)
    challenge = D.R.sample_in_ball(ct, D.tau).coeffs
    polys = [p for row in z.rows() for p in row]
    for rec in records:
        coeff, dv = int(rec["coeff"]), int(rec["dv"])
        poly, j = divmod(coeff, N)
        for i, value in enumerate(challenge):
            k = i + j
            if k >= N:
                polys[poly].coeffs[k - N] = (polys[poly].coeffs[k - N] + dv * value) % Q
            else:
                polys[poly].coeffs[k] = (polys[poly].coeffs[k] - dv * value) % Q
    try:
        repaired = D._pack_sig(ct, z, h)
        return bool(D.verify(pk, MSG, repaired))
    except Exception:
        return False


def fully_determined(known):
    full = {}
    for coeff, kb in known.items():
        stored = [st for st in range(5)
                  if all(((st >> int(b)) & 1) == int(v) for b, v in kb.items())]
        if len(stored) == 1:
            full[str(coeff)] = 2 - stored[0]
    return dict(sorted(full.items(), key=lambda item: int(item[0])))


def flatten_assignment(rec):
    return {(int(c["coeff"]), int(b)): int(v)
            for c in rec["coeffs"] for b, v in c["bits"].items()}


def main():
    started = time.time()
    pk = (ROOT / "ml_dsa_pk.bin").read_bytes()
    rows = read_rows()
    base = json.loads((ROOT / "mb_blind_1106.json").read_text(encoding="utf-8"))
    solved = json.loads((ROOT / "blind_expand1_solved_1106.json").read_text(encoding="utf-8"))
    expanded = [json.loads(line) for line in
                (ROOT / "blind_expand1_1106.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()]
    failures = []

    base_known = {}
    base_verified = 0
    for batch in base["batches"]:
        if batch.get("status") != "hit":
            continue
        line = int(batch["line"])
        try:
            parsed = assignment(batch["coeffs"], rows[line]["off"], rows[line]["mask"],
                                rows[line]["shift"])
        except Exception as exc:
            failures.append({"stage": "base_assignment", "line": line, "error": str(exc)})
            continue
        if not verify_correction(pk, signature(rows, line), batch["coeffs"]):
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
                failures.append({"stage": "expanded_mask_scope", "line": line,
                                 "mask": candidate["mask"]})
                continue
            try:
                assignment(candidate["coeffs"], rows[line]["off"], mask, rows[line]["shift"])
            except Exception as exc:
                failures.append({"stage": "expanded_assignment", "line": line,
                                 "mask": candidate["mask"], "error": str(exc)})
                continue
            if not verify_correction(pk, signature(rows, line), candidate["coeffs"]):
                failures.append({"stage": "expanded_public_verify", "line": line,
                                 "mask": candidate["mask"]})
                continue
            candidate_verified += 1
            vals.append(flatten_assignment(candidate))
        if vals:
            valid_candidates[line] = vals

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
    result = {
        "mode": "independent_public_key_only_audit",
        "private_key_read": False,
        "inputs": {name: sha256(name) for name in
                   ("ml_dsa_pk.bin", "s1flips_current_1106.csv", "mb_blind_1106.json",
                    "blind_expand1_1106.jsonl", "blind_expand1_solved_1106.json")},
        "base": {
            "rows": base["rows"], "hit_records": base["hit"],
            "verified_hit_records": base_verified,
            "reported_miss": base["miss"], "reported_avalanche": base["avalanche"],
            "reported_conflict": base["conflict"],
            "reported_unique_coeffs": base["unique_coeffs"],
            "recomputed_unique_coeffs": len(base_known),
            "reported_known_bits": base["known_bits"],
            "recomputed_known_bits": sum(len(v) for v in base_known.values()),
            "reported_fully_determined": len(base["fully_recovered"]),
            "recomputed_fully_determined": len(fully_determined(base_known)),
        },
        "expansion": {
            "records": len(expanded), "hit_records": expansion_hit_records,
            "candidate_total": candidate_total,
            "public_verified_candidates": candidate_verified,
            "overflow_records": [r["line"] for r in expanded if r.get("overflow")],
            "records_with_valid_candidates": len(valid_candidates),
        },
        "consensus": {
            "rounds": rounds, "contradiction_records": sorted(set(contradictions)),
            "recomputed_unique_coeffs": len(known),
            "reported_unique_coeffs": solved["unique_coeffs"],
            "recomputed_known_bits": sum(len(v) for v in known.values()),
            "reported_known_bits": solved["known_bits"],
            "recomputed_fully_determined": len(recomputed_full),
            "reported_fully_determined": len(solved["fully_recovered"]),
            "known_exact_match": normalized_known == solved["known"],
            "fully_recovered_exact_match": recomputed_full == solved["fully_recovered"],
        },
        "failure_count": len(failures), "failures": failures,
        "elapsed_seconds": time.time() - started,
    }
    checks = [
        base_verified == base["hit"],
        len(base_known) == base["unique_coeffs"],
        sum(len(v) for v in base_known.values()) == base["known_bits"],
        len(fully_determined(base_known)) == len(base["fully_recovered"]),
        candidate_verified == candidate_total,
        len(valid_candidates) == expansion_hit_records,
        normalized_known == solved["known"],
        recomputed_full == solved["fully_recovered"],
        not failures,
    ]
    result["all_checks_pass"] = all(checks)
    (ROOT / "blind_public_audit_1106.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
