# Observer v1 归档

这是从 `prototype/mcsk_ecosystem/` 迁出的第一版社会观察器完整归档。

## 定位

- 用于观察 E10～E15 报告、文明传承场景、人物叙事和因果证据；
- 通过核心服务的同源 `/api/*` 读取已结算状态；
- 不是固定场景游戏 UI，不包含二维移动、场景热点或人物动画框架；
- 归档版本只做兼容维护，未来游戏界面另建活动应用。

## 内容

| 目录 | 内容 |
|---|---|
| `static/` | `index.html`、`app.js`、`styles.css` 页面源码 |
| `tests/` | 可读性、隐私隔离、响应式和 DOM 陈旧请求防护测试 |
| `scripts/` | 将真实浏览器观察绑定到 E15 账本的收据生成器 |
| `browser_receipts/` | 参与 E15 与实验代码哈希的 canonical 浏览器观察和收据 |
| `validation/` | 不参与 verdict/code-hash 的历史人工 UI 验证记录 |

## 运行

从仓库根目录执行：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.service:create_civilization_demo_service --static-dir prototype/mcsk_game_ui/archive/observer_v1/static
```

打开 `http://127.0.0.1:8000/`。

## 验证

```text
python -B -m unittest discover -s prototype/mcsk_game_ui/archive/observer_v1/tests -p "test_*.py" -v
node --check prototype/mcsk_game_ui/archive/observer_v1/static/app.js
python -B prototype/mcsk_ecosystem/run.py verify quick
```

重新绑定真实浏览器观察：

```text
python -B prototype/mcsk_game_ui/archive/observer_v1/scripts/build_e15_browser_receipt.py --observations prototype/mcsk_game_ui/archive/observer_v1/browser_receipts/E15.observations.json
```

脚本依赖 sibling 核心项目中的 E15 replay 与诊断契约；这种依赖是显式验收适配，不表示 UI 源码属于模拟器核心。
