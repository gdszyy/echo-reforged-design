# prototype/mcsk_ecosystem/mcsk_ecosystem/live_session.py 函数索引

> 确定性生成 | 总行数: 617 | 定义数: 26 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_StepReceipt` | class | `class _StepReceipt` |  |
| `_CreateReceipt` | class | `class _CreateReceipt` |  |
| `_LiveSession` | class | `class _LiveSession` |  |
| `_require_public_id` | function | `_require_public_id(value: Any, label: str) -> str` |  |
| `_require_world_step` | function | `_require_world_step(value: Any) -> int` |  |
| `_normalize_intent` | function | `_normalize_intent(value: Any) -> dict[str, str]` |  |
| `_compress_response` | function | `_compress_response(value: Mapping[str, Any]) -> bytes` |  |
| `_decompress_response` | function | `_decompress_response(value: bytes) -> dict[str, Any]` |  |
| `LiveMiningWorldService` | class | `class LiveMiningWorldService(EcosystemObserverService)` |  |
| `LiveMiningWorldService.__init__` | method | `LiveMiningWorldService.__init__(self, *, max_sessions: int=DEFAULT_MAX_LIVE_SESSIONS, idle_ttl_seconds: float=DEFAULT_IDLE_TTL_SECONDS, evict_lru_on_capacity: bool=False, min_step_interval_seconds: float=0.0, max_session_world_steps: int \| None=None, clock: Callable[[], float]=time.monotonic) -> None` |  |
| `LiveMiningWorldService._now` | method | `LiveMiningWorldService._now(self) -> float` |  |
| `LiveMiningWorldService._evict_idle_locked` | method | `LiveMiningWorldService._evict_idle_locked(self, now: float) -> None` |  |
| `LiveMiningWorldService._remove_session_locked` | method | `LiveMiningWorldService._remove_session_locked(self, session_id: str) -> None` |  |
| `LiveMiningWorldService._evict_lru_locked` | method | `LiveMiningWorldService._evict_lru_locked(self) -> bool` |  |
| `LiveMiningWorldService._locked_session` | method | `LiveMiningWorldService._locked_session(self, session_id: str) -> Iterator[_LiveSession]` |  |
| `LiveMiningWorldService._observer` | method | `LiveMiningWorldService._observer(session: _LiveSession) -> EcosystemObserverService` |  |
| `LiveMiningWorldService._engine_commitment` | method | `LiveMiningWorldService._engine_commitment(engine: EcosystemEngine) -> tuple[int, int, str, str]` |  |
| `LiveMiningWorldService._available_intents` | method | `LiveMiningWorldService._available_intents(snapshot: Mapping[str, Any], *, lifecycle_state: str, player_action_eligible: bool) -> list[dict[str, str]]` |  |
| `LiveMiningWorldService._current_envelope` | method | `LiveMiningWorldService._current_envelope(self, session: _LiveSession, *, remember: bool=True) -> dict[str, Any]` |  |
| `LiveMiningWorldService._mark_faulted` | method | `LiveMiningWorldService._mark_faulted(self, session: _LiveSession) -> None` |  |
| `LiveMiningWorldService.live_create_session` | method | `LiveMiningWorldService.live_create_session(self, request_id: str) -> dict[str, Any]` |  |
| `LiveMiningWorldService.live_get_session` | method | `LiveMiningWorldService.live_get_session(self, session_id: str) -> dict[str, Any]` |  |
| `LiveMiningWorldService.live_game_snapshot` | method | `LiveMiningWorldService.live_game_snapshot(self, session_id: str, scene_id: str \| None=None, step: int \| None=None) -> dict[str, Any]` |  |
| `LiveMiningWorldService.live_game_events` | method | `LiveMiningWorldService.live_game_events(self, session_id: str, after_sequence: int=0, limit: int=100) -> dict[str, Any]` |  |
| `LiveMiningWorldService.live_step_session` | method | `LiveMiningWorldService.live_step_session(self, session_id: str, *, request_id: str, expected_world_step: int, intent: Mapping[str, Any]) -> dict[str, Any]` |  |
| `create_live_mine_world_service` | function | `create_live_mine_world_service() -> LiveMiningWorldService` |  |
