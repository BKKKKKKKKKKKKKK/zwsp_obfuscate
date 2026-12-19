#!/usr/bin/env bash
# run.sh —— 零宽字符混淆工具 一键启动
# 用法:
#   ./run.sh                          交互模式（粘贴文本，输入 END 结束）
#   ./run.sh --text "测试"            直接传文本
#   ./run.sh --input a.txt            从文件读取
#   ./run.sh --decode out.txt         解码
#   ./run.sh --mode bitencode         切模式
# 所有参数都会原样透传给 zwsp_obfuscate.py

set -euo pipefail

# ---- 切到脚本所在目录，保证从任何地方调用都能找到 py ----
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PY_SCRIPT="zwsp_obfuscate.py"

# ---- 挑选 Python 解释器 ----
if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "[x] 未找到 Python，请先安装 Python 3.7+"
  exit 1
fi

# ---- 版本检查 ----
if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3,7) else 1)' 2>/dev/null; then
  echo "[x] 需要 Python 3.7+，当前: $("$PY" --version 2>&1)"
  exit 1
fi

# ---- 主脚本存在性检查 ----
if [[ ! -f "$PY_SCRIPT" ]]; then
  echo "[x] 找不到 $PY_SCRIPT，请确认它和 run.sh 在同一目录"
  exit 1
fi

# ---- 执行（无参数 = 交互模式） ----
exec "$PY" "$PY_SCRIPT" "$@"