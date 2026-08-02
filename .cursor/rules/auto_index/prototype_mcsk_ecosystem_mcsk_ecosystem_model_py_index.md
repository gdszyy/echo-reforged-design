# prototype/mcsk_ecosystem/mcsk_ecosystem/model.py 函数索引

> 确定性生成 | 总行数: 509 | 定义数: 8 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `default_config` | function | `default_config(*, seed: int=20260721, actor_count: int=20) -> dict[str, Any]` |  |
| `default_civilization_config` | function | `default_civilization_config(*, seed: int=20260722, actor_count: int=8) -> dict[str, Any]` |  |
| `default_world_step_config` | function | `default_world_step_config(*, seed: int=20260722, actor_count: int=8) -> dict[str, Any]` |  |
| `_validate_game_read_metadata` | function | `_validate_game_read_metadata(value: Any, *, location_ids: list[str], civilization_spaces: Any) -> None` |  |
| `validate_config` | function | `validate_config(config: Mapping[str, Any]) -> None` |  |
| `build_initial_payload` | function | `build_initial_payload(config: Mapping[str, Any]) -> dict[str, Any]` |  |
| `build_initial_payload.<locals>.account` | nested_function | `build_initial_payload.<locals>.account(account_id: str, kind: str, owner_id: str, location_id: str \| None, **balances: int) -> dict[str, Any]` |  |
| `clone_config` | function | `clone_config(config: Mapping[str, Any]) -> dict[str, Any]` |  |
