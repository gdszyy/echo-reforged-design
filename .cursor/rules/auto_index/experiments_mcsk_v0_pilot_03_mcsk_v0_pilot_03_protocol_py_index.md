# experiments/mcsk_v0_pilot_03/mcsk_v0_pilot_03/protocol.py 函数索引

> 确定性生成 | 总行数: 749 | 定义数: 23 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `sha256_uint64` | function | `sha256_uint64(*parts: Any) -> int` |  |
| `event_keyed_float` | function | `event_keyed_float(*parts: Any) -> float` |  |
| `scalar_certificate` | function | `scalar_certificate(*parts: Any) -> dict[str, Any]` |  |
| `derive_master` | function | `derive_master(kind: str, slot: int) -> int` |  |
| `_formation_distribution_probabilities` | function | `_formation_distribution_probabilities() -> dict[str, float]` |  |
| `_multinomial_probability` | function | `_multinomial_probability(counts: tuple[int, int, int]) -> float` |  |
| `formation_acceptance_tuples_95` | function | `formation_acceptance_tuples_95() -> tuple[tuple[int, int, int], ...]` |  |
| `f_random_conditions` | function | `f_random_conditions(slot: int, master: int) -> dict[str, float]` |  |
| `f_random_condition_certificates` | function | `f_random_condition_certificates(slot: int, master: int) -> dict[str, dict[str, Any]]` |  |
| `r_random_conditions` | function | `r_random_conditions(slot: int, tape_index: int, master: int, physical_block: str, competition_block: str) -> dict[str, float]` |  |
| `r_random_condition_certificates` | function | `r_random_condition_certificates(slot: int, tape_index: int, master: int, physical_block: str, competition_block: str) -> dict[str, dict[str, Any]]` |  |
| `expected_random_scalar_counts` | function | `expected_random_scalar_counts() -> dict[str, int]` |  |
| `expected_unique_random_draw_counts` | function | `expected_unique_random_draw_counts() -> dict[str, int]` |  |
| `named_random_conditions` | function | `named_random_conditions() -> dict[str, float]` |  |
| `named_random_condition_certificates` | function | `named_random_condition_certificates() -> dict[str, dict[str, Any]]` |  |
| `named_unique_random_draw_certificates` | function | `named_unique_random_draw_certificates() -> dict[str, dict[str, Any]]` |  |
| `common_random_number_certificate` | function | `common_random_number_certificate() -> dict[str, Any]` |  |
| `eligibility_allows` | function | `eligibility_allows(gate: str, eligibility: str) -> bool` |  |
| `expected_log_entries` | function | `expected_log_entries() -> list[dict[str, str]]` |  |
| `expected_comparison_entries` | function | `expected_comparison_entries() -> list[dict[str, Any]]` |  |
| `diagnose_limitation_attribution` | function | `diagnose_limitation_attribution(strata: list[Mapping[str, Any]]) -> str` |  |
| `diagnose_limitation_attribution.<locals>.cell` | nested_function | `diagnose_limitation_attribution.<locals>.cell(family: str, tape: int, physical: str, competition: str) -> dict[str, int]` |  |
| `negative_log_entries` | function | `negative_log_entries() -> list[dict[str, str]]` |  |
