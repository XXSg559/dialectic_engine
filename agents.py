# agents.py — 异步调用DeepSeek API的Agent层

import asyncio
import os
from openai import AsyncOpenAI
from prompts import (
    POSITION_GENERATION_SYSTEM,
    build_agent_system,
    AGENT_TASK,
    AGENT_CONTINUE,
    build_parallax_naming_system,
    CONVERGENCE_SYSTEM,
)

# ─────────────────────────────────────────────
# 客户端初始化
# ─────────────────────────────────────────────
def _make_client() -> AsyncOpenAI:
    api_key = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("deepseek")
    if not api_key:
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


async def _chat(
    client: AsyncOpenAI,
    system: str,
    user: str,
    model: str = "deepseek-chat",
) -> str:
    """通用单轮chat调用。"""
    response = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return response.choices[0].message.content.strip()


async def _chat_agent(
    client: AsyncOpenAI,
    system: str,
    prev_output: str = None,
    model: str = "deepseek-chat",
    min_len: int = 80,
) -> str:
    """agent专用chat：system锁定逻辑，user/assistant构成对话。输出过短自动重试。"""
    def _build_messages():
        msgs = [{"role": "system", "content": system}]
        if prev_output:
            msgs.append({"role": "user", "content": AGENT_TASK})
            msgs.append({"role": "assistant", "content": prev_output})
            msgs.append({"role": "user", "content": AGENT_CONTINUE})
        else:
            msgs.append({"role": "user", "content": AGENT_TASK})
        return msgs

    response = await client.chat.completions.create(model=model, messages=_build_messages())
    result = response.choices[0].message.content.strip()
    if len(result) < min_len:
        response = await client.chat.completions.create(model=model, messages=_build_messages())
        result = response.choices[0].message.content.strip()
    return result


# ─────────────────────────────────────────────
# 位置生成（循环外仅执行一次）
# ─────────────────────────────────────────────
def _parse_positions(raw: str) -> tuple[str, str]:
    """解析 '逻辑一：…' / '逻辑二：…' 行，fallback时不崩溃。"""
    pos_a = pos_b = ""
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("逻辑一：") or line.startswith("逻辑一:"):
            pos_a = line.split("：", 1)[-1].split(":", 1)[-1].strip()
        elif line.startswith("逻辑二：") or line.startswith("逻辑二:"):
            pos_b = line.split("：", 1)[-1].split(":", 1)[-1].strip()
    if not pos_a:
        pos_a = "这个事件声称在保护某种秩序，而这种保护本身就是对秩序的破坏"
    if not pos_b:
        pos_b = "这个事件的运转依赖于它必须永远无法实现的目标"
    return pos_a, pos_b


async def run_position_generation(event: str, context: str = "") -> tuple[str, str]:
    """
    从事件中生成两个内在逻辑（逻辑一/逻辑二）。
    context为可选背景信息，注入user message。
    返回 (logic_a, logic_b)。
    """
    client = _make_client()
    user_content = f"事件：{event}"
    if context:
        user_content += f"\n\n背景信息：\n{context}"
    raw = await _chat(client, POSITION_GENERATION_SYSTEM, user_content)
    return _parse_positions(raw)


# ─────────────────────────────────────────────
# 并行调用A和B（真正同时、互不知晓）
# ─────────────────────────────────────────────
async def run_ab_parallel(
    event: str,
    position_a: str,
    position_b: str,
    prev_a: str = None,
    prev_b: str = None,
) -> tuple[str, str]:
    """
    并发运行Agent A和Agent B，各从其内在逻辑展开。
    两者真正同时启动，互不知晓对方输出，不知道有另一个agent。
    prev_a/prev_b为上轮各自输出，供跨轮深化。
    返回 (output_a, output_b)。
    """
    client = _make_client()
    output_a, output_b = await asyncio.gather(
        _chat_agent(client, build_agent_system(position_a), prev_output=prev_a),
        _chat_agent(client, build_agent_system(position_b), prev_output=prev_b),
    )
    return output_a, output_b


async def run_parallax_naming(
    output_a: str,
    output_b: str,
    parallax_history: list[str] | None = None,
    fresh_context: str = "",
) -> str:
    """
    视差命名：输入两个逻辑展开后的完整文本，输出自由段落式视差分析。
    parallax_history为已有视差分析全文列表，用于约束不重复。
    fresh_context为本轮动态搜索结果，仅注入视差命名，不流向agent。
    """
    if parallax_history is None:
        parallax_history = []
    client = _make_client()
    system = build_parallax_naming_system(parallax_history, fresh_context)
    user_content = (
        "【其一】\n"
        f"{output_a}\n\n"
        "【其二】\n"
        f"{output_b}"
    )
    return await _chat(client, system, user_content, model="deepseek-reasoner")


async def run_convergence_check(parallax_history: list[str], curr_parallax: str) -> str:
    """
    收敛判断：比较当前轮视差分析与历史所有轮次。
    返回以 CONVERGED: 或 CONTINUE: 开头的字符串。
    """
    client = _make_client()
    history_block = ""
    for i, h in enumerate(parallax_history, 1):
        history_block += f"【第{i}轮视差分析】\n{h}\n\n"
    user_content = (
        f"{history_block}"
        f"【本轮视差分析】\n{curr_parallax}"
    )
    return await _chat(client, CONVERGENCE_SYSTEM, user_content)
