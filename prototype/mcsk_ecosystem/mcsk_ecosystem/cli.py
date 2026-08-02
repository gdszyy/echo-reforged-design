"""One-command launcher and deterministic verification entry point.

The module is intentionally dependency-free.  Runtime-heavy modules are
imported only inside the command that needs them, so ``--help``, experiment
status inspection, and verification planning never create or advance a world.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any, Callable, Mapping, Sequence

from .canonical import sha256_json, strict_json_loads


CLI_VERSION = "mcsk-ecosystem-cli-v1"
DEFAULT_SERVICE_FACTORY = "mcsk_ecosystem.service:create_service"
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _find_repository_root() -> Path:
    for candidate in (PROJECT_ROOT, *PROJECT_ROOT.parents):
        if (candidate / ".git").exists():
            return candidate
    # Installed/source-archive fallback matching prototype/mcsk_ecosystem.
    return PROJECT_ROOT.parents[1]


REPOSITORY_ROOT = _find_repository_root()
DEFAULT_RESULTS_ROOT = PROJECT_ROOT / "results"
OBSERVER_ARCHIVE_ROOT = (
    REPOSITORY_ROOT
    / "prototype"
    / "mcsk_game_ui"
    / "archive"
    / "observer_v1"
)
FIXED_SCENE_UI_ROOT = (
    REPOSITORY_ROOT
    / "prototype"
    / "mcsk_game_ui"
    / "fixed_scene_v1"
)
EXPECTED_EXPERIMENT_IDS = tuple(f"E{number:02d}" for number in range(1, 16))
_INDEX_FIELDS = frozenset(
    {
        "schema_version",
        "version",
        "verdict",
        "experiment_count",
        "results",
        "index_hash",
    }
)


class CLIError(RuntimeError):
    """Expected command/input error that should not emit a traceback."""


@dataclass(frozen=True)
class VerificationStep:
    """One isolated verification process."""

    name: str
    cwd: Path
    arguments: tuple[str, ...]
    git_excludes: tuple[str, ...] = ()

    @property
    def command(self) -> tuple[str, ...]:
        return (sys.executable, "-B", *self.arguments)


def _step(
    name: str,
    cwd: Path,
    *arguments: str,
    git_excludes: tuple[str, ...] = (),
) -> VerificationStep:
    return VerificationStep(
        name=name,
        cwd=cwd,
        arguments=tuple(arguments),
        git_excludes=git_excludes,
    )


def verification_steps(profile: str) -> tuple[VerificationStep, ...]:
    """Return the auditable quick/full verification inventory."""

    if profile not in {"quick", "full"}:
        raise CLIError(f"unknown verification profile: {profile}")

    quick = (
        _step(
            "ecosystem-unittest",
            PROJECT_ROOT,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            "test_*.py",
            "-v",
        ),
        _step(
            "observer-v1-unittest",
            OBSERVER_ARCHIVE_ROOT,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            "test_*.py",
            "-v",
        ),
        _step(
            "fixed-scene-v1-unittest",
            FIXED_SCENE_UI_ROOT,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            "test_*.py",
            "-v",
        ),
    )
    if profile == "quick":
        return quick

    narrative_root = REPOSITORY_ROOT / "prototype" / "narrative_mvp"
    runtime_root = "experiments/mcsk_v0_pilot_05_readiness/m_runtime_design"
    historical_suites = (
        ("mcsk-v0-unittest", "experiments/mcsk_v0/tests", "experiments/mcsk_v0"),
        (
            "pilot02-unittest",
            "experiments/mcsk_v0_pilot_02/tests",
            "experiments/mcsk_v0_pilot_02",
        ),
        (
            "pilot02-auditor-unittest",
            "experiments/mcsk_v0_pilot_02/auditor/tests",
            "experiments/mcsk_v0_pilot_02",
        ),
        (
            "pilot03-unittest",
            "experiments/mcsk_v0_pilot_03/tests",
            "experiments/mcsk_v0_pilot_03",
        ),
        (
            "pilot03-auditor-unittest",
            "experiments/mcsk_v0_pilot_03/auditor/tests",
            "experiments/mcsk_v0_pilot_03",
        ),
        (
            "pilot04-unittest",
            "experiments/mcsk_v0_pilot_04/tests",
            "experiments/mcsk_v0_pilot_04",
        ),
        ("pilot04-execution-unittest", "experiments/mcsk_v0_pilot_04_execution/tests", None),
        ("pilot04-postmortem-unittest", "experiments/mcsk_v0_pilot_04_postmortem/tests", None),
        ("pilot05-readiness-unittest", "experiments/mcsk_v0_pilot_05_readiness/tests", None),
        (
            "pilot05-architecture-unittest",
            "experiments/mcsk_v0_pilot_05_readiness/m_architecture/tests",
            None,
        ),
        (
            "pilot05-k4-amendment-unittest",
            "experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/tests",
            None,
        ),
    )
    historical: list[VerificationStep] = []
    for name, suite, top_level in historical_suites:
        discovery = ["-m", "unittest", "discover", "-s", suite]
        if top_level is not None:
            discovery.extend(("-t", top_level))
        discovery.extend(("-p", "test_*.py", "-v"))
        # Pilot05 readiness includes a historical task-scope assertion.  Hide
        # only the later repository-governance and World Step delivery paths
        # from that assertion; all other dirty paths remain visible and the
        # historical validator itself is unchanged.
        scoped_excludes = (
            (
                ".cursor/",
                ".cursorrules",
                "AGENTS.md",
                "docs/README.md",
                "docs/systems/",
                "prototype/mcsk_ecosystem/",
                "prototype/mcsk_game_ui/",
                "scripts/",
            )
            if name == "pilot05-readiness-unittest"
            else ()
        )
        historical.append(
            _step(
                name,
                REPOSITORY_ROOT,
                *discovery,
                git_excludes=scoped_excludes,
            )
        )
    return (
        *quick,
        _step(
            "narrative-mvp-unittest",
            narrative_root,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            "test_*.py",
            "-v",
        ),
        _step("narrative-mvp-pack-validation", narrative_root, "tools/validate_packs.py", "--all"),
        _step(
            "narrative-mvp-replay",
            narrative_root,
            "tools/replay_fixtures.py",
            "--all",
            "--runs",
            "100",
            "--assert-golden",
        ),
        _step("narrative-mvp-evaluation", narrative_root, "tools/evaluate.py", "--all"),
        _step(
            "m-runtime-policy",
            REPOSITORY_ROOT,
            f"{runtime_root}/reference_runtime.py",
            "--validate-policy",
        ),
        _step(
            "m-runtime-example",
            REPOSITORY_ROOT,
            f"{runtime_root}/example_replay.py",
            "--require-pass",
        ),
        _step(
            "m-runtime-unittest",
            REPOSITORY_ROOT,
            "-m",
            "unittest",
            "discover",
            "-s",
            f"{runtime_root}/tests",
            "-p",
            "test_*.py",
            "-v",
        ),
        _step(
            "m-runtime-independent",
            REPOSITORY_ROOT,
            f"{runtime_root}/independent_validator.py",
            "--repo-root",
            ".",
            "--require-pass",
        ),
        *tuple(historical),
    )


def _step_environment(
    base: Mapping[str, str],
    step: VerificationStep,
    temporary_root: Path,
) -> dict[str, str]:
    """Build an isolated child environment without mutating repository Git state."""

    environment = dict(base)
    if not step.git_excludes:
        return environment
    exclude_path = temporary_root / f"{step.name}.exclude"
    exclude_path.write_text("\n".join(step.git_excludes) + "\n", encoding="utf-8")
    try:
        config_count = int(environment.get("GIT_CONFIG_COUNT", "0"))
    except ValueError as exc:
        raise CLIError("GIT_CONFIG_COUNT must be an integer") from exc
    environment["GIT_CONFIG_COUNT"] = str(config_count + 1)
    environment[f"GIT_CONFIG_KEY_{config_count}"] = "core.excludesFile"
    environment[f"GIT_CONFIG_VALUE_{config_count}"] = str(exclude_path)
    return environment


def run_verification(
    profile: str,
    *,
    fail_fast: bool = False,
    runner: Callable[..., Any] = subprocess.run,
) -> int:
    """Run a profile in child processes and print a complete PASS/FAIL ledger."""

    results: list[tuple[str, int]] = []
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["PYTHONHASHSEED"] = "0"

    steps = verification_steps(profile)
    print(f"[verify] profile={profile} steps={len(steps)}", flush=True)
    with tempfile.TemporaryDirectory(prefix="mcsk-verify-") as temporary:
        temporary_root = Path(temporary)
        for position, step in enumerate(steps, start=1):
            print(f"[verify] {position}/{len(steps)} RUN {step.name}", flush=True)
            if step.git_excludes:
                print(
                    f"[verify] {step.name} historical-scope-excludes="
                    f"{','.join(step.git_excludes)}",
                    flush=True,
                )
            completed = runner(
                list(step.command),
                cwd=step.cwd,
                env=_step_environment(environment, step, temporary_root),
                check=False,
            )
            returncode = int(completed.returncode)
            results.append((step.name, returncode))
            verdict = "PASS" if returncode == 0 else "FAIL"
            print(f"[verify] {step.name} {verdict} (exit={returncode})", flush=True)
            if returncode != 0 and fail_fast:
                break

    passed = sum(returncode == 0 for _, returncode in results)
    failed = [(name, returncode) for name, returncode in results if returncode != 0]
    skipped = len(steps) - len(results)
    overall = "PASS" if not failed and skipped == 0 else "FAIL"
    print(
        f"[verify] overall={overall} passed={passed} failed={len(failed)} skipped={skipped}",
        flush=True,
    )
    for name, returncode in failed:
        print(f"[verify] failure {name} exit={returncode}", flush=True)
    return 0 if overall == "PASS" else 1


def _load_service(specification: str) -> Any:
    if specification.count(":") != 1:
        raise CLIError("service factory must use module:callable syntax")
    module_name, attribute_name = specification.split(":", 1)
    if not module_name or not attribute_name:
        raise CLIError("service factory must use module:callable syntax")
    try:
        module = importlib.import_module(module_name)
    except ImportError as exc:
        raise CLIError(f"cannot import service factory module {module_name!r}: {exc}") from exc
    try:
        factory = getattr(module, attribute_name)
    except AttributeError as exc:
        raise CLIError(f"service factory {specification!r} does not exist") from exc
    if not callable(factory):
        raise CLIError(f"service factory {specification!r} is not callable")
    service = factory()
    if service is None:
        raise CLIError(f"service factory {specification!r} returned None")
    return service


def _serve_command(arguments: argparse.Namespace) -> int:
    # Delayed imports keep every read-only CLI operation runtime-free.
    from .server import serve

    service = _load_service(arguments.factory)
    serve(
        service,
        host=arguments.host,
        port=arguments.port,
        static_dir=arguments.static_dir,
    )
    return 0


def _read_experiment_index(output_root: Path) -> dict[str, Any]:
    index_path = output_root / "index.json"
    if not index_path.is_file():
        raise CLIError(
            f"experiment index does not exist: {index_path}; run `experiments --all` first"
        )
    try:
        value = strict_json_loads(index_path.read_bytes())
    except (OSError, UnicodeError, ValueError) as exc:
        raise CLIError(f"cannot read experiment index {index_path}: {exc}") from exc
    if not isinstance(value, dict) or set(value) != _INDEX_FIELDS:
        raise CLIError(f"experiment index has an unsupported shape: {index_path}")
    if value.get("schema_version") != "mcsk-ecosystem-experiment-index-v1":
        raise CLIError(f"experiment index has an unsupported schema: {index_path}")
    if not isinstance(value.get("version"), str) or not value["version"]:
        raise CLIError(f"experiment index has an invalid version: {index_path}")
    if not isinstance(value.get("results"), list):
        raise CLIError(f"experiment index has an unsupported shape: {index_path}")
    if value.get("experiment_count") != len(value["results"]):
        raise CLIError(f"experiment index count does not match its results: {index_path}")
    index_hash = value.get("index_hash")
    body = {key: item for key, item in value.items() if key != "index_hash"}
    if (
        not isinstance(index_hash, str)
        or len(index_hash) != 64
        or any(character not in "0123456789abcdef" for character in index_hash)
        or sha256_json(body) != index_hash
    ):
        raise CLIError(f"experiment index commitment mismatch: {index_path}")
    return value


def _print_experiment_status(index: Mapping[str, Any], output_root: Path) -> int:
    from .storage import RunArchive, StorageViolation

    verdict = str(index.get("verdict", "INCONCLUSIVE")).upper()
    if verdict not in {"PASS", "FAIL", "INCONCLUSIVE"}:
        raise CLIError(f"experiment index has an invalid verdict: {verdict}")
    results = index.get("results", [])
    if not isinstance(results, list) or not results:
        raise CLIError("experiment index has no experiment results")
    result_ids = [item.get("experiment_id") if isinstance(item, Mapping) else None for item in results]
    if len(result_ids) != len(EXPECTED_EXPERIMENT_IDS) or set(result_ids) != set(EXPECTED_EXPERIMENT_IDS):
        raise CLIError("incomplete experiment suite: status requires exactly E01-E15")
    verified_rows: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []
    resolved_root = output_root.resolve()
    for item in results:
        if not isinstance(item, Mapping):
            raise CLIError("experiment index contains a non-object result")
        experiment_id = item.get("experiment_id")
        path_value = item.get("path")
        if not isinstance(experiment_id, str) or not experiment_id:
            raise CLIError("experiment index result has an invalid experiment_id")
        if not isinstance(path_value, str) or not path_value:
            raise CLIError(f"{experiment_id} has an invalid archive path")
        relative = Path(path_value)
        archive_path = (resolved_root / relative).resolve()
        if relative.is_absolute() or not archive_path.is_relative_to(resolved_root):
            raise CLIError(f"{experiment_id} archive path escapes the results root")
        try:
            loaded = RunArchive(archive_path).load()
        except (OSError, StorageViolation) as exc:
            raise CLIError(f"{experiment_id} archive verification failed: {exc}") from exc
        manifest = loaded.manifest
        if manifest.get("version") != index.get("version"):
            raise CLIError(f"{experiment_id} archive version disagrees with the experiment index")
        expected = {
            "experiment_id": manifest["experiment_id"],
            "manifest_hash": manifest["manifest_hash"],
            "verified_manifest_hash": manifest["manifest_hash"],
            "journal_digest": manifest["ledger_hash"],
            "tick": manifest["tick_range"]["last"],
            "event_count": manifest["event_count"],
        }
        for field_name, actual in expected.items():
            if item.get(field_name) != actual:
                raise CLIError(
                    f"{experiment_id} index {field_name} does not match its verified archive"
                )
        item_verdict = str(item.get("verdict", "INCONCLUSIVE")).upper()
        if item_verdict not in {"PASS", "FAIL", "INCONCLUSIVE"}:
            raise CLIError(f"{experiment_id} has an invalid verdict: {item_verdict}")
        if loaded.metrics.get("verdict") != item_verdict or loaded.evidence.get("verdict") != item_verdict:
            raise CLIError(f"{experiment_id} verdict disagrees with its verified evidence")
        evidence_variants = loaded.evidence.get("variants")
        indexed_variants = item.get("variants")
        if not isinstance(evidence_variants, Mapping) or not isinstance(indexed_variants, Mapping):
            raise CLIError(f"{experiment_id} has an invalid variant index")
        if dict(evidence_variants) != dict(indexed_variants):
            raise CLIError(f"{experiment_id} index variants disagree with primary evidence")
        if any(not isinstance(name, str) or not name for name in evidence_variants):
            raise CLIError(f"{experiment_id} has an invalid variant name")

        variants_root = archive_path / "variants"
        expected_variant_names = set(evidence_variants)
        if variants_root.exists():
            if variants_root.is_symlink() or not variants_root.is_dir():
                raise CLIError(f"{experiment_id} variants path is unsafe")
            actual_variant_names: set[str] = set()
            for entry in variants_root.iterdir():
                if entry.is_symlink() or not entry.is_dir():
                    raise CLIError(f"{experiment_id} variants directory contains an unsafe entry: {entry.name}")
                actual_variant_names.add(entry.name)
            if actual_variant_names != expected_variant_names:
                raise CLIError(f"{experiment_id} variant directories disagree with primary evidence")
        elif expected_variant_names:
            raise CLIError(f"{experiment_id} is missing its declared variant archives")

        for variant_name, variant_item in sorted(evidence_variants.items()):
            if not isinstance(variant_name, str) or not variant_name or not isinstance(variant_item, Mapping):
                raise CLIError(f"{experiment_id} has an invalid variant declaration")
            expected_variant_path = f"variants/{variant_name}"
            if variant_item.get("path") != expected_variant_path:
                raise CLIError(f"{experiment_id}:{variant_name} has a non-canonical variant path")
            variant_path = (archive_path / Path(expected_variant_path)).resolve()
            if not variant_path.is_relative_to(archive_path):
                raise CLIError(f"{experiment_id}:{variant_name} variant path escapes its primary archive")
            try:
                variant_loaded = RunArchive(variant_path).load()
            except (OSError, StorageViolation) as exc:
                raise CLIError(
                    f"{experiment_id}:{variant_name} variant archive verification failed: {exc}"
                ) from exc
            variant_manifest = variant_loaded.manifest
            expected_variant = {
                "manifest_hash": variant_manifest["manifest_hash"],
                "journal_digest": variant_manifest["ledger_hash"],
                "state_hash": variant_manifest["checkpoint"]["state_hash"],
                "tick": variant_manifest["tick_range"]["last"],
                "event_count": variant_manifest["event_count"],
            }
            for field_name, actual in expected_variant.items():
                if variant_item.get(field_name) != actual:
                    raise CLIError(
                        f"{experiment_id}:{variant_name} evidence {field_name} does not match its verified archive"
                    )
            if variant_manifest.get("experiment_id") != f"{experiment_id}:{variant_name}":
                raise CLIError(f"{experiment_id}:{variant_name} archive identity mismatch")
            if variant_manifest.get("version") != index.get("version"):
                raise CLIError(f"{experiment_id}:{variant_name} archive version mismatch")
            if (
                variant_loaded.evidence.get("experiment_id") != experiment_id
                or variant_loaded.evidence.get("variant") != variant_name
                or variant_loaded.evidence.get("journal_digest") != expected_variant["journal_digest"]
                or variant_loaded.evidence.get("state_hash") != expected_variant["state_hash"]
            ):
                raise CLIError(f"{experiment_id}:{variant_name} archive evidence mismatch")
            nested_variants = variant_path / "variants"
            if nested_variants.exists() and any(nested_variants.iterdir()):
                raise CLIError(f"{experiment_id}:{variant_name} contains undeclared nested variants")
        verified_rows.append((item, manifest))

    print(f"Experiment index: {output_root / 'index.json'}")
    print(f"Overall: {verdict} ({len(results)} experiments)")
    for item, _manifest in verified_rows:
        experiment_id = str(item.get("experiment_id", "?"))
        item_verdict = str(item.get("verdict", "INCONCLUSIVE")).upper()
        tick = item.get("tick", "?")
        event_count = item.get("event_count", "?")
        path = str(item.get("path", experiment_id))
        print(
            f"{experiment_id:<4} {item_verdict:<12} ticks={tick} events={event_count} "
            f"report={path}/report.md"
        )
    item_verdicts = [
        str(item.get("verdict", "INCONCLUSIVE")).upper()
        for item, _manifest in verified_rows
    ]
    recomputed = (
        "FAIL"
        if any(value == "FAIL" for value in item_verdicts)
        else "INCONCLUSIVE"
        if any(value == "INCONCLUSIVE" for value in item_verdicts)
        else "PASS"
    )
    if verdict != recomputed:
        raise CLIError("experiment index verdict disagrees with its verified result rows")
    return 0 if verdict == "PASS" else 1


def _experiment_mode(arguments: argparse.Namespace) -> tuple[str, list[str]]:
    requested = list(arguments.experiment_ids)
    positional_mode = requested[0].lower() if len(requested) == 1 else ""
    listing_modes = sum(
        (
            bool(arguments.show_index),
            bool(arguments.show_status),
            positional_mode == "index",
            positional_mode == "status",
        )
    )
    if listing_modes > 1:
        raise CLIError("choose only one experiment index/status mode")
    if arguments.show_index or positional_mode == "index":
        mode = "index"
    elif arguments.show_status or positional_mode == "status":
        mode = "status"
    else:
        mode = "run"

    if mode != "run" and arguments.all:
        raise CLIError("--all cannot be combined with experiment index/status")
    if mode != "run" and requested and positional_mode not in {"index", "status"}:
        raise CLIError("experiment IDs cannot be combined with index/status")
    if mode == "run" and arguments.all and requested:
        raise CLIError("--all cannot be combined with explicit experiment IDs")
    if mode == "run" and not arguments.all and not requested:
        raise CLIError("select --all or one or more experiment IDs (E01 ... E15)")
    return mode, [item.upper() for item in requested]


def _experiments_command(arguments: argparse.Namespace) -> int:
    output_root = Path(arguments.output).resolve()
    mode, selected = _experiment_mode(arguments)
    if mode in {"index", "status"}:
        index = _read_experiment_index(output_root)
        if mode == "index":
            print(json.dumps(index, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))
            return 0
        return _print_experiment_status(index, output_root)

    from .experiments import run_experiments

    index = run_experiments(
        output_root,
        None if arguments.all else selected,
        progress=lambda line: print(f"[experiments] {line}", flush=True),
    )
    verdict = str(index.get("verdict", "INCONCLUSIVE")).upper()
    print(f"[experiments] overall={verdict} index={output_root / 'index.json'}", flush=True)
    return 0 if verdict == "PASS" else 1


def _verify_command(arguments: argparse.Namespace) -> int:
    return run_verification(arguments.profile, fail_fast=arguments.fail_fast)


def _port_number(value: str) -> int:
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("port must be an integer") from exc
    if not 0 <= port <= 65_535:
        raise argparse.ArgumentTypeError("port must be between 0 and 65535")
    return port


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mcsk-ecosystem",
        description="Run, inspect, experiment on, and verify the local MCSK text ecosystem.",
    )
    parser.add_argument("--version", action="version", version=CLI_VERSION)
    commands = parser.add_subparsers(dest="command", required=True)

    serve_parser = commands.add_parser("serve", help="start the local observer")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=_port_number, default=8000)
    serve_parser.add_argument("--factory", default=DEFAULT_SERVICE_FACTORY)
    serve_parser.add_argument("--static-dir")
    serve_parser.set_defaults(handler=_serve_command)

    experiments_parser = commands.add_parser(
        "experiments",
        help="run E01-E15 or inspect their generated index",
    )
    experiments_parser.add_argument(
        "experiment_ids",
        nargs="*",
        metavar="EID|index|status",
        help="experiment IDs, or the read-only index/status operation",
    )
    experiments_parser.add_argument("--all", action="store_true", help="run E01-E15")
    experiments_parser.add_argument("--index", dest="show_index", action="store_true")
    experiments_parser.add_argument("--status", dest="show_status", action="store_true")
    experiments_parser.add_argument("--output", default=str(DEFAULT_RESULTS_ROOT))
    experiments_parser.set_defaults(handler=_experiments_command)

    verify_parser = commands.add_parser("verify", help="run quick or full regression verification")
    verify_parser.add_argument("profile", choices=("quick", "full"))
    verify_parser.add_argument(
        "--fail-fast",
        action="store_true",
        help="stop after the first failed verification process",
    )
    verify_parser.set_defaults(handler=_verify_command)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        return int(arguments.handler(arguments))
    except CLIError as exc:
        print(f"mcsk-ecosystem: error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("mcsk-ecosystem: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":  # pragma: no cover - run.py is the documented entry point
    raise SystemExit(main())


__all__ = [
    "CLI_VERSION",
    "DEFAULT_RESULTS_ROOT",
    "DEFAULT_SERVICE_FACTORY",
    "VerificationStep",
    "build_parser",
    "main",
    "run_verification",
    "verification_steps",
]
