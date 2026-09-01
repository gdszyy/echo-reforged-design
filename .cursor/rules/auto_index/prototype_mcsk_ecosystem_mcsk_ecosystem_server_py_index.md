# prototype/mcsk_ecosystem/mcsk_ecosystem/server.py 函数索引

> 确定性生成 | 总行数: 1131 | 定义数: 64 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ObserverService` | class | `class ObserverService(Protocol)` |  |
| `ObserverService.game_snapshot` | method | `ObserverService.game_snapshot(self, scene_id: str \| None, step: int \| None) -> Any` |  |
| `ObserverService.game_events` | method | `ObserverService.game_events(self, after_sequence: int, limit: int) -> Any` |  |
| `ObserverService.world_summary` | method | `ObserverService.world_summary(self, tick: int \| None) -> Any` |  |
| `ObserverService.world_story` | method | `ObserverService.world_story(self, tick: int \| None) -> Any` |  |
| `ObserverService.people` | method | `ObserverService.people(self, tick: int \| None) -> Any` |  |
| `ObserverService.person_story` | method | `ObserverService.person_story(self, actor_id: str, tick: int \| None) -> Any` |  |
| `ObserverService.civilization_summary` | method | `ObserverService.civilization_summary(self, tick: int \| None) -> Any` |  |
| `ObserverService.person_civilization` | method | `ObserverService.person_civilization(self, actor_id: str, tick: int \| None) -> Any` |  |
| `ObserverService.timeline` | method | `ObserverService.timeline(self, from_tick: int, to_tick: int) -> Any` |  |
| `ObserverService.slice_view` | method | `ObserverService.slice_view(self, tick: int \| None, window: tuple[int, int] \| None) -> Any` |  |
| `ObserverService.event_detail` | method | `ObserverService.event_detail(self, event_id: str, viewer_mode: str, *, knowledge_anchor_event_id: str \| None=None) -> Any` |  |
| `ObserverService.report_event_detail` | method | `ObserverService.report_event_detail(self, run_id: str, event_id: str, viewer_mode: str, *, knowledge_anchor_event_id: str \| None=None) -> Any` |  |
| `ObserverService.compare` | method | `ObserverService.compare(self, left: Mapping[str, Any], right: Mapping[str, Any]) -> Any` |  |
| `ObserverService.control` | method | `ObserverService.control(self, action: str, value: int) -> Any` |  |
| `LiveSessionService` | class | `class LiveSessionService(Protocol)` |  |
| `LiveSessionService.live_create_session` | method | `LiveSessionService.live_create_session(self, request_id: str) -> Any` |  |
| `LiveSessionService.live_get_session` | method | `LiveSessionService.live_get_session(self, session_id: str) -> Any` |  |
| `LiveSessionService.live_game_snapshot` | method | `LiveSessionService.live_game_snapshot(self, session_id: str, scene_id: str \| None, step: int \| None) -> Any` |  |
| `LiveSessionService.live_game_events` | method | `LiveSessionService.live_game_events(self, session_id: str, after_sequence: int, limit: int) -> Any` |  |
| `LiveSessionService.live_step_session` | method | `LiveSessionService.live_step_session(self, session_id: str, *, request_id: str, expected_world_step: int, intent: Mapping[str, Any]) -> Any` |  |
| `ResidentLiveV2Service` | class | `class ResidentLiveV2Service(Protocol)` |  |
| `ResidentLiveV2Service.resident_create_session` | method | `ResidentLiveV2Service.resident_create_session(self, *, request_id: str, read_request: Mapping[str, Any]) -> Any` |  |
| `ResidentLiveV2Service.resident_resume_session` | method | `ResidentLiveV2Service.resident_resume_session(self, session_id: str, *, read_request: Mapping[str, Any]) -> Any` |  |
| `ResidentLiveV2Service.resident_step_session` | method | `ResidentLiveV2Service.resident_step_session(self, session_id: str, *, request_id: str, expected_world_step: int, read_request: Mapping[str, Any]) -> Any` |  |
| `ResidentLiveV2Service.resident_evidence_page` | method | `ResidentLiveV2Service.resident_evidence_page(self, session_id: str, *, read_request: Mapping[str, Any], after_sequence: int, limit: int) -> Any` |  |
| `ResidentLiveV2Service.resident_evidence_detail` | method | `ResidentLiveV2Service.resident_evidence_detail(self, session_id: str, *, read_request: Mapping[str, Any], evidence_id: str) -> Any` |  |
| `_subject_view` | function | `_subject_view(actor_id: str) -> dict[str, str]` |  |
| `ObserverHTTPServer` | class | `class ObserverHTTPServer(ThreadingHTTPServer)` |  |
| `ObserverHTTPServer.__init__` | method | `ObserverHTTPServer.__init__(self, server_address: tuple[str, int], service: ObserverService, static_dir: Path) -> None` |  |
| `RequestFailure` | class | `class RequestFailure(Exception)` |  |
| `RequestFailure.__init__` | method | `RequestFailure.__init__(self, status: HTTPStatus, code: str, message: str) -> None` |  |
| `ObserverRequestHandler` | class | `class ObserverRequestHandler(BaseHTTPRequestHandler)` |  |
| `ObserverRequestHandler.application` | method | `ObserverRequestHandler.application(self) -> ObserverHTTPServer` |  |
| `ObserverRequestHandler.log_message` | method | `ObserverRequestHandler.log_message(self, format: str, *args: Any) -> None` |  |
| `ObserverRequestHandler.do_GET` | method | `ObserverRequestHandler.do_GET(self) -> None` |  |
| `ObserverRequestHandler.do_HEAD` | method | `ObserverRequestHandler.do_HEAD(self) -> None` |  |
| `ObserverRequestHandler.do_POST` | method | `ObserverRequestHandler.do_POST(self) -> None` |  |
| `ObserverRequestHandler.do_PUT` | method | `ObserverRequestHandler.do_PUT(self) -> None` |  |
| `ObserverRequestHandler.do_PATCH` | method | `ObserverRequestHandler.do_PATCH(self) -> None` |  |
| `ObserverRequestHandler.do_DELETE` | method | `ObserverRequestHandler.do_DELETE(self) -> None` |  |
| `ObserverRequestHandler.do_OPTIONS` | method | `ObserverRequestHandler.do_OPTIONS(self) -> None` |  |
| `ObserverRequestHandler._dispatch` | method | `ObserverRequestHandler._dispatch(self, method: str) -> None` |  |
| `ObserverRequestHandler._parse_target` | method | `ObserverRequestHandler._parse_target(self) -> tuple[str, dict[str, str]]` |  |
| `ObserverRequestHandler._handle_api` | method | `ObserverRequestHandler._handle_api(self, method: str, path: str, query: dict[str, str]) -> None` | ⚠️ 巨型函数，见 @section 导航 |
| `ObserverRequestHandler._handle_control` | method | `ObserverRequestHandler._handle_control(self) -> None` |  |
| `ObserverRequestHandler._read_json_object` | method | `ObserverRequestHandler._read_json_object(self, label: str, *, non_object_error: tuple[str, str] \| None=None) -> dict[str, Any]` |  |
| `ObserverRequestHandler._handle_static` | method | `ObserverRequestHandler._handle_static(self, path: str, query: dict[str, str], *, head_only: bool) -> None` |  |
| `ObserverRequestHandler._method_not_allowed` | method | `ObserverRequestHandler._method_not_allowed(self) -> None` |  |
| `ObserverRequestHandler._invoke` | method | `ObserverRequestHandler._invoke(self, method_name: str, *args: Any, **kwargs: Any) -> Any` |  |
| `ObserverRequestHandler._comparison_operand` | method | `ObserverRequestHandler._comparison_operand(self, query: Mapping[str, str], side: str) -> dict[str, Any]` |  |
| `ObserverRequestHandler._expect_query` | method | `ObserverRequestHandler._expect_query(query: Mapping[str, str], allowed: set[str]) -> None` |  |
| `ObserverRequestHandler._required_integer` | method | `ObserverRequestHandler._required_integer(self, query: Mapping[str, str], name: str) -> int` |  |
| `ObserverRequestHandler._optional_integer` | method | `ObserverRequestHandler._optional_integer(self, query: Mapping[str, str], name: str) -> int \| None` |  |
| `ObserverRequestHandler._json_non_negative_integer` | method | `ObserverRequestHandler._json_non_negative_integer(value: Any, name: str) -> int` |  |
| `ObserverRequestHandler._identifier` | method | `ObserverRequestHandler._identifier(value: Any, name: str) -> str` |  |
| `ObserverRequestHandler._send_view` | method | `ObserverRequestHandler._send_view(self, data: Any, view: Mapping[str, str]) -> None` |  |
| `ObserverRequestHandler._send_json` | method | `ObserverRequestHandler._send_json(self, status: HTTPStatus, value: Any) -> None` |  |
| `ObserverRequestHandler._send_error` | method | `ObserverRequestHandler._send_error(self, status: HTTPStatus, code: str, message: str) -> None` |  |
| `ObserverRequestHandler._security_headers` | method | `ObserverRequestHandler._security_headers(self, *, is_api: bool) -> None` |  |
| `create_server` | function | `create_server(service: ObserverService, *, host: str='127.0.0.1', port: int=0, static_dir: str \| Path \| None=None) -> ObserverHTTPServer` |  |
| `serve` | function | `serve(service: ObserverService, *, host: str='127.0.0.1', port: int=8000, static_dir: str \| Path \| None=None) -> None` |  |
| `_load_service` | function | `_load_service(specification: str) -> ObserverService` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
