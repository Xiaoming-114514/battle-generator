#!/usr/bin/env bash
# 战役生成器 — Linux/macOS 一键启动
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 找 Python
PYTHON=""
for cmd in python3 python; do
    if command -v "$cmd" &>/dev/null; then
        PYTHON="$cmd"
        break
    fi
done

if [ -z "$PYTHON" ]; then
    echo "[错误] 未找到 Python，请先安装 Python 3.10+"
    exit 1
fi

echo "使用 Python: $PYTHON"
echo ""
"$PYTHON" start.py "$@"
