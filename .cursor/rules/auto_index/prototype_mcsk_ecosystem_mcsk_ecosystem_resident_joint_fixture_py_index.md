# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_joint_fixture.py 函数索引

> 确定性生成 | 总行数: 672 | 定义数: 15 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ResidentJointFixture` | class | `class ResidentJointFixture` |  |
| `_preregistration` | function | `_preregistration(*, mode: str, fixture_id: str, seed: int) -> dict[str, Any]` |  |
| `_values` | function | `_values(pack_kind: str) -> dict[str, Any]` |  |
| `_pack` | function | `_pack(*, pack_kind: str, suffix: str, status: str, mode: str, fixture_id: str, seed: int) -> dict[str, Any]` |  |
| `pack_ref` | function | `pack_ref(pack: dict[str, Any]) -> dict[str, Any]` |  |
| `build_resident_game_integration_contract` | function | `build_resident_game_integration_contract(*, mode: str) -> dict[str, Any]` |  |
| `_parent_values` | function | `_parent_values(pack_kind: str) -> dict[str, Any]` |  |
| `_parent_pack` | function | `_parent_pack(*, pack_kind: str, suffix: str, status: str, mode: str, fixture_id: str, seed: int) -> dict[str, Any]` |  |
| `build_resident_parent_game_integration_contract` | function | `build_resident_parent_game_integration_contract(*, mode: str, config_seed: int) -> dict[str, Any]` |  |
| `_actor_seed_event` | function | `_actor_seed_event(engine: EcosystemEngine, actor_id: str) -> dict[str, Any]` |  |
| `_seed_joint_relation_evidence` | function | `_seed_joint_relation_evidence(engine: EcosystemEngine) -> None` |  |
| `_seed_parent_social_evidence` | function | `_seed_parent_social_evidence(engine: EcosystemEngine, *, recipient_actor_ids: tuple[str, str, str, str]=('p001', 'p005', 'p006', 'p007')) -> None` |  |
| `_seed_calibration_parent_care_evidence` | function | `_seed_calibration_parent_care_evidence(engine: EcosystemEngine) -> None` |  |
| `create_resident_joint_fixture` | function | `create_resident_joint_fixture(*, mode: str=CALIBRATION_MODE, authorize_holdout: bool=False) -> ResidentJointFixture` |  |
| `create_resident_parent_joint_fixture` | function | `create_resident_parent_joint_fixture(*, mode: str=CALIBRATION_MODE, authorize_holdout: bool=False) -> ResidentJointFixture` |  |
