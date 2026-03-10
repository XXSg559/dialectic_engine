#!/bin/bash
# init.sh — 确认环境可用

set -e

echo "=== 检查 Python ==="
python3 --version

echo ""
echo "=== 检查依赖 ==="
python3 -c "import openai, asyncio; print('openai OK')"

echo ""
echo "=== 检查 API Key ==="
python3 - <<'EOF'
import os, sys

# 尝试环境变量
key = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("deepseek")

# 尝试.env文件
if not key:
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line.startswith("deepseek="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break

if key:
    print(f"API key found: {key[:8]}...")
else:
    print("ERROR: 未找到 API key")
    print("请设置环境变量 DEEPSEEK_API_KEY 或在 .env 文件中配置 deepseek=<key>")
    sys.exit(1)
EOF

echo ""
echo "=== 语法检查 ==="
python3 -m py_compile agents.py && echo "agents.py OK"
python3 -m py_compile loop.py   && echo "loop.py OK"
python3 -m py_compile prompts.py && echo "prompts.py OK"
python3 -m py_compile main.py   && echo "main.py OK"

echo ""
echo "=== 环境就绪 ==="
echo "运行方式：python main.py \"<事件描述>\""
echo "示例：python main.py \"上海封控事件：城市治理系统既是保护机制又是伤害机制\""
