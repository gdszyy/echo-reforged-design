# experiments/mcsk_v0_pilot_04_execution/verifier.py 函数索引

> 确定性生成 | 总行数: 737 | 定义数: 37 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `AuditFailure` | class | `class AuditFailure(RuntimeError)` |  |
| `canonical_json` | function | `canonical_json(value: Any) -> str` |  |
| `rendered_json` | function | `rendered_json(value: Any) -> str` |  |
| `sha256_bytes` | function | `sha256_bytes(data: bytes) -> str` |  |
| `sha256_file` | function | `sha256_file(path: Path) -> str` |  |
| `sha256_json` | function | `sha256_json(value: Any) -> str` |  |
| `sha256_uint64` | function | `sha256_uint64(*parts: Any) -> int` |  |
| `unit_interval` | function | `unit_interval(u64: int) -> float` |  |
| `load_json` | function | `load_json(path: Path) -> dict[str, Any]` |  |
| `read_jsonl` | function | `read_jsonl(path: Path) -> list[dict[str, Any]]` |  |
| `audit_master` | function | `audit_master(batch_id: str, kind: str, slot: int) -> int` |  |
| `audit_formation_draw` | function | `audit_formation_draw(batch_id: str, slot: int, tick: int, purpose: str) -> int` |  |
| `audit_recall_vector` | function | `audit_recall_vector(batch_id: str, slot: int, tape_index: int, purposes: Iterable[str]) -> dict[str, int]` |  |
| `audit_shared_cell` | function | `audit_shared_cell(design: Mapping[str, Any], slot: int, tape_index: int, physical: str, competition: str) -> dict[str, Any]` |  |
| `audit_condition_matrix` | function | `audit_condition_matrix(design: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `audit_comparison_matrix` | function | `audit_comparison_matrix(design: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `audit_prereg_contract` | function | `audit_prereg_contract(design: Mapping[str, Any], contract: Mapping[str, Any], failures: list[str]) -> None` |  |
| `expected_formation` | function | `expected_formation(design: Mapping[str, Any], slot: int, arm: str) -> dict[str, Any]` |  |
| `audit_formation` | function | `audit_formation(actual: Mapping[str, Any], expected: Mapping[str, Any], failures: list[str]) -> None` |  |
| `audit_candidate` | function | `audit_candidate(candidate_id: str, signature: str, category: str, parents: list[str], primitive: str, expected: str) -> dict[str, Any]` |  |
| `audit_q_parent` | function | `audit_q_parent(arm: str) -> str \| None` |  |
| `audit_candidates` | function | `audit_candidates(design: Mapping[str, Any], physical: str, competition: str, arm: str, entered: bool) -> tuple[list[dict[str, Any]], dict[str, Any]]` |  |
| `audit_candidate_projection` | function | `audit_candidate_projection(candidates: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]` |  |
| `audit_selection_projection` | function | `audit_selection_projection(selected: Mapping[str, Any] \| None) -> dict[str, Any] \| None` |  |
| `audit_settlement` | function | `audit_settlement(design: Mapping[str, Any], operation: str \| None, vector: Mapping[str, int]) -> str` |  |
| `expected_recall` | function | `expected_recall(design: Mapping[str, Any], condition: Mapping[str, Any], admitted: bool) -> dict[str, Any]` |  |
| `audit_record` | function | `audit_record(actual: Mapping[str, Any], expected: Mapping[str, Any], design: Mapping[str, Any], failures: list[str]) -> None` |  |
| `audit_pair` | function | `audit_pair(left: Mapping[str, Any], right: Mapping[str, Any], edge: Mapping[str, Any], design: Mapping[str, Any], failures: list[str]) -> dict[str, Any]` |  |
| `audit_witness_metrics` | function | `audit_witness_metrics(left: Mapping[str, Any], right: Mapping[str, Any], metrics: Mapping[str, Any], failures: list[str]) -> None` |  |
| `audit_role_partition` | function | `audit_role_partition(item: Mapping[str, Any], failures: list[str]) -> None` |  |
| `audit_classify_stratum` | function | `audit_classify_stratum(item: Mapping[str, Any]) -> str` |  |
| `recompute_results` | function | `recompute_results(design: Mapping[str, Any], formation: list[dict[str, Any]], recall: list[dict[str, Any]], failures: list[str]) -> dict[str, Any]` |  |
| `verify_hash_binding` | function | `verify_hash_binding(base: Path, mapping: Mapping[str, str]) -> list[str]` |  |
| `_git` | function | `_git(*args: str, binary: bool=False) -> str \| bytes` |  |
| `_git_sha256` | function | `_git_sha256(commit: str, path: str) -> str` |  |
| `audit_evidence` | function | `audit_evidence(evidence: Path) -> dict[str, Any]` |  |
| `main` | function | `main(argv: list[str] \| None=None) -> int` |  |
