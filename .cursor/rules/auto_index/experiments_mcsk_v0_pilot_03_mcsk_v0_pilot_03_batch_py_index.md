# experiments/mcsk_v0_pilot_03/mcsk_v0_pilot_03/batch.py 函数索引

> 确定性生成 | 总行数: 978 | 定义数: 26 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `project_simulation_arm` | function | `project_simulation_arm(arm_config: Mapping[str, Any]) -> dict[str, Any]` |  |
| `manifest_payload_sha256` | function | `manifest_payload_sha256(manifest: Mapping[str, Any]) -> str` |  |
| `manifest_contract_sha256` | function | `manifest_contract_sha256(manifest: Mapping[str, Any]) -> str` |  |
| `_ordered_equal` | function | `_ordered_equal(actual: Any, expected: Any) -> bool` |  |
| `_is_canonical_sha256` | function | `_is_canonical_sha256(value: Any) -> bool` |  |
| `expected_frozen_inventory` | function | `expected_frozen_inventory(repo_root: Path) -> list[str]` |  |
| `expected_f_matrix` | function | `expected_f_matrix() -> dict[str, Any]` |  |
| `expected_r_matrix` | function | `expected_r_matrix() -> dict[str, Any]` |  |
| `_validate_prior_baseline_binding` | function | `_validate_prior_baseline_binding(manifest: Mapping[str, Any]) -> Mapping[str, Any]` |  |
| `validate_main_manifest` | function | `validate_main_manifest(manifest: Mapping[str, Any]) -> dict[str, int]` |  |
| `validate_negative_manifest` | function | `validate_negative_manifest(main_manifest: Mapping[str, Any], negative_manifest: Mapping[str, Any]) -> None` |  |
| `verify_frozen_files` | function | `verify_frozen_files(manifest: Mapping[str, Any], repo_root: Path) -> None` |  |
| `_write_staged_json` | function | `_write_staged_json(path: Path, value: Any) -> None` |  |
| `_reserve_batch` | function | `_reserve_batch(*, experiment_root: Path, batch_key: str, final_raw_dir: Path, final_summary: Path) -> Iterator[None]` |  |
| `_StreamingBatchWriter` | class | `class _StreamingBatchWriter` |  |
| `_StreamingBatchWriter.__init__` | method | `_StreamingBatchWriter.__init__(self, *, experiment_root: Path, batch_key: str, final_raw_dir: Path, final_summary: Path) -> None` |  |
| `_StreamingBatchWriter.write_record` | method | `_StreamingBatchWriter.write_record(self, run_id: str, record: Mapping[str, Any]) -> None` |  |
| `_StreamingBatchWriter.mark_failed` | method | `_StreamingBatchWriter.mark_failed(self, exc: BaseException) -> None` |  |
| `_StreamingBatchWriter.commit` | method | `_StreamingBatchWriter.commit(self, summary: Mapping[str, Any]) -> None` |  |
| `_streaming_batch` | function | `_streaming_batch(*, experiment_root: Path, batch_key: str, final_raw_dir: Path, final_summary: Path) -> Iterator[_StreamingBatchWriter]` |  |
| `run_f_batch` | function | `run_f_batch(*, manifest: Mapping[str, Any], experiment_root: Path) -> dict[str, Any]` |  |
| `_committed_f_hashes` | function | `_committed_f_hashes(experiment_root: Path) -> dict[str, str]` |  |
| `_committed_r_hashes` | function | `_committed_r_hashes(experiment_root: Path) -> dict[str, str]` |  |
| `_load_f_pair` | function | `_load_f_pair(experiment_root: Path, slot: int, committed_hashes: Mapping[str, str], generator_hash: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]` |  |
| `run_r_batch` | function | `run_r_batch(*, manifest: Mapping[str, Any], experiment_root: Path) -> dict[str, Any]` |  |
| `run_e4_batch` | function | `run_e4_batch(*, manifest: Mapping[str, Any], negative_manifest: Mapping[str, Any], experiment_root: Path) -> dict[str, Any]` |  |
