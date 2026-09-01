# prototype/mcsk_ecosystem/mcsk_ecosystem/storage.py 函数索引

> 确定性生成 | 总行数: 1050 | 定义数: 47 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `StorageViolation` | class | `class StorageViolation(ReplayViolation)` |  |
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_is_int` | function | `_is_int(value: Any) -> bool` |  |
| `_require_hash` | function | `_require_hash(value: Any, label: str) -> str` |  |
| `_canonical_document` | function | `_canonical_document(value: Any) -> bytes` |  |
| `_normalise_report` | function | `_normalise_report(value: str) -> str` |  |
| `_strict_document` | function | `_strict_document(data: bytes, label: str) -> Any` |  |
| `_strict_jsonl` | function | `_strict_jsonl(data: bytes, label: str) -> list[Any]` |  |
| `_strict_gzip_jsonl` | function | `_strict_gzip_jsonl(data: bytes, label: str) -> tuple[bytes, list[Any]]` |  |
| `_same_json` | function | `_same_json(left: Any, right: Any) -> bool` |  |
| `_replay_config_bound_journal` | function | `_replay_config_bound_journal(events: Iterable[Mapping[str, Any]], config: Mapping[str, Any]) -> EventJournal` |  |
| `_default_code_hash` | function | `_default_code_hash() -> str` |  |
| `_code_hash_inventory` | function | `_code_hash_inventory() -> list[dict[str, str]]` |  |
| `SnapshotRecord` | class | `class SnapshotRecord` |  |
| `SnapshotRecord.create` | method | `SnapshotRecord.create(cls, state: Mapping[str, Any], event: Mapping[str, Any]) -> 'SnapshotRecord'` |  |
| `SnapshotRecord.to_dict` | method | `SnapshotRecord.to_dict(self) -> dict[str, Any]` |  |
| `snapshot_record` | function | `snapshot_record(state: Mapping[str, Any], event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `SaveBundle` | class | `class SaveBundle` |  |
| `SaveBundle.from_runtime` | method | `SaveBundle.from_runtime(cls, *, experiment_id: str, version: str, hypothesis: str, variables: Mapping[str, Any], config: Mapping[str, Any], journal: EventJournal, reducer: StateReducer \| None=None, snapshots: Sequence[Mapping[str, Any] \| SnapshotRecord]=(), metrics: Mapping[str, Any] \| None=None, anomalies: Sequence[Mapping[str, Any]]=(), evidence: Mapping[str, Any] \| None=None, report: str='', code_hash: str \| None=None, rules_hash: str \| None=None, metadata: Mapping[str, Any] \| None=None) -> 'SaveBundle'` |  |
| `LoadedArchive` | class | `class LoadedArchive` |  |
| `ReplayResult` | class | `class ReplayResult` |  |
| `ReplayResult.state` | method | `ReplayResult.state(self) -> dict[str, Any]` |  |
| `ResumePoint` | class | `class ResumePoint` |  |
| `ResumePoint.__iter__` | method | `ResumePoint.__iter__(self)` |  |
| `_event_list` | function | `_event_list(value: Sequence[Mapping[str, Any]] \| EventJournal) -> list[dict[str, Any]]` |  |
| `_snapshot_list` | function | `_snapshot_list(value: Sequence[Mapping[str, Any] \| SnapshotRecord], events: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` |  |
| `_validate_events` | function | `_validate_events(events: list[dict[str, Any]], config: Mapping[str, Any]) -> tuple[EventJournal, StateReducer]` |  |
| `_validate_snapshot_shape` | function | `_validate_snapshot_shape(snapshot: Mapping[str, Any]) -> None` |  |
| `_validate_snapshots` | function | `_validate_snapshots(snapshots: list[dict[str, Any]], events: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], StateReducer]` |  |
| `_prepare_bundle` | function | `_prepare_bundle(bundle: SaveBundle) -> tuple[dict[str, bytes], dict[str, Any]]` |  |
| `_atomic_write` | function | `_atomic_write(path: Path, data: bytes, *, overwrite: bool) -> None` |  |
| `RunArchive` | class | `class RunArchive` |  |
| `RunArchive.__init__` | method | `RunArchive.__init__(self, root: str \| Path) -> None` |  |
| `RunArchive.path` | method | `RunArchive.path(self, key: str) -> Path` |  |
| `RunArchive.manifest_path` | method | `RunArchive.manifest_path(self) -> Path` |  |
| `RunArchive.write` | method | `RunArchive.write(self, bundle: SaveBundle, *, overwrite: bool=False) -> dict[str, Any]` |  |
| `RunArchive.save_checkpoint` | method | `RunArchive.save_checkpoint(self, bundle: SaveBundle, *, overwrite: bool=False) -> dict[str, Any]` |  |
| `RunArchive._read_contract_files` | method | `RunArchive._read_contract_files(self) -> tuple[dict[str, Any], dict[str, bytes]]` |  |
| `RunArchive._validate_manifest_shape` | method | `RunArchive._validate_manifest_shape(manifest: Any) -> None` |  |
| `RunArchive._load_verified` | method | `RunArchive._load_verified(self, *, require_current_code: bool=True) -> LoadedArchive` |  |
| `RunArchive._validate_checkpoint` | method | `RunArchive._validate_checkpoint(checkpoint: Any, manifest: Mapping[str, Any], events: list[dict[str, Any]], reducer: StateReducer) -> None` |  |
| `RunArchive.verify` | method | `RunArchive.verify(self, *, require_current_code: bool=True) -> dict[str, Any]` |  |
| `RunArchive.load` | method | `RunArchive.load(self) -> LoadedArchive` |  |
| `RunArchive._target_tick` | method | `RunArchive._target_tick(loaded: LoadedArchive, through_tick: int \| None) -> int` |  |
| `RunArchive.load_events` | method | `RunArchive.load_events(self, *, through_tick: int \| None=None) -> list[dict[str, Any]]` |  |
| `RunArchive.replay` | method | `RunArchive.replay(self, *, through_tick: int \| None=None) -> ReplayResult` |  |
| `RunArchive.resume` | method | `RunArchive.resume(self) -> ResumePoint` |  |
