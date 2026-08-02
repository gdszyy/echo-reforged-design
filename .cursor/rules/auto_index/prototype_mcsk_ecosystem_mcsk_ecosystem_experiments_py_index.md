# prototype/mcsk_ecosystem/mcsk_ecosystem/experiments.py 函数索引

> 确定性生成 | 总行数: 1068 | 定义数: 30 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `Check` | class | `class Check` |  |
| `Check.to_dict` | method | `Check.to_dict(self) -> dict[str, Any]` |  |
| `Experiment` | class | `class Experiment` |  |
| `_check` | function | `_check(check_id: str, passed: bool \| None, detail: str, evidence: Iterable[str]=()) -> Check` |  |
| `_aggregate_verdict` | function | `_aggregate_verdict(statuses: Iterable[str]) -> str` |  |
| `_count` | function | `_count(engine: EcosystemEngine, kind: str) -> int` |  |
| `_events` | function | `_events(engine: EcosystemEngine, kind: str) -> list[dict[str, Any]]` |  |
| `_event_summary` | function | `_event_summary(event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_important_timeline` | function | `_important_timeline(engine: EcosystemEngine, *, limit: int=30) -> list[dict[str, Any]]` |  |
| `_person_cases` | function | `_person_cases(engine: EcosystemEngine, actor_ids: Iterable[str] \| None=None) -> dict[str, Any]` |  |
| `_json_block` | function | `_json_block(value: Any) -> str` |  |
| `_report` | function | `_report(experiment: Experiment, *, verdict: str, checks: list[dict[str, Any]], audit: Mapping[str, Any], metrics: Mapping[str, Any], story: Mapping[str, Any], cases: Mapping[str, Any], timeline: list[dict[str, Any]]) -> str` |  |
| `_canonical_metric_document` | function | `_canonical_metric_document(experiment: Experiment, *, verdict: str, checks: list[dict[str, Any]], observations: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_variant_bundle` | function | `_variant_bundle(experiment: Experiment, name: str, engine: EcosystemEngine, audit: Mapping[str, Any], parent_verdict: str) -> SaveBundle` |  |
| `_variant_audit` | function | `_variant_audit(experiment: Experiment, engine: EcosystemEngine) -> dict[str, Any]` |  |
| `finalize_experiment` | function | `finalize_experiment(experiment: Experiment, output_root: Path) -> dict[str, Any]` |  |
| `experiment_e01` | function | `experiment_e01() -> Experiment` |  |
| `experiment_e02` | function | `experiment_e02() -> Experiment` |  |
| `_e03_engine` | function | `_e03_engine(identity_visible: bool) -> EcosystemEngine` |  |
| `experiment_e03` | function | `experiment_e03() -> Experiment` |  |
| `_resource_config` | function | `_resource_config(*, scarce: bool) -> dict[str, Any]` |  |
| `experiment_e04` | function | `experiment_e04() -> Experiment` |  |
| `experiment_e05` | function | `experiment_e05() -> Experiment` |  |
| `_coordination_config` | function | `_coordination_config() -> dict[str, Any]` |  |
| `experiment_e06` | function | `experiment_e06() -> Experiment` |  |
| `experiment_e07` | function | `experiment_e07() -> Experiment` |  |
| `experiment_e08` | function | `experiment_e08() -> Experiment` |  |
| `experiment_e09` | function | `experiment_e09() -> Experiment` |  |
| `_write_index` | function | `_write_index(output_root: Path, results: list[dict[str, Any]]) -> dict[str, Any]` |  |
| `run_experiments` | function | `run_experiments(output_root: str \| Path, experiment_ids: Iterable[str] \| None=None, *, progress: Callable[[str], None] \| None=None) -> dict[str, Any]` |  |
