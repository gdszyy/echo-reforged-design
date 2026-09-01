# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_game_session.py 函数索引

> 确定性生成 | 总行数: 609 | 定义数: 28 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_CreateReceipt` | class | `class _CreateReceipt` |  |
| `_StepReceipt` | class | `class _StepReceipt` |  |
| `_ResidentSession` | class | `class _ResidentSession` |  |
| `_identifier` | function | `_identifier(value: Any, label: str) -> str` |  |
| `_world_step` | function | `_world_step(value: Any) -> int` |  |
| `_engine_parts` | function | `_engine_parts(engine: EcosystemEngine) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]` |  |
| `_engine_source` | function | `_engine_source(engine: EcosystemEngine) -> dict[str, Any]` |  |
| `_engine_commitment` | function | `_engine_commitment(engine: EcosystemEngine) -> tuple[int, int, str, str]` |  |
| `ResidentGameService` | class | `class ResidentGameService(LiveMiningWorldService)` |  |
| `ResidentGameService.__init__` | method | `ResidentGameService.__init__(self, *, view: str, actor_scope: str, mode: str=CALIBRATION_MODE, lineage: str='legacy-v10', max_sessions: int=RESIDENT_GAME_MAX_SESSIONS, idle_ttl_seconds: float=RESIDENT_GAME_IDLE_TTL_SECONDS, clock: Any=time.monotonic) -> None` |  |
| `ResidentGameService._now` | method | `ResidentGameService._now(self) -> float` |  |
| `ResidentGameService._read_request_for` | method | `ResidentGameService._read_request_for(self, engine: EcosystemEngine) -> dict[str, Any]` |  |
| `ResidentGameService.initial_read_request` | method | `ResidentGameService.initial_read_request(self) -> dict[str, Any]` |  |
| `ResidentGameService.resident_session_count` | method | `ResidentGameService.resident_session_count(self) -> int` |  |
| `ResidentGameService._evict_resident_idle_locked` | method | `ResidentGameService._evict_resident_idle_locked(self, now: float) -> None` |  |
| `ResidentGameService._locked_resident_session` | method | `ResidentGameService._locked_resident_session(self, session_id: str) -> Iterator[_ResidentSession]` |  |
| `ResidentGameService._require_exact_request` | method | `ResidentGameService._require_exact_request(supplied: Mapping[str, Any], expected: Mapping[str, Any]) -> dict[str, Any]` |  |
| `ResidentGameService._project_snapshot` | method | `ResidentGameService._project_snapshot(*, run_id: str, engine: EcosystemEngine, read_request: Mapping[str, Any], integration_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `ResidentGameService._current_envelope` | method | `ResidentGameService._current_envelope(self, session: _ResidentSession, *, remember: bool=True) -> dict[str, Any]` |  |
| `ResidentGameService.resident_create_session` | method | `ResidentGameService.resident_create_session(self, *, request_id: str, read_request: Mapping[str, Any]) -> dict[str, Any]` |  |
| `ResidentGameService.resident_resume_session` | method | `ResidentGameService.resident_resume_session(self, session_id: str, *, read_request: Mapping[str, Any]) -> dict[str, Any]` |  |
| `ResidentGameService.resident_faulted_session` | method | `ResidentGameService.resident_faulted_session(self, session_id: str) -> dict[str, Any]` |  |
| `ResidentGameService.resident_step_session` | method | `ResidentGameService.resident_step_session(self, session_id: str, *, request_id: str, expected_world_step: int, read_request: Mapping[str, Any]) -> dict[str, Any]` |  |
| `ResidentGameService.resident_evidence_page` | method | `ResidentGameService.resident_evidence_page(self, session_id: str, *, read_request: Mapping[str, Any], after_sequence: int, limit: int) -> dict[str, Any]` |  |
| `ResidentGameService.resident_evidence_detail` | method | `ResidentGameService.resident_evidence_detail(self, session_id: str, *, read_request: Mapping[str, Any], evidence_id: str) -> dict[str, Any]` |  |
| `create_resident_public_service` | function | `create_resident_public_service() -> ResidentGameService` |  |
| `create_resident_self_p003_service` | function | `create_resident_self_p003_service() -> ResidentGameService` |  |
| `create_resident_audit_service` | function | `create_resident_audit_service() -> ResidentGameService` |  |
