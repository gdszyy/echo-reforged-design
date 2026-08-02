# prototype/mcsk_ecosystem/tests/test_server.py 函数索引

> 确定性生成 | 总行数: 345 | 定义数: 26 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `FakeObserverService` | class | `class FakeObserverService` |  |
| `FakeObserverService.__init__` | method | `FakeObserverService.__init__(self) -> None` |  |
| `FakeObserverService.record` | method | `FakeObserverService.record(self, name: str, *args: Any) -> None` |  |
| `FakeObserverService.world_summary` | method | `FakeObserverService.world_summary(self, tick: int \| None) -> dict[str, Any]` |  |
| `FakeObserverService.world_story` | method | `FakeObserverService.world_story(self, tick: int \| None) -> dict[str, Any]` |  |
| `FakeObserverService.people` | method | `FakeObserverService.people(self, tick: int \| None) -> dict[str, Any]` |  |
| `FakeObserverService.person_story` | method | `FakeObserverService.person_story(self, actor_id: str, tick: int \| None) -> dict[str, Any]` |  |
| `FakeObserverService.civilization_summary` | method | `FakeObserverService.civilization_summary(self, tick: int \| None) -> dict[str, Any]` |  |
| `FakeObserverService.person_civilization` | method | `FakeObserverService.person_civilization(self, actor_id: str, tick: int \| None) -> dict[str, Any]` |  |
| `FakeObserverService.timeline` | method | `FakeObserverService.timeline(self, from_tick: int, to_tick: int) -> dict[str, Any]` |  |
| `FakeObserverService.slice_view` | method | `FakeObserverService.slice_view(self, tick: int \| None, window: tuple[int, int] \| None) -> dict[str, Any]` |  |
| `FakeObserverService.event_detail` | method | `FakeObserverService.event_detail(self, event_id: str, viewer_mode: str, *, knowledge_anchor_event_id: str \| None=None) -> dict[str, Any]` |  |
| `FakeObserverService.report_event_detail` | method | `FakeObserverService.report_event_detail(self, run_id: str, event_id: str, viewer_mode: str, *, knowledge_anchor_event_id: str \| None=None) -> dict[str, Any]` |  |
| `FakeObserverService.compare` | method | `FakeObserverService.compare(self, left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]` |  |
| `FakeObserverService.control` | method | `FakeObserverService.control(self, action: str, value: int) -> dict[str, Any]` |  |
| `ObserverServerTest` | class | `class ObserverServerTest(unittest.TestCase)` |  |
| `ObserverServerTest.setUp` | method | `ObserverServerTest.setUp(self) -> None` |  |
| `ObserverServerTest.tearDown` | method | `ObserverServerTest.tearDown(self) -> None` |  |
| `ObserverServerTest.request` | method | `ObserverServerTest.request(self, method: str, target: str, *, body: bytes \| None=None, headers: dict[str, str] \| None=None) -> tuple[int, dict[str, str], bytes]` |  |
| `ObserverServerTest.json_request` | method | `ObserverServerTest.json_request(self, method: str, target: str, **kwargs: Any) -> tuple[int, dict[str, str], Any]` |  |
| `ObserverServerTest.test_static_entry_and_assets_are_served_with_security_headers` | method | `ObserverServerTest.test_static_entry_and_assets_are_served_with_security_headers(self) -> None` |  |
| `ObserverServerTest.test_read_only_routes_never_call_control` | method | `ObserverServerTest.test_read_only_routes_never_call_control(self) -> None` |  |
| `ObserverServerTest.test_advance_is_the_only_server_control` | method | `ObserverServerTest.test_advance_is_the_only_server_control(self) -> None` |  |
| `ObserverServerTest.test_privacy_mode_is_explicit_and_normalized_for_service` | method | `ObserverServerTest.test_privacy_mode_is_explicit_and_normalized_for_service(self) -> None` |  |
| `ObserverServerTest.test_report_evidence_route_requires_explicit_run_and_viewer` | method | `ObserverServerTest.test_report_evidence_route_requires_explicit_run_and_viewer(self) -> None` |  |
| `ObserverServerTest.test_routes_queries_and_paths_fail_closed` | method | `ObserverServerTest.test_routes_queries_and_paths_fail_closed(self) -> None` |  |
