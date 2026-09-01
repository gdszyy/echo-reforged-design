# experiments/mcsk_v0_pilot_04_postmortem/tests/test_postmortem.py 函数索引

> 确定性生成 | 总行数: 348 | 定义数: 21 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_load_module` | function | `_load_module(name: str, path: Path)` |  |
| `_sha256` | function | `_sha256(data: bytes) -> str` |  |
| `_canonical_sha256` | function | `_canonical_sha256(value: Any) -> str` |  |
| `_load_json` | function | `_load_json(path: Path) -> Any` |  |
| `_tempdir` | function | `_tempdir()` |  |
| `_tampered` | function | `_tampered(data: bytes) -> bytes` |  |
| `_imported_modules` | function | `_imported_modules(path: Path) -> set[str]` |  |
| `LockedContractTests` | class | `class LockedContractTests(unittest.TestCase)` |  |
| `LockedContractTests.test_plan_decision_rules_and_input_bytes_are_hash_locked` | method | `LockedContractTests.test_plan_decision_rules_and_input_bytes_are_hash_locked(self) -> None` |  |
| `LockedContractTests.test_analyzer_and_auditor_have_independent_import_graphs` | method | `LockedContractTests.test_analyzer_and_auditor_have_independent_import_graphs(self) -> None` |  |
| `LockedContractTests.test_derived_manifest_authenticates_exact_analyzer_bytes` | method | `LockedContractTests.test_derived_manifest_authenticates_exact_analyzer_bytes(self) -> None` |  |
| `CanonicalDerivedTests` | class | `class CanonicalDerivedTests(unittest.TestCase)` |  |
| `CanonicalDerivedTests.test_canonical_replay_decision_funnel_and_counterfactual_labels` | method | `CanonicalDerivedTests.test_canonical_replay_decision_funnel_and_counterfactual_labels(self) -> None` |  |
| `FailClosedTests` | class | `class FailClosedTests(unittest.TestCase)` |  |
| `FailClosedTests.test_raw_and_manifest_tampering_fail_before_publication` | method | `FailClosedTests.test_raw_and_manifest_tampering_fail_before_publication(self) -> None` |  |
| `FailClosedTests.test_plan_and_decision_rule_tampering_fail_independent_locks` | method | `FailClosedTests.test_plan_and_decision_rule_tampering_fail_independent_locks(self) -> None` |  |
| `FailClosedTests.test_fault_injection_is_atomic` | method | `FailClosedTests.test_fault_injection_is_atomic(self) -> None` |  |
| `FailClosedTests.test_derived_tampering_fails_closed` | method | `FailClosedTests.test_derived_tampering_fails_closed(self) -> None` |  |
| `ReplayTests` | class | `class ReplayTests(unittest.TestCase)` |  |
| `ReplayTests.test_independent_auditor_replays_raw_to_canonical_derived` | method | `ReplayTests.test_independent_auditor_replays_raw_to_canonical_derived(self) -> None` |  |
| `ReplayTests.test_analyzer_replay_is_byte_deterministic` | method | `ReplayTests.test_analyzer_replay_is_byte_deterministic(self) -> None` |  |
