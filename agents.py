# agents.py — 异步调用DeepSeek API的Agent层

import asyncio
import os
from openai import AsyncOpenAI
from prompts import (
    AGENT_A_SYSTEM,
    AGENT_B_SYSTEM,
    CRACK_NAMING_SYSTEM,
    CONVERGENCE_SYSTEM,
)

# ─────────────────────────────────────────────
# 客户端初始化
# ─────────────────────────────────────────────
def _make_client() -> AsyncOpenAI:
    api_key = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("deepseek")
    if not api_key:
        # 尝试从.env文件读取
        env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("deepseek="):
                        api_key = line.split("=", 1)[1].strip().strip('"').strip("'")
                        break
    if not api_key:
        raise RuntimeError("未找到DeepSeek API key，请设置环境变量 DEEPSEEK_API_KEY 或在.env中配置 deepseek=<key>")
    return AsyncOpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com",
    )


async def _chat(client: AsyncOpenAI, system: str, user: str, model: str = "deepseek-chat") -> str:
    """单次chat调用，返回文本内容。"""
    response = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return response.choices[0].message.content.strip()


# ─────────────────────────────────────────────
# 并行调用A和B（真正同时、互不知晓）
# ─────────────────────────────────────────────
async def run_ab_parallel(event: str) -> tuple[str, str]:
    """
    并发运行Agent A（象征界读法）和Agent B（症候读法）。
    两者真正同时启动，互不知晓对方输出。
    返回 (output_a, output_b)。
    """
    client = _make_client()
    output_a, output_b = await asyncio.gather(
        _chat(client, AGENT_A_SYSTEM, event),
        _chat(client, AGENT_B_SYSTEM, event),
    )
    return output_a, output_b


async def run_crack_naming(output_a: str, output_b: str) -> str:
    """
    裂缝命名：输入A和B的分析，输出视差诊断 + Real定位 + X！命名。
    """
    client = _make_client()
    user_content = (
        "【象征界读法（A）】\n"
        f"{output_a}\n\n"
        "【症候读法（B）】\n"
        f"{output_b}"
    )
    return await _chat(client, CRACK_NAMING_SYSTEM, user_content)


async def run_convergence_check(prev_x: str, curr_x: str) -> str:
    """
    收敛判断：比较上一轮X！和这一轮X！。
    返回以 CONVERGED: 或 CONTINUE: 开头的字符串。
    """
    client = _make_client()
    user_content = (
        "【上一轮X！】\n"
        f"{prev_x}\n\n"
        "【这一轮X！】\n"
        f"{curr_x}"
    )
    return await _chat(client, CONVERGENCE_SYSTEM, user_content)


def extract_x(crack_output: str) -> str:
    """
    从裂缝命名输出中提取【裂缝命名】那一行的X！。
    如果无法精确提取，返回整个crack_output的最后一行非空内容。
    """
    for line in crack_output.splitlines():
        if "裂缝命名" in line or line.strip().startswith("因此"):
            # 去掉标签前缀，保留核心命名
            text = line.split("】", 1)[-1].strip() if "】" in line else line.strip()
            if text:
                return text
    # fallback：返回最后一行非空内容
    lines = [l.strip() for l in crack_output.splitlines() if l.strip()]
    return lines[-1] if lines else crack_output
