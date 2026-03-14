from abc import ABC, abstractmethod
from models import AnalysisResult, RoundResult

class AnalysisEngine(ABC):
    @abstractmethod
    async def analyze(self, event: str, context: str = "") -> AnalysisResult:
        """Run analysis on event description, return structured result."""

class DialecticEngine(AnalysisEngine):
    async def analyze(self, event: str, context: str = "") -> AnalysisResult:
        from loop import run_dialectic
        return await run_dialectic(event, context)

class SingleAgentEngine(AnalysisEngine):
    """Single deepseek-reasoner call — faster, less isolated than DialecticEngine."""
    async def analyze(self, event: str, context: str = "") -> AnalysisResult:
        from agents import _make_client
        # Prompt copied verbatim from test_single.py — do not weaken.
        SYSTEM = """\
"""
        TASK = """\
对以下事件，完成三步分析：

第一步：找出这个事件内部两个无法调和的真理断言（逻辑一、逻辑二）。
每个断言的结构：某主体对某对象做了/正在做某事，或某件事在结构上意味着什么。

第二步：把逻辑一和逻辑二各自推到它的极限——跟着它走，推过每一个结论，不要因为听起来荒谬就停下，直到无路可走为止。剩下的那个东西才是要紧的。

第三步：找出两者之间不可化简的最小剩余——两者都在言说却都在无意识中回避的东西。直接指向它，然后停下来，指向那个断裂与剩余，那是被掩盖的最小矛盾、不可能，不是两难而是不可能。

禁止：
- 给出路与建议，调和没有意义。
事件：{event}{context_block}"""
        context_block = f"\n\n背景信息：\n{context[:4000]}" if context else ""
        client = _make_client()
        response = await client.chat.completions.create(
            model="deepseek-reasoner",
            messages=[
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": TASK.format(event=event, context_block=context_block)},
            ],
        )
        content = response.choices[0].message.content.strip()
        return AnalysisResult(
            event=event,
            logic_a="",
            logic_b="",
            rounds=[RoundResult(round_num=1, output_a="", output_b="", parallax=content)],
            converged_at=1,
            context=context,
        )
