@echo off
setlocal
chcp 65001 >nul

REM 切到脚本所在目录
cd /d "%~dp0"

set "PY_SCRIPT=zwsp_obfuscate.py"

if not exist "%PY_SCRIPT%" (
  echo [x] 找不到 %PY_SCRIPT%，请确认它和 run.bat 在同一目录。
  goto :end
)

REM 寻找真正的 Python
set "PY_CMD="

echo [i] 正在探测 Python 环境...

REM 尝试 1: 官方启动器 py -3
py -3 -V >nul 2>nul
if not errorlevel 1 (
  set "PY_CMD=py -3"
  goto :checkver
)

REM 尝试 2: python 命令 (如果因为假Python报错，这里会被 errorlevel 拦截)
python -V >nul 2>nul
if not errorlevel 1 (
  set "PY_CMD=python"
  goto :checkver
)

echo [x] 未找到可用的真实 Python。
echo     如果您确定已经安装了 Python，请检查：
echo     1. 安装时是否勾选了 "Add Python to PATH"
echo     2. 是否在系统设置中关闭了“应用执行别名”里的 python.exe 和 python3.exe
goto :end

:checkver
echo [i] 找到 Python: %PY_CMD%
%PY_CMD% -c "import sys; sys.exit(0 if sys.version_info >= (3,7) else 1)" >nul 2>nul
if errorlevel 1 (
  echo [x] Python 版本低于 3.7，无法运行。
  goto :end
)

REM 执行主脚本，透传所有参数；无参数 = 交互模式
echo.
%PY_CMD% "%PY_SCRIPT%" %*
if errorlevel 1 (
  echo.
  echo [x] 运行中出现错误，请查看上方信息。
)

:end
echo.
echo =========================================
echo 程序已结束或出错，按任意键关闭窗口...
pause >nul