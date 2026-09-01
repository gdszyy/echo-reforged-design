# experiments/mcsk_v0/tests/test_verify_archive.py 函数索引

> 确定性生成 | 总行数: 397 | 定义数: 25 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_sha256` | function | `_sha256(data: bytes) -> str` |  |
| `_write_text` | function | `_write_text(path: Path, text: str) -> None` |  |
| `ArchiveFixture` | class | `class ArchiveFixture` |  |
| `ArchiveFixture.__init__` | method | `ArchiveFixture.__init__(self, root: Path)` |  |
| `ArchiveFixture.build` | method | `ArchiveFixture.build(self) -> None` |  |
| `ArchiveFixture._build_theory_files` | method | `ArchiveFixture._build_theory_files(self) -> None` |  |
| `ArchiveFixture._build_protected_files` | method | `ArchiveFixture._build_protected_files(self) -> None` |  |
| `ArchiveFixture._build_archive_files` | method | `ArchiveFixture._build_archive_files(self) -> None` |  |
| `ArchiveFixture.verify` | method | `ArchiveFixture.verify(self)` |  |
| `VerifyArchiveTests` | class | `class VerifyArchiveTests(unittest.TestCase)` |  |
| `VerifyArchiveTests.make_fixture` | method | `VerifyArchiveTests.make_fixture(self) -> tuple[tempfile.TemporaryDirectory[str], ArchiveFixture]` |  |
| `VerifyArchiveTests.test_complete_fixture_passes_all_checks_and_cli` | method | `VerifyArchiveTests.test_complete_fixture_passes_all_checks_and_cli(self) -> None` |  |
| `VerifyArchiveTests.test_formal_archive_cannot_pass_without_e5_acceptance_artifacts` | method | `VerifyArchiveTests.test_formal_archive_cannot_pass_without_e5_acceptance_artifacts(self) -> None` |  |
| `VerifyArchiveTests.test_canonical_formal_manifest_cannot_evade_e5_by_tampering_batch_id` | method | `VerifyArchiveTests.test_canonical_formal_manifest_cannot_evade_e5_by_tampering_batch_id(self) -> None` |  |
| `VerifyArchiveTests.test_surviving_e5_transaction_marker_fails_even_with_all_targets` | method | `VerifyArchiveTests.test_surviving_e5_transaction_marker_fails_even_with_all_targets(self) -> None` |  |
| `VerifyArchiveTests.test_protected_change_and_entered_schema_failure_are_both_reported` | method | `VerifyArchiveTests.test_protected_change_and_entered_schema_failure_are_both_reported(self) -> None` |  |
| `VerifyArchiveTests.test_text_checks_report_bom_invalid_json_broken_link_and_conflict` | method | `VerifyArchiveTests.test_text_checks_report_bom_invalid_json_broken_link_and_conflict(self) -> None` |  |
| `VerifyArchiveTests.test_strict_json_rejects_duplicate_keys_and_nonstandard_constants` | method | `VerifyArchiveTests.test_strict_json_rejects_duplicate_keys_and_nonstandard_constants(self) -> None` |  |
| `VerifyArchiveTests.test_protected_baseline_and_manifest_must_agree` | method | `VerifyArchiveTests.test_protected_baseline_and_manifest_must_agree(self) -> None` |  |
| `VerifyArchiveTests.test_noncanonical_not_entered_is_rejected_for_formal_log` | method | `VerifyArchiveTests.test_noncanonical_not_entered_is_rejected_for_formal_log(self) -> None` |  |
| `VerifyArchiveTests.test_markdown_footnote_and_balanced_parentheses_are_not_false_failures` | method | `VerifyArchiveTests.test_markdown_footnote_and_balanced_parentheses_are_not_false_failures(self) -> None` |  |
| `VerifyArchiveTests.test_raw_cardinality_and_frozen_hash_mismatch_fail` | method | `VerifyArchiveTests.test_raw_cardinality_and_frozen_hash_mismatch_fail(self) -> None` |  |
| `VerifyArchiveTests.test_duplicate_k4_id_is_rejected` | method | `VerifyArchiveTests.test_duplicate_k4_id_is_rejected(self) -> None` |  |
| `VerifyArchiveTests.test_not_entered_log_needs_only_identity_and_status` | method | `VerifyArchiveTests.test_not_entered_log_needs_only_identity_and_status(self) -> None` |  |
| `VerifyArchiveTests.test_frozen_mcsk_log_counts_are_enforced_when_declared` | method | `VerifyArchiveTests.test_frozen_mcsk_log_counts_are_enforced_when_declared(self) -> None` |  |
