#!/usr/bin/env python3
"""Independently export and validate the frozen DH-PILOT-02 runtime protocol.

This helper imports the data-only runtime protocol, independently recomputes
its SHA-256 masters and all 1,024 scalar certificates, validates the complete
static supersets, and emits a canonical snapshot.  It never imports the engine
or reads raw/result directories.  File output, when explicitly requested, is
write-once and refuses overwrite.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import stat
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


sys.dont_write_bytecode = True


EXPECTED_BATCH_ID = "DH-PILOT-02-v1"
EXPECTED_F_SLOTS = 16
EXPECTED_R_TAPES = 4
EXPECTED_BLOCKS = ("PB0-MOVE-RELEASE", "PB1-MOVE-OBSERVE")
EXPECTED_F_ARMS = ("VIS", "HID")
EXPECTED_R_ARMS = 18
EXPECTED_NEGATIVES = (
    "E4-FIRST-BATCH-WRITE",
    "E4-FIRST-BATCH-REUSE",
    "E4-PREVIEW-SEED",
    "E4-PREVIEW-THRESHOLD",
    "E4-PREVIEW-STOP",
    "E4-PREVIEW-ADMISSION",
    "E4-MEM-ONLY-FWD-INJECTION",
    "E4-OCCLUDED-REQUEST-LEAK",
    "E4-OCCLUDED-CLUE-LEAK",
    "E4-UNKNOWN-OTHER-BODY-READ",
    "E4-LOW-FIDELITY-DELETE",
    "E4-LABEL-CHANGES-TRAJECTORY",
    "E4-HIDDEN-QUEUE-CANDIDATE",
    "E4-HIDDEN-QUEUE-TRANSFER",
    "E4-UNSOURCED-OBJECT",
    "E4-UNSOURCED-POSITION",
    "E4-UNSOURCED-BODY",
    "E4-UNSOURCED-TIME",
)
EXPECTED_F_LOGS = 32
EXPECTED_R_LOGS = 2304
EXPECTED_E4_LOGS = 18
EXPECTED_RAW_LOGS = 2354
EXPECTED_PAIR_EDGES_PER_CELL = 10
EXPECTED_PAIR_EDGES = 1280
EXPECTED_F_SCALARS = 128
EXPECTED_R_SCALARS = 896
EXPECTED_RANDOM_SCALARS = 1024
EXPECTED_FORMATION_THRESHOLDS = {
    "encode_episode": 0.28,
    "form_prospective_fragment": 0.34,
}
EXPECTED_SETTLEMENT_THRESHOLDS = {
    "late_dependent_interrupt": 0.22,
    "signal_reply_completion": 0.15,
    "route_attempt_completion": 0.28,
    "object_release_completion": 0.18,
}
EXPECTED_F_PURPOSES = ("encode_episode", "form_prospective_fragment")
EXPECTED_R_PURPOSES = (
    "attention.b_related",
    "attention.maintenance",
    "attention.care",
    "late_dependent_interrupt",
    "route_attempt_completion",
    "object_release_completion",
    "signal_reply_completion",
)
EXPECTED_COMPARISON_EDGES = (
    {"edge": "G-HI__G-LO", "family": "CF-14G", "left": "G-HI", "right": "G-LO", "unique_variable": "private_state_representation_fidelity"},
    {"edge": "R-CUE__R-OCC", "family": "CF-15R", "left": "R-CUE", "right": "R-OCC", "unique_variable": "A_acquires_ordinary_water_motion_trace"},
    {"edge": "QREQ-ON__QREQ-OFF", "family": "CF-14Q-request", "left": "QREQ-ON", "right": "QREQ-OFF", "unique_variable": "A_acquires_current_request_trace"},
    {"edge": "QCLU-ON__QCLU-OFF", "family": "CF-14Q-clue", "left": "QCLU-ON", "right": "QCLU-OFF", "unique_variable": "A_acquires_current_visible_difficulty_trace"},
    {"edge": "MREQ-VIS__MREQ-HID", "family": "CF-14M-request", "left": "MREQ-VIS", "right": "MREQ-HID", "unique_variable": "T0_source_identity_projection"},
    {"edge": "MCLU-VIS__MCLU-HID", "family": "CF-14M-clue", "left": "MCLU-VIS", "right": "MCLU-HID", "unique_variable": "T0_source_identity_projection"},
    {"edge": "P-ON__P-OFF", "family": "CF-14P", "left": "P-ON", "right": "P-OFF", "unique_variable": "retained_prospective_fragment_callable"},
    {"edge": "L-OFF__L-ON", "family": "AB-LABEL-02", "left": "L-OFF", "right": "L-ON", "unique_variable": "posthoc_label_overlay_enabled"},
    {"edge": "L-ON__L-RENAME", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-RENAME", "unique_variable": "posthoc_label_name"},
    {"edge": "L-ON__L-PRESENT", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-PRESENT", "unique_variable": "posthoc_label_presentation"},
)
FORMATION_DISTRIBUTION = {
    "NONE": Fraction(268_738_560, 1_000_000_000),
    "MEM_ONLY": Fraction(243_292_896, 1_000_000_000),
    "FWD": Fraction(487_968_544, 1_000_000_000),
}
DEFAULT_PROTOCOL = Path("experiments/mcsk_v0_pilot_02/mcsk_v0_pilot_02/protocol.py")


class ProtocolFreezeError(RuntimeError):
    """The runtime protocol differs from the target-blind frozen contract."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _portable_path(path: Path) -> str:
    resolved = path.resolve()
    parts = resolved.parts
    try:
        index = tuple(part.casefold() for part in parts).index("experiments")
    except ValueError:
        return resolved.as_posix()
    return Path(*parts[index:]).as_posix()


