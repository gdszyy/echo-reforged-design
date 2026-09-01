@echo off
chcp 65001 >nul
setlocal

title 雾岭矿镇 - 权威长程验收场生成器
echo 正在用父集成版本 13 的 Python 参考引擎重新计算...
echo 计算会在第 60 步或全员死亡时停止，请稍候。
echo.

python -B "%~dp0scripts\build_owner_acceptance_offline.py" --max-step 60
if errorlevel 1 (
  echo.
  echo 生成失败。请保留此窗口中的错误信息。
  pause
  exit /b 1
)

echo.
echo 生成完成，正在打开离线 HTML...
start "" "%~dp0OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html"
exit /b 0
