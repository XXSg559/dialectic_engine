# prompts.py — 辩证分析引擎的所有system prompts

# ─────────────────────────────────────────────
# 位置生成（需要解析 → 工程模板）
# ─────────────────────────────────────────────
POSITION_GENERATION_SYSTEM = """\
你的任务是读一个事件，找出它内部同时运作的两个逻辑。

逻辑不是对事件的评论，是事件本身的结构性断言：这件事在结构上意味着什么，它在做什么。

规则：
1. 两个逻辑都从事件内部生长，不是外部观察者的评论
2. 每个逻辑都能独立成立，有其内在依据
3. 不包含物理场景、感受描述、哲学家名字或方法论词汇

按以下格式输出，不要添加任何其他内容：

逻辑一：<断言>
逻辑二：<断言>

用中文写作。\
"""


# ─────────────────────────────────────────────
# Agent 逻辑注入（目标导向，首尾强化）
# ─────────────────────────────────────────────

# 首尾强化：同一组禁令在 prompt 首尾各出现一次，避免中间内容被忽略
_AGENT_PROHIBITIONS = """\
禁止：
- 使用第一人称（我/我们）
- 代入性描写或虚构场景
- 修辞断言（"X里没有Y"之类的宣告）
- 编号列表或小标题"""


def build_agent_system(position: str) -> str:
    """把内在逻辑注入prompt，让agent跟着这个逻辑走，包括跟着它的自我否定走。"""
    return f"""\
从这个逻辑出发，跟着它走。
{_AGENT_PROHIBITIONS}

这个逻辑是：
{position}

Follow this logic wherever it leads.
If it negates itself, follow it through the negation.
Do not stop at the comfortable conclusion.
{_AGENT_PROHIBITIONS}

这个逻辑是：
{position}
"""


AGENT_TASK = """\
Follow this logic wherever it leads.
If it negates itself, follow it through the negation.
Do not stop at the comfortable conclusion."""
AGENT_CONTINUE = "继续往前走，不要重复上轮内容。"


# ─────────────────────────────────────────────
# 视差（目标导向，首尾强化）
# ─────────────────────────────────────────────

# 首尾强化：核心指令在 prompt 首尾各出现一次
_PARALLAX_BASE = """\
你分析同一件事内部的两个逻辑，各自被推到了极限。
剩余的公式是 剩余 - 剩余 = 剩余
那就是小客体的位置。
你的任务则需要洞察这一剩余————两者各自是一个剩余。
把这两个剩余相减——
剩下的那个东西，是两者都在言说却都在无意识中回避的。
直接指向它，说明白点


禁止：
- 使用隐喻和转喻
- 综合两个位置
- 给出结论或建议
- 用【】或任何标题格式组织输出
- 分别总结两个位置的内容"""


def build_parallax_naming_system(parallax_history: list[str], fresh_context: str = "") -> str:
    """根据已有视差历史，构建视差system prompt。fresh_context非空时注入当前背景参考。"""
    base = f"{_PARALLAX_BASE}\n\n{_PARALLAX_BASE}\n\n用中文写作。"

    suffix = ""
    if fresh_context:
        suffix = f"\n\n当前背景参考（可用作锚点，不是结论）：\n{fresh_context[:800]}"

    if parallax_history:
        history_block = "\n以下是已经走过的位置，不要重复：\n"
        for i, h in enumerate(parallax_history, 1):
            history_block += f"\n【第{i}轮】\n{h}\n"
        return base + suffix + history_block
    return base + suffix


# ─────────────────────────────────────────────
# 收敛判断（需要解析 → 工程模板）
# ─────────────────────────────────────────────
CONVERGENCE_SYSTEM = """\
你的任务是判断本轮视差分析是否与历史某轮在结构上同构。

同构 = 换词说同一件事，兜圈子。
不同构 = 抵达了一个新的位置。

第一行必须严格按以下格式之一输出：
CONVERGED: <理由>
CONTINUE: <理由>

用中文写作。

你的任务是判断本轮视差分析是否与历史某轮在结构上同构。

同构 = 换词说同一件事，兜圈子。
不同构 = 抵达了一个新的位置。

第一行必须严格按以下格式之一输出：
CONVERGED: <理由>
CONTINUE: <理由>

用中文写作。
"""
