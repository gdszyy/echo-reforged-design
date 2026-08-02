# prototype/mcsk_ecosystem/mcsk_ecosystem/cli.py 函数索引

> 确定性生成 | 总行数: 703 | 定义数: 18 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_find_repository_root` | function | `_find_repository_root() -> Path` |  |
| `CLIError` | class | `class CLIError(RuntimeError)` |  |
| `VerificationStep` | class | `class VerificationStep` |  |
| `VerificationStep.command` | method | `VerificationStep.command(self) -> tuple[str, ...]` |  |
| `_step` | function | `_step(name: str, cwd: Path, *arguments: str, git_excludes: tuple[str, ...]=()) -> VerificationStep` |  |
| `verification_steps` | function | `verification_steps(profile: str) -> tuple[VerificationStep, ...]` |  |
| `_step_environment` | function | `_step_environment(base: Mapping[str, str], step: VerificationStep, temporary_root: Path) -> dict[str, str]` |  |
| `run_verification` | function | `run_verification(profile: str, *, fail_fast: bool=False, runner: Callable[..., Any]=subprocess.run) -> int` |  |
| `_load_service` | function | `_load_service(specification: str) -> Any` |  |
| `_serve_command` | function | `_serve_command(arguments: argparse.Namespace) -> int` |  |
| `_read_experiment_index` | function | `_read_experiment_index(output_root: Path) -> dict[str, Any]` |  |
| `_print_experiment_status` | function | `_print_experiment_status(index: Mapping[str, Any], output_root: Path) -> int` |  |
| `_experiment_mode` | function | `_experiment_mode(arguments: argparse.Namespace) -> tuple[str, list[str]]` |  |
| `_experiments_command` | function | `_experiments_command(arguments: argparse.Namespace) -> int` |  |
| `_verify_command` | function | `_verify_command(arguments: argparse.Namespace) -> int` |  |
| `_port_number` | function | `_port_number(value: str) -> int` |  |
| `build_parser` | function | `build_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