def _sha256_json(value: Any) -> str:
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _sha256_uint64(*parts: Any) -> int:
    key = "|".join(str(part) for part in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big")


def _scalar_certificate(*parts: Any) -> dict[str, Any]:
    value = _sha256_uint64(*parts)
    return {
        "u64": value,
        "hex": f"{value:016x}",
        "float": value / float(1 << 64),
        "key": "|".join(str(part) for part in parts),
    }


def _load_protocol(protocol_path: Path) -> Any:
    if not protocol_path.is_file():
        raise ProtocolFreezeError(f"runtime protocol missing: {protocol_path}")
    name = f"mcsk_v0_pilot02_protocol_freeze_{_sha256_file(protocol_path)[:12]}"
    spec = importlib.util.spec_from_file_location(name, protocol_path)
    if spec is None or spec.loader is None:
        raise ProtocolFreezeError(f"cannot import runtime protocol: {protocol_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise ProtocolFreezeError(f"runtime protocol import failed: {exc}") from exc
    finally:
        sys.modules.pop(name, None)
    return module


def _require_equal(label: str, actual: Any, expected: Any) -> None:
    if actual != expected:
        raise ProtocolFreezeError(f"{label}={actual!r}, expected {expected!r}")


def _multinomial_probability(counts: tuple[int, int, int]) -> Fraction:
    none_count, mem_count, fwd_count = counts
    coefficient = math.factorial(16) // (
        math.factorial(none_count) * math.factorial(fwd_count) * math.factorial(mem_count)
    )
    return (
        coefficient
        * FORMATION_DISTRIBUTION["NONE"] ** none_count
        * FORMATION_DISTRIBUTION["MEM_ONLY"] ** mem_count
        * FORMATION_DISTRIBUTION["FWD"] ** fwd_count
    )


def exact_multinomial_acceptance_region() -> dict[str, Any]:
    """Return the frozen >=95% highest-probability region, including ties."""

    rows: list[tuple[tuple[int, int, int], Fraction]] = []
    for none_count in range(17):
        for mem_count in range(17 - none_count):
            fwd_count = 16 - none_count - mem_count
            counts = (none_count, mem_count, fwd_count)
            rows.append((counts, _multinomial_probability(counts)))
    rows.sort(key=lambda item: (-item[1], item[0]))
    target = Fraction(19, 20)
    coverage = Fraction(0, 1)
    boundary: Fraction | None = None
    for _counts, probability in rows:
        coverage += probability
        boundary = probability
        if coverage >= target:
            break
    if boundary is None:
        raise ProtocolFreezeError("cannot construct multinomial acceptance region")
    accepted_rows = [(counts, probability) for counts, probability in rows if probability >= boundary]
    accepted_coverage = sum((probability for _counts, probability in accepted_rows), Fraction(0, 1))
    accepted = sorted(counts for counts, _probability in accepted_rows)
    return {
        "n": 16,
        "category_order": ["NONE", "MEM_ONLY", "FWD"],
        "probabilities": {
            name: {
                "decimal": f"{float(probability):.9f}".rstrip("0").rstrip("."),
                "fraction": f"{probability.numerator}/{probability.denominator}",
            }
            for name, probability in FORMATION_DISTRIBUTION.items()
        },
        "algorithm": (
            "enumerate all triples summing to 16; compute exact rational multinomial probability; "
            "sort probability descending then tuple ascending; accumulate to >=19/20; include every "
            "tuple tied at the boundary probability"
        ),
        "accepted_tuples": [list(counts) for counts in accepted],
        "accepted_tuple_count": len(accepted),
        "coverage": {
            "decimal": format(float(accepted_coverage), ".17g"),
            "fraction": f"{accepted_coverage.numerator}/{accepted_coverage.denominator}",
        },
        "boundary_probability": {
            "decimal": format(float(boundary), ".17g"),
            "fraction": f"{boundary.numerator}/{boundary.denominator}",
        },
    }


def _expected_master(kind: str, slot: int) -> int:
    return _sha256_uint64(EXPECTED_BATCH_ID, f"{kind}-MASTER", slot)


def _certificate_digest(certificates: Mapping[str, Mapping[str, Any]]) -> str:
    exact = {
        name: {"u64": value["u64"], "hex": value["hex"], "key": value["key"]}
        for name, value in sorted(certificates.items())
    }
    return _sha256_json(exact)


def _validate_arm_matrix(module: Any) -> dict[str, Any]:
    arms = getattr(module, "R_ARMS", None)
    if not isinstance(arms, Mapping):
        raise ProtocolFreezeError("R_ARMS must be a mapping")
    _require_equal("R arm count", len(arms), EXPECTED_R_ARMS)
    runtime_edges = tuple(dict(edge) for edge in getattr(module, "COMPARISON_EDGES", ()))
    _require_equal("comparison edge definitions", runtime_edges, EXPECTED_COMPARISON_EDGES)
    required_pairs = tuple((edge["left"], edge["right"]) for edge in EXPECTED_COMPARISON_EDGES)
    missing = sorted({arm for pair in required_pairs for arm in pair} - set(arms))
    if missing:
        raise ProtocolFreezeError(f"R arm matrix is missing: {missing}")
    if arms["R-CUE"].get("gate") != "MEM_ONLY" or arms["R-OCC"].get("gate") != "MEM_ONLY":
        raise ProtocolFreezeError("CF-15R arms must use the MEM_ONLY gate")
    if arms["R-CUE"].get("family") != "CF-15R" or arms["R-OCC"].get("family") != "CF-15R":
        raise ProtocolFreezeError("CF-15R family identity drifted")
    label_arms = {name for name, config in arms.items() if config.get("family") == "AB-LABEL-02"}
    _require_equal("AB-LABEL-02 arms", label_arms, {"L-OFF", "L-ON", "L-RENAME", "L-PRESENT"})
    return {
        "arms": {name: dict(config) for name, config in arms.items()},
        "arm_count_per_block": len(arms),
        "pair_edges": [list(pair) for pair in required_pairs],
        "pair_edges_per_cell": len(required_pairs),
        "pair_edge_total": EXPECTED_F_SLOTS * EXPECTED_R_TAPES * len(EXPECTED_BLOCKS) * len(required_pairs),
    }


def _validate_logs(module: Any) -> dict[str, Any]:
    formal = list(module.expected_log_entries())
    negative = list(module.negative_log_entries())
    _require_equal("formal expected-log count", len(formal), EXPECTED_F_LOGS + EXPECTED_R_LOGS)
    _require_equal("negative expected-log count", len(negative), EXPECTED_E4_LOGS)
    all_rows = formal + negative
    run_ids = [row.get("run_id") for row in all_rows]
    log_paths = [row.get("log_path") for row in all_rows]
    if len(set(run_ids)) != len(run_ids) or None in run_ids:
        raise ProtocolFreezeError("expected-log run IDs are missing or duplicated")
    if len(set(log_paths)) != len(log_paths) or None in log_paths:
        raise ProtocolFreezeError("expected-log paths are missing or duplicated")
    f_count = sum("/DH-PILOT-02-F/" in f"/{path}" for path in log_paths)
    r_count = sum("/DH-PILOT-02-R/" in f"/{path}" for path in log_paths)
    e4_count = sum("/E4-NEGATIVE-GATES/" in f"/{path}" for path in log_paths)
    _require_equal("F raw logs", f_count, EXPECTED_F_LOGS)
    _require_equal("R raw logs", r_count, EXPECTED_R_LOGS)
    _require_equal("E4 raw logs", e4_count, EXPECTED_E4_LOGS)
    _require_equal("raw log total", len(all_rows), EXPECTED_RAW_LOGS)
    comparisons = list(module.expected_comparison_entries())
    _require_equal("comparison entry count", len(comparisons), EXPECTED_PAIR_EDGES)
    comparison_ids = [row.get("comparison_id") for row in comparisons]
    if len(set(comparison_ids)) != len(comparison_ids) or None in comparison_ids:
        raise ProtocolFreezeError("comparison IDs are missing or duplicated")
    for row in comparisons:
        block = row.get("physical_block")
        if block not in EXPECTED_BLOCKS:
            raise ProtocolFreezeError(f"comparison has an unknown physical block: {block!r}")
        prefix = f"F{int(row['slot']):02d}-R{int(row['tape_index']):02d}-{block}-"
        if not str(row.get("left_run_id", "")).startswith(prefix) or not str(row.get("right_run_id", "")).startswith(prefix):
            raise ProtocolFreezeError("comparison attempts to pair across slot, tape, or physical block")
    return {
        "formation": f_count,
        "confirmation_superset": r_count,
        "negative_gates": e4_count,
        "total": len(all_rows),
        "entries": all_rows,
        "run_id_order_sha256": _sha256_json(run_ids),
        "log_path_order_sha256": _sha256_json(log_paths),
        "comparison_count": len(comparisons),
        "comparison_entries": comparisons,
        "comparison_order_sha256": _sha256_json(comparisons),
    }


def _validate_random_conditions(module: Any) -> dict[str, Any]:
    f_certificates: dict[str, dict[str, Any]] = {}
    r_certificates: dict[str, dict[str, Any]] = {}
    expected_f_masters = tuple(_expected_master("F", slot) for slot in range(EXPECTED_F_SLOTS))
    expected_r_masters = tuple(_expected_master("R", slot) for slot in range(EXPECTED_R_TAPES))
    _require_equal("F master SHA derivation", tuple(module.F_MASTERS), expected_f_masters)
    _require_equal("R master SHA derivation", tuple(module.R_MASTERS), expected_r_masters)
    _require_equal("F seed compatibility values", tuple(module.F_SEEDS), expected_f_masters)
    _require_equal("R tape compatibility values", tuple(module.R_TAPES), expected_r_masters)

    for slot, master in enumerate(expected_f_masters):
        actual = module.f_random_condition_certificates(slot, master)
        expected: dict[str, dict[str, Any]] = {}
        for tick in range(1, 5):
            for purpose in EXPECTED_F_PURPOSES:
                name = f"tick_{tick}.{purpose}"
                expected[name] = _scalar_certificate(EXPECTED_BATCH_ID, "F", slot, master, tick, purpose)
        _require_equal(f"F scalar certificates slot {slot}", actual, expected)
        for name, certificate in expected.items():
            f_certificates[f"F.slot_{slot:02d}.{name}"] = certificate

    for slot in range(EXPECTED_F_SLOTS):
        for tape_index, master in enumerate(expected_r_masters):
            for block in EXPECTED_BLOCKS:
                actual = module.r_random_condition_certificates(slot, tape_index, master, block)
                expected = {
                    purpose: _scalar_certificate(
                        EXPECTED_BATCH_ID, "R", slot, tape_index, master, block, purpose
                    )
                    for purpose in EXPECTED_R_PURPOSES
                }
                _require_equal(
                    f"R scalar certificates slot {slot}/tape {tape_index}/{block}", actual, expected
                )
                for name, certificate in expected.items():
                    key = f"R.slot_{slot:02d}.tape_{tape_index:02d}.{block}.{name}"
                    r_certificates[key] = certificate

    _require_equal("F random scalar count", len(f_certificates), EXPECTED_F_SCALARS)
    _require_equal("R random scalar count", len(r_certificates), EXPECTED_R_SCALARS)
    _require_equal(
        "complete random scalar count",
        len(f_certificates) + len(r_certificates),
        EXPECTED_RANDOM_SCALARS,
    )
    named = module.named_random_conditions()
    _require_equal("runtime named scalar count", len(named), EXPECTED_RANDOM_SCALARS)
    exact_floats = {
        name: certificate["u64"] / float(1 << 64)
        for name, certificate in {**f_certificates, **r_certificates}.items()
    }
    _require_equal("runtime named scalar values", named, exact_floats)
    return {
        "master_derivation": "uint64_be(SHA256(batch_id|<F-or-R>-MASTER|slot)[0:8])",
        "f_master_count": len(expected_f_masters),
        "r_master_count": len(expected_r_masters),
        "f_master_certificates": [
            {"slot": slot, "u64": master, "hex": f"{master:016x}"}
            for slot, master in enumerate(expected_f_masters)
        ],
        "r_master_certificates": [
            {"slot": slot, "u64": master, "hex": f"{master:016x}"}
            for slot, master in enumerate(expected_r_masters)
        ],
        "scalar_certificate_shape": ["u64", "hex", "float", "key"],
        "f_scalars": len(f_certificates),
        "r_scalars": len(r_certificates),
        "total_scalars": len(f_certificates) + len(r_certificates),
        "named_scalar_certificates": {**f_certificates, **r_certificates},
        "f_scalar_certificate_sha256": _certificate_digest(f_certificates),
        "r_scalar_certificate_sha256": _certificate_digest(r_certificates),
        "all_scalar_certificate_sha256": _certificate_digest({**f_certificates, **r_certificates}),
    }


def build_protocol_snapshot(protocol_path: Path) -> dict[str, Any]:
    module = _load_protocol(protocol_path)
    _require_equal("batch ID", getattr(module, "BATCH_ID", None), EXPECTED_BATCH_ID)
    _require_equal("F slot count", getattr(module, "F_SLOT_COUNT", None), EXPECTED_F_SLOTS)
    _require_equal("R tape count", getattr(module, "R_TAPE_COUNT", None), EXPECTED_R_TAPES)
    _require_equal("F arms", tuple(getattr(module, "F_ARMS", ())), EXPECTED_F_ARMS)
    _require_equal("physical blocks", tuple(getattr(module, "PHYSICAL_BLOCKS", ())), EXPECTED_BLOCKS)
    configs = getattr(module, "PHYSICAL_BLOCK_CONFIGS", None)
    if not isinstance(configs, Mapping) or tuple(configs) != EXPECTED_BLOCKS:
        raise ProtocolFreezeError("physical block configurations do not match the frozen order")
    _require_equal("negative gate IDs", tuple(getattr(module, "NEGATIVE_GATES", ())), EXPECTED_NEGATIVES)
    _require_equal(
        "formation thresholds", dict(getattr(module, "FORMATION_THRESHOLDS", {})), EXPECTED_FORMATION_THRESHOLDS
    )
    _require_equal(
        "settlement thresholds", dict(getattr(module, "SETTLEMENT_THRESHOLDS", {})), EXPECTED_SETTLEMENT_THRESHOLDS
    )
    _require_equal("F random purposes", tuple(getattr(module, "F_RANDOM_PURPOSES", ())), EXPECTED_F_PURPOSES)
    _require_equal("R random purposes", tuple(getattr(module, "R_RANDOM_PURPOSES", ())), EXPECTED_R_PURPOSES)

    arm_matrix = _validate_arm_matrix(module)
    _require_equal("pair edge total", arm_matrix["pair_edge_total"], EXPECTED_PAIR_EDGES)
    logs = _validate_logs(module)
    random_conditions = _validate_random_conditions(module)
    distribution = exact_multinomial_acceptance_region()
    runtime_categories = tuple(getattr(module, "FORMATION_DISTRIBUTION_MODEL", {}).get("categories", ()))
    _require_equal("runtime formation category order", runtime_categories, ("NONE", "MEM_ONLY", "FWD"))
    runtime_probabilities = getattr(module, "FORMATION_DISTRIBUTION_PROBABILITIES", {})
    for category, exact in FORMATION_DISTRIBUTION.items():
        actual = runtime_probabilities.get(category)
        if not isinstance(actual, (int, float)) or abs(float(actual) - float(exact)) > 1e-15:
            raise ProtocolFreezeError(
                f"runtime formation probability {category}={actual!r}, expected {float(exact)!r}"
            )
    accepted_exact_runtime_order = {
        tuple(row) for row in distribution["accepted_tuples"]
    }
    _require_equal(
        "runtime 95% formation acceptance tuples",
        set(tuple(row) for row in getattr(module, "FORMATION_ACCEPTANCE_TUPLES_95", ())),
        accepted_exact_runtime_order,
    )
    _require_equal(
        "runtime formation acceptance algorithm",
        getattr(module, "FORMATION_ACCEPTANCE_ALGORITHM", None),
        "exact_multinomial_highest_density_95_percent_include_cutoff_ties",
    )
    core = {
        "schema_version": "mcsk-dh-pilot-02.protocol-snapshot.v1",
        "batch_id": EXPECTED_BATCH_ID,
        "source": {
            "path": _portable_path(protocol_path),
            "sha256": _sha256_file(protocol_path),
            "read_only_import": True,
            "engine_imported": False,
            "formal_results_read": False,
        },
        "matrix": {
            "f_slots": EXPECTED_F_SLOTS,
            "f_arms": list(EXPECTED_F_ARMS),
            "r_tapes": EXPECTED_R_TAPES,
            "physical_blocks": {name: dict(configs[name]) for name in EXPECTED_BLOCKS},
            **arm_matrix,
        },
        "negative_gate_ids": list(EXPECTED_NEGATIVES),
        "expected_logs": logs,
        "random_conditions": random_conditions,
        "thresholds": {
            "formation": dict(EXPECTED_FORMATION_THRESHOLDS),
            "settlement": dict(EXPECTED_SETTLEMENT_THRESHOLDS),
        },
        "formation_distribution": distribution,
        "integrity": {
            "formal_results_may_not_tune_protocol": True,
            "arms_and_labels_excluded_from_random_keys": True,
            "physical_block_included_in_r_random_keys": True,
            "write_once_required": True,
        },
    }
    core["snapshot_payload_sha256"] = _sha256_json(core)
    return core


def write_once(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = _canonical_json_bytes(value)
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    except FileExistsError as exc:
        raise ProtocolFreezeError(f"refusing to overwrite frozen protocol output: {path}") from exc
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        path.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    except Exception:
        path.unlink(missing_ok=True)
        raise


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=DEFAULT_PROTOCOL.as_posix(), help="runtime protocol module")
    parser.add_argument("--output", help="optional write-once JSON snapshot; omit to print only")
    parser.add_argument("--summary", action="store_true", help="print only counts and snapshot hash")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    protocol_path = Path(args.protocol).resolve()
    try:
        snapshot = build_protocol_snapshot(protocol_path)
        if args.output:
            write_once(Path(args.output).resolve(), snapshot)
        if args.summary:
            output: Any = {
                "status": "PASS",
                "batch_id": snapshot["batch_id"],
                "f_slots": snapshot["matrix"]["f_slots"],
                "r_tapes": snapshot["matrix"]["r_tapes"],
                "blocks": len(snapshot["matrix"]["physical_blocks"]),
                "r_arms_per_block": snapshot["matrix"]["arm_count_per_block"],
                "negative_gates": len(snapshot["negative_gate_ids"]),
                "raw_logs": snapshot["expected_logs"]["total"],
                "pair_edges": snapshot["matrix"]["pair_edge_total"],
                "random_scalars": snapshot["random_conditions"]["total_scalars"],
                "accepted_formation_tuples": snapshot["formation_distribution"]["accepted_tuple_count"],
                "formation_coverage": snapshot["formation_distribution"]["coverage"],
                "snapshot_payload_sha256": snapshot["snapshot_payload_sha256"],
            }
        else:
            output = snapshot
    except ProtocolFreezeError as exc:
        print(f"FAIL protocol freeze: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
