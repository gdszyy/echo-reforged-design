# prototype/mcsk_ecosystem/mcsk_ecosystem/journal.py 函数索引

> 确定性生成 | 总行数: 628 | 定义数: 21 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `EventJournal` | class | `class EventJournal` |  |
| `EventJournal.__init__` | method | `EventJournal.__init__(self, *, cycle_ticks: int=100, event_schema_version: str=EVENT_SCHEMA_VERSION_V1) -> None` |  |
| `EventJournal.head_hash` | method | `EventJournal.head_hash(self) -> str` |  |
| `EventJournal.events` | method | `EventJournal.events(self) -> tuple[dict[str, Any], ...]` |  |
| `EventJournal.__len__` | method | `EventJournal.__len__(self) -> int` |  |
| `EventJournal.get` | method | `EventJournal.get(self, event_id: str) -> dict[str, Any]` |  |
| `EventJournal.export_kind` | method | `EventJournal.export_kind(self, kind: str, *, before_tick: int \| None=None) -> list[dict[str, Any]]` |  |
| `EventJournal.export_kinds` | method | `EventJournal.export_kinds(self, kinds: Iterable[str], *, before_tick: int \| None=None) -> list[dict[str, Any]]` |  |
| `EventJournal.export_tick` | method | `EventJournal.export_tick(self, tick: int, *, kinds: Iterable[str] \| None=None) -> list[dict[str, Any]]` |  |
| `EventJournal.children_of` | method | `EventJournal.children_of(self, event_id: str) -> list[str]` |  |
| `EventJournal.append` | method | `EventJournal.append(self, *, tick: int, phase: str, kind: str, actor_id: str, scope: str, parent_event_ids: Iterable[str], payload: Mapping[str, Any], owner_actor_id: str \| None=None, location_id: str \| None=None) -> dict[str, Any]` |  |
| `EventJournal.prepare` | method | `EventJournal.prepare(self, *, tick: int, phase: str, kind: str, actor_id: str, scope: str, parent_event_ids: Iterable[str], payload: Mapping[str, Any], owner_actor_id: str \| None=None, location_id: str \| None=None) -> dict[str, Any]` |  |
| `EventJournal.commit_prepared` | method | `EventJournal.commit_prepared(self, supplied: Mapping[str, Any]) -> dict[str, Any]` |  |
| `EventJournal._validate_private_lineage` | method | `EventJournal._validate_private_lineage(self, *, kind: str, actor_id: str, scope: str, owner_actor_id: str \| None, parents: list[dict[str, Any]]) -> None` |  |
| `EventJournal._validate_ledger_context` | method | `EventJournal._validate_ledger_context(self, event: Mapping[str, Any], parents: list[dict[str, Any]]) -> None` |  |
| `EventJournal.export` | method | `EventJournal.export(self) -> list[dict[str, Any]]` |  |
| `EventJournal.export_from` | method | `EventJournal.export_from(self, start_sequence: int) -> list[dict[str, Any]]` |  |
| `EventJournal.canonical_bytes` | method | `EventJournal.canonical_bytes(self) -> bytes` |  |
| `EventJournal.digest` | method | `EventJournal.digest(self) -> str` |  |
| `EventJournal.trace` | method | `EventJournal.trace(self, event_id: str) -> dict[str, Any]` |  |
| `EventJournal.replay` | method | `EventJournal.replay(cls, events: Iterable[Mapping[str, Any]], *, cycle_ticks: int=100, event_schema_version: str \| None=None) -> 'EventJournal'` |  |
