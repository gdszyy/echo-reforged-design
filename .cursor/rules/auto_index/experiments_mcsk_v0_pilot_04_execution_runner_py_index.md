# experiments/mcsk_v0_pilot_04_execution/runner.py 函数索引

> 确定性生成 | 总行数: 923 | 定义数: 43 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `GateViolation` | class | `class GateViolation(RuntimeError)` |  |
| `GateViolation.__init__` | method | `GateViolation.__init__(self, gate_id: str, detail: str) -> None` |  |
| `canonical_json` | function | `canonical_json(value: Any) -> str` |  |
| `rendered_json` | function | `rendered_json(value: Any) -> str` |  |
| `sha256_bytes` | function | `sha256_bytes(data: bytes) -> str` |  |
| `sha256_file` | function | `sha256_file(path: Path) -> str` |  |
| `sha256_json` | function | `sha256_json(value: Any) -> str` |  |
| `sha256_uint64` | function | `sha256_uint64(*parts: Any) -> int` |  |
| `unit_interval` | function | `unit_interval(u64: int) -> float` |  |
| `load_json` | function | `load_json(path: Path) -> dict[str, Any]` |  |
| `write_json` | function | `write_json(path: Path, value: Any) -> None` |  |
| `derive_master` | function | `derive_master(batch_id: str, kind: str, slot: int) -> int` |  |
| `formation_draw` | function | `formation_draw(batch_id: str, slot: int, tick: int, purpose: str) -> int` |  |
| `recall_vector` | function | `recall_vector(batch_id: str, slot: int, tape_index: int, purposes: Iterable[str]) -> dict[str, int]` |  |
| `shared_cell` | function | `shared_cell(design: Mapping[str, Any], slot: int, tape_index: int, physical: str, competition: str) -> dict[str, Any]` |  |
| `condition_matrix` | function | `condition_matrix(design: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `comparison_matrix` | function | `comparison_matrix(design: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `validate_prereg` | function | `validate_prereg(design: Mapping[str, Any], contract: Mapping[str, Any], *, verify_payload: bool=True) -> None` |  |
| `simulate_formation` | function | `simulate_formation(design: Mapping[str, Any], slot: int, arm: str) -> dict[str, Any]` |  |
| `validate_formation` | function | `validate_formation(record: Mapping[str, Any], design: Mapping[str, Any]) -> None` |  |
| `_candidate` | function | `_candidate(candidate_id: str, signature: str, category: str, parents: list[str], primitive: str, expected: str) -> dict[str, Any]` |  |
| `_q_parent` | function | `_q_parent(arm: str) -> str \| None` |  |
| `generate_candidates` | function | `generate_candidates(design: Mapping[str, Any], physical: str, competition: str, arm: str, entered: bool) -> tuple[list[dict[str, Any]], dict[str, Any]]` |  |
| `_candidate_projection` | function | `_candidate_projection(candidates: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]` |  |
| `_selection_projection` | function | `_selection_projection(selected: Mapping[str, Any] \| None) -> dict[str, Any] \| None` |  |
| `_settlement` | function | `_settlement(design: Mapping[str, Any], signature: str \| None, vector: Mapping[str, int]) -> str` |  |
| `simulate_recall` | function | `simulate_recall(design: Mapping[str, Any], slot: int, tape_index: int, physical: str, competition: str, arm: str, fwd_admitted: bool) -> dict[str, Any]` |  |
| `validate_record` | function | `validate_record(record: Mapping[str, Any], design: Mapping[str, Any]) -> None` |  |
| `compare_pair` | function | `compare_pair(left: Mapping[str, Any], right: Mapping[str, Any], edge: Mapping[str, Any], design: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_witness_metrics` | function | `validate_witness_metrics(left: Mapping[str, Any], right: Mapping[str, Any], metrics: Mapping[str, Any]) -> None` |  |
| `validate_role_partition` | function | `validate_role_partition(item: Mapping[str, Any]) -> None` |  |
| `classify_stratum` | function | `classify_stratum(item: Mapping[str, Any]) -> str` |  |
| `summarize_results` | function | `summarize_results(design: Mapping[str, Any], formation: list[dict[str, Any]], recall: list[dict[str, Any]]) -> dict[str, Any]` |  |
| `_write_jsonl` | function | `_write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None` |  |
| `_environment` | function | `_environment() -> dict[str, Any]` |  |
| `_git` | function | `_git(*args: str, binary: bool=False) -> str \| bytes` |  |
| `_git_sha256` | function | `_git_sha256(commit: str, path: str) -> str` |  |
| `verify_formal_guard` | function | `verify_formal_guard(runner_commit: str) -> dict[str, Any]` |  |
| `execute_design` | function | `execute_design(design: Mapping[str, Any], output_dir: Path, *, formal_binding: Mapping[str, Any] \| None=None, fault_after_recall: int \| None=None) -> dict[str, Any]` |  |
| `smoke_design` | function | `smoke_design() -> dict[str, Any]` |  |
| `execute_smoke` | function | `execute_smoke(output_dir: Path, *, fault_after_recall: int \| None=None) -> dict[str, Any]` |  |
| `execute_formal` | function | `execute_formal(runner_commit: str) -> int` |  |
| `main` | function | `main(argv: list[str] \| None=None) -> int` |  |
