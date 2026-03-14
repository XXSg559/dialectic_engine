# Application Pipeline Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add input enrichment (keyword → deep search → event description), pluggable analysis engine, and report rendering (markdown + newspaper-style HTML) to the dialectic engine.

**Architecture:** Three new layers wrap the existing engine: `SearchBackend` (pluggable keyword→context), `AnalysisEngine` (pluggable pipeline, returns structured `AnalysisResult`), and `ReportFormatter` + `HtmlRenderer` (markdown + CSS-styled HTML). The existing `loop.py` is minimally modified to return `AnalysisResult` alongside its current streaming output. A new `run.py` replaces `main.py` as the primary CLI entry point.

**Tech Stack:** Python asyncio, OpenAI SDK (DeepSeek), Tavily (existing), `markdown` library (new dep), dataclasses

---

## File Map

| File | Action | Responsibility |
|------|--------|----------------|
| `models.py` | Create | `RoundResult`, `AnalysisResult` dataclasses |
| `backends.py` | Create | `SearchBackend` ABC, `TavilyBackend`, `MockBackend` |
| `engines.py` | Create | `AnalysisEngine` ABC, `DialecticEngine`, `SingleAgentEngine` |
| `loop.py` | Modify | `run_dialectic` returns `AnalysisResult` (prints unchanged) |
| `enricher.py` | Create | keyword → search → structured event description |
| `report.py` | Create | `format_full` + `format_summary` → markdown |
| `render.py` | Create | markdown → newspaper-style HTML |
| `run.py` | Create | CLI: `python run.py "keyword" [--engine full\|single] [--search tavily\|mock]` |
| `tests/test_models.py` | Create | Unit tests for dataclasses |
| `tests/test_backends.py` | Create | Unit tests for MockBackend + protocol |
| `tests/test_report.py` | Create | Unit tests for format_full + format_summary |
| `tests/test_render.py` | Create | Unit tests for markdown_to_html |

---

## Chunk 1: Data Models

### Task 1: AnalysisResult + RoundResult

**Files:**
- Create: `dialectic_engine/models.py`
- Create: `dialectic_engine/tests/test_models.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_models.py
from models import RoundResult, AnalysisResult

def test_round_result_creation():
    r = RoundResult(round_num=1, output_a="a expanded", output_b="b expanded", parallax="the gap")
    assert r.round_num == 1
    assert r.parallax == "the gap"

def test_analysis_result_final_parallax():
    r = RoundResult(1, "a", "b", "gap1")
    result = AnalysisResult(event="test event", logic_a="logic a", logic_b="logic b", rounds=[r], converged_at=1)
    assert result.final_parallax == "gap1"

def test_analysis_result_no_rounds_raises():
    result = AnalysisResult(event="e", logic_a="a", logic_b="b", rounds=[], converged_at=None)
    try:
        _ = result.final_parallax
        assert False, "should raise"
    except IndexError:
        pass
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd dialectic_engine && python -m pytest tests/test_models.py -v
```
Expected: `ModuleNotFoundError: No module named 'models'`

- [ ] **Step 3: Implement models.py**

```python
# models.py
from dataclasses import dataclass, field

@dataclass
class RoundResult:
    round_num: int
    output_a: str
    output_b: str
    parallax: str

@dataclass
class AnalysisResult:
    event: str
    logic_a: str
    logic_b: str
    rounds: list[RoundResult] = field(default_factory=list)
    converged_at: int | None = None

    @property
    def final_parallax(self) -> str:
        return self.rounds[-1].parallax
```

- [ ] **Step 4: Run tests**

```bash
python -m pytest tests/test_models.py -v
```
Expected: 3 passed

- [ ] **Step 5: Add conftest.py for test import resolution**

```python
# tests/conftest.py
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
```

This ensures `from models import ...` works when running `python -m pytest tests/` from inside `dialectic_engine/`.

- [ ] **Step 6: Commit**

```bash
git add models.py tests/test_models.py tests/conftest.py
git commit -m "feat: add AnalysisResult and RoundResult data models"
```

---

## Chunk 2: SearchBackend

### Task 2: SearchBackend ABC + MockBackend + TavilyBackend

**Files:**
- Create: `dialectic_engine/backends.py`
- Create: `dialectic_engine/tests/test_backends.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_backends.py
import asyncio
from backends import MockBackend, SearchBackend

def test_mock_backend_returns_configured_string():
    backend = MockBackend("fake context")
    result = asyncio.run(backend.search("any query"))
    assert result == "fake context"

def test_mock_backend_default_is_empty():
    backend = MockBackend()
    result = asyncio.run(backend.search("any query"))
    assert result == ""

def test_mock_backend_is_search_backend():
    assert issubclass(MockBackend, SearchBackend)
```

- [ ] **Step 2: Run to verify failure**

```bash
python -m pytest tests/test_backends.py -v
```
Expected: `ModuleNotFoundError: No module named 'backends'`

- [ ] **Step 3: Implement backends.py**

```python
# backends.py
from abc import ABC, abstractmethod

class SearchBackend(ABC):
    @abstractmethod
    async def search(self, query: str) -> str:
        """Return context string for query, or '' if nothing found."""

class MockBackend(SearchBackend):
    def __init__(self, response: str = ""):
        self._response = response

    async def search(self, query: str) -> str:
        return self._response

class TavilyBackend(SearchBackend):
    """Wraps existing fetch_context logic from search.py."""
    async def search(self, query: str) -> str:
        from search import fetch_context
        return await fetch_context(query)

class PerplexityBackend(SearchBackend):
    """Placeholder — implement when Perplexity API key is available."""
    async def search(self, query: str) -> str:
        raise NotImplementedError("PerplexityBackend not yet implemented")
```

- [ ] **Step 4: Run tests**

```bash
python -m pytest tests/test_backends.py -v
```
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add backends.py tests/test_backends.py
git commit -m "feat: SearchBackend protocol with MockBackend and TavilyBackend"
```

---

## Chunk 3: AnalysisEngine + loop.py refactor

### Task 3: Modify loop.py to return AnalysisResult

**Files:**
- Modify: `dialectic_engine/loop.py`

The key change: `run_dialectic` builds an `AnalysisResult` alongside its existing print output and returns it. Streaming output to stdout and `_Tee` file is unchanged.

- [ ] **Step 1: Add imports to loop.py**

At the top of `loop.py`, add:
```python
from models import RoundResult, AnalysisResult
```

- [ ] **Step 2: Change run_dialectic return type and add rounds list**

Change signature to:
```python
async def run_dialectic(original_event: str) -> AnalysisResult:
```

After `parallax_history: list[str] = []`, add:
```python
rounds: list[RoundResult] = []
```

- [ ] **Step 3: Accumulate RoundResult in the loop**

After `parallax_history.append(curr_parallax)`, add:
```python
rounds.append(RoundResult(iteration, output_a, output_b, curr_parallax))
```

- [ ] **Step 4: Return AnalysisResult on convergence**

Replace the `return` after `if convergence_output.strip().startswith("CONVERGED")` block with:
```python
return AnalysisResult(original_event, logic_a, logic_b, rounds, iteration)
```

- [ ] **Step 5: Insert AnalysisResult return at max iterations**

The max-iteration path has no `return` statement — it just prints and falls through to `finally`. Insert a new `return` **after** the `print(f'\n  已达到最大迭代轮次…')` line and **before** the `finally:` block:
```python
        return AnalysisResult(original_event, logic_a, logic_b, rounds, None)
    finally:
        ...
```

> **Note:** `main.py` calls `asyncio.run(run_dialectic(event))` and ignores the return value, so its runtime behavior is unchanged. If a type checker is run, update `main.py`'s call site annotation accordingly.

> **Important for tests:** `run_dialectic` uses `_Tee` to replace `sys.stdout` for the duration of the call. Any test that calls `DialecticEngine.analyze()` against the real `run_dialectic` will corrupt pytest's stdout capture. Always mock `loop.run_dialectic` in tests — see Task 4 test for the correct pattern. `SingleAgentEngine` does NOT route through `run_dialectic`, so it is safe to call directly in tests (though it makes live API calls and should be mocked for a different reason).

- [ ] **Step 6: Verify existing behavior unchanged**

```bash
python main.py "测试事件"
```
Expected: same streaming output as before, no errors

- [ ] **Step 7: Commit**

```bash
git add loop.py
git commit -m "feat: run_dialectic returns AnalysisResult alongside streaming output"
```

### Task 4: AnalysisEngine protocol + DialecticEngine + SingleAgentEngine

**Files:**
- Create: `dialectic_engine/engines.py`
- Create: `dialectic_engine/tests/test_engines.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_engines.py
import asyncio
from unittest.mock import AsyncMock, patch
from engines import AnalysisEngine, DialecticEngine, SingleAgentEngine
from models import AnalysisResult, RoundResult

def test_dialectic_engine_is_analysis_engine():
    assert issubclass(DialecticEngine, AnalysisEngine)

def test_single_agent_engine_is_analysis_engine():
    assert issubclass(SingleAgentEngine, AnalysisEngine)

def test_dialectic_engine_returns_analysis_result():
    mock_result = AnalysisResult("event", "a", "b", [RoundResult(1, "", "", "gap")], 1)
    # IMPORTANT: always mock run_dialectic — calling it directly replaces sys.stdout
    # via _Tee, which corrupts pytest's output capture.
    with patch("loop.run_dialectic", new=AsyncMock(return_value=mock_result)):
        engine = DialecticEngine()
        result = asyncio.run(engine.analyze("test event"))
    assert isinstance(result, AnalysisResult)
    assert result.event == "event"
```

- [ ] **Step 2: Run to verify failure**

```bash
python -m pytest tests/test_engines.py -v
```
Expected: `ModuleNotFoundError: No module named 'engines'`

- [ ] **Step 3: Implement engines.py**

```python
# engines.py
from abc import ABC, abstractmethod
from models import AnalysisResult, RoundResult

class AnalysisEngine(ABC):
    @abstractmethod
    async def analyze(self, event: str) -> AnalysisResult:
        """Run analysis on event description, return structured result."""

class DialecticEngine(AnalysisEngine):
    async def analyze(self, event: str) -> AnalysisResult:
        from loop import run_dialectic
        return await run_dialectic(event)

class SingleAgentEngine(AnalysisEngine):
    """Single deepseek-reasoner call — faster, less isolated than DialecticEngine."""
    async def analyze(self, event: str) -> AnalysisResult:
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
事件：{event}"""
        client = _make_client()
        response = await client.chat.completions.create(
            model="deepseek-reasoner",
            messages=[
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": TASK.format(event=event)},
            ],
        )
        content = response.choices[0].message.content.strip()
        return AnalysisResult(
            event=event,
            logic_a="",
            logic_b="",
            rounds=[RoundResult(round_num=1, output_a="", output_b="", parallax=content)],
            converged_at=1,
        )
```

- [ ] **Step 4: Run tests**

```bash
python -m pytest tests/test_engines.py tests/test_models.py -v
```
Expected: all pass

- [ ] **Step 5: Commit**

```bash
git add engines.py tests/test_engines.py
git commit -m "feat: AnalysisEngine protocol with DialecticEngine and SingleAgentEngine"
```

---

## Chunk 4: ReportFormatter + HtmlRenderer

### Task 5: InputEnricher

**Files:**
- Create: `dialectic_engine/enricher.py`

No unit test for this one — it makes live API calls. Manual test instead.

- [ ] **Step 1: Implement enricher.py**

```python
# enricher.py
from backends import SearchBackend, TavilyBackend

_ENRICH_PROMPT = """\
以下是关于"{keyword}"的搜索结果。请用2-4句话描述这个事件：发生了什么、涉及哪些主体、核心争议是什么。不要评价，只描述事实。

搜索结果：
{context}

如果搜索结果为空，直接把关键词作为事件描述返回。"""

async def enrich_event(keyword: str, backend: SearchBackend | None = None) -> str:
    """
    把关键词扩展成完整事件描述。
    无 backend 时用 TavilyBackend；搜索结果为空时直接返回 keyword。
    """
    if backend is None:
        backend = TavilyBackend()
    context = await backend.search(keyword)
    if not context:
        return keyword
    try:
        from agents import _make_client
        client = _make_client()
        response = await client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": _ENRICH_PROMPT.format(
                keyword=keyword, context=context[:2000]
            )}],
        )
        return response.choices[0].message.content.strip()
    except Exception:
        # LLM call failed — fall back to raw keyword so the pipeline can still run
        return keyword
```

- [ ] **Step 2: Commit**

```bash
git add enricher.py
git commit -m "feat: InputEnricher — keyword to structured event description via search"
```

### Task 6: ReportFormatter

**Files:**
- Create: `dialectic_engine/report.py`
- Create: `dialectic_engine/tests/test_report.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_report.py
from models import RoundResult, AnalysisResult
from report import format_full, format_summary

def _make_result():
    rounds = [
        RoundResult(1, "output a round 1", "output b round 1", "parallax round 1"),
        RoundResult(2, "output a round 2", "output b round 2", "parallax round 2"),
    ]
    return AnalysisResult("test event", "logic a", "logic b", rounds, converged_at=2)

def test_full_report_contains_event():
    md = format_full(_make_result())
    assert "test event" in md

def test_full_report_contains_all_rounds():
    md = format_full(_make_result())
    assert "第 1 轮" in md
    assert "第 2 轮" in md
    assert "parallax round 1" in md
    assert "parallax round 2" in md

def test_full_report_contains_logics():
    md = format_full(_make_result())
    assert "logic a" in md
    assert "logic b" in md

def test_summary_contains_only_final_parallax():
    md = format_summary(_make_result())
    assert "parallax round 2" in md
    assert "parallax round 1" not in md

def test_summary_contains_event():
    md = format_summary(_make_result())
    assert "test event" in md
```

- [ ] **Step 2: Run to verify failure**

```bash
python -m pytest tests/test_report.py -v
```
Expected: `ModuleNotFoundError: No module named 'report'`

- [ ] **Step 3: Implement report.py**

```python
# report.py
from datetime import datetime
from models import AnalysisResult

def format_full(result: AnalysisResult) -> str:
    """完整版报告：含所有轮次展开过程。"""
    lines = [
        "# 辩证分析报告",
        "",
        f"**事件：** {result.event}",
        f"**生成时间：** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
    ]
    if result.converged_at:
        lines.append(f"**收敛于：** 第 {result.converged_at} 轮")
    lines += ["", "---", "", "## 起始逻辑", "", f"**逻辑一：** {result.logic_a}", "", f"**逻辑二：** {result.logic_b}", ""]

    for r in result.rounds:
        lines += ["---", "", f"## 第 {r.round_num} 轮", ""]
        if r.output_a:
            lines += ["### 逻辑一展开", "", r.output_a, ""]
        if r.output_b:
            lines += ["### 逻辑二展开", "", r.output_b, ""]
        lines += ["### 视差", "", r.parallax, ""]

    return "\n".join(lines)

def format_summary(result: AnalysisResult) -> str:
    """摘要版报告：只含事件描述和最终视差。"""
    lines = [
        "# 辩证分析",
        "",
        f"**事件：** {result.event}",
        "",
        "---",
        "",
        result.final_parallax,
        "",
    ]
    return "\n".join(lines)
```

- [ ] **Step 4: Run tests**

```bash
python -m pytest tests/test_report.py -v
```
Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add report.py tests/test_report.py
git commit -m "feat: ReportFormatter — format_full and format_summary markdown"
```

### Task 7: HtmlRenderer

**Files:**
- Create: `dialectic_engine/render.py`
- Create: `dialectic_engine/tests/test_render.py`

- [ ] **Step 1: Install markdown dependency and record it**

```bash
pip install markdown
echo "markdown" >> requirements.txt
```

If `requirements.txt` doesn't exist yet, create it with:
```
openai
markdown
```

- [ ] **Step 2: Write failing tests**

```python
# tests/test_render.py
from render import markdown_to_html

def test_output_is_html():
    html = markdown_to_html("# Title\n\nsome text")
    assert "<h1>" in html
    assert "some text" in html

def test_output_has_newspaper_css():
    html = markdown_to_html("# Title")
    assert "Georgia" in html
    assert "font-family" in html

def test_output_is_complete_html_document():
    html = markdown_to_html("# Title")
    assert "<!DOCTYPE html>" in html
    assert "</html>" in html
```

- [ ] **Step 3: Run to verify failure**

```bash
python -m pytest tests/test_render.py -v
```
Expected: `ModuleNotFoundError: No module named 'render'`

- [ ] **Step 4: Implement render.py**

```python
# render.py
import markdown as md_lib

_NEWSPAPER_CSS = """
body {
    font-family: Georgia, 'Times New Roman', serif;
    max-width: 860px;
    margin: 0 auto;
    padding: 2em 3em;
    background: #faf9f6;
    color: #1a1a1a;
    line-height: 1.75;
}
h1 {
    font-size: 2.4em;
    font-weight: bold;
    border-bottom: 3px double #1a1a1a;
    padding-bottom: 0.3em;
    margin-bottom: 0.2em;
    letter-spacing: -0.02em;
}
h2 {
    font-size: 1.4em;
    border-bottom: 1px solid #aaa;
    padding-bottom: 0.2em;
    margin-top: 2em;
    font-variant: small-caps;
}
h3 {
    font-size: 1.1em;
    margin-top: 1.5em;
    font-style: italic;
    font-weight: normal;
}
p {
    text-align: justify;
    margin: 0.8em 0;
}
hr {
    border: none;
    border-top: 1px solid #ccc;
    margin: 2em 0;
}
strong { font-weight: bold; }
"""

def markdown_to_html(markdown_text: str, title: str = "辩证分析") -> str:
    """将 markdown 文本转换为带报纸排版样式的完整 HTML 文档。"""
    body = md_lib.markdown(markdown_text, extensions=["extra"])
    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>{_NEWSPAPER_CSS}
    </style>
</head>
<body>
{body}
</body>
</html>"""
```

- [ ] **Step 5: Run tests**

```bash
python -m pytest tests/test_render.py -v
```
Expected: 3 passed

- [ ] **Step 6: Commit**

```bash
git add render.py tests/test_render.py
git commit -m "feat: HtmlRenderer — markdown to newspaper-style HTML"
```

---

## Chunk 5: CLI

### Task 8: New CLI run.py

**Files:**
- Create: `dialectic_engine/run.py`

- [ ] **Step 1: Implement run.py**

```python
#!/usr/bin/env python3
"""
辩证分析引擎 CLI

用法：
    python run.py "关键词或事件描述"
    python run.py "关键词" --engine single
    python run.py "关键词" --engine full --search mock
"""
import argparse
import asyncio
from datetime import datetime
from pathlib import Path

from backends import TavilyBackend, MockBackend
from engines import DialecticEngine, SingleAgentEngine
from enricher import enrich_event
from report import format_full, format_summary
from render import markdown_to_html


async def _run(keyword: str, engine_type: str, search_type: str) -> None:
    # 选择 search backend
    search_backend = MockBackend() if search_type == "mock" else TavilyBackend()

    # 输入增强：关键词 → 结构化事件描述
    print(f"[输入增强] 搜索：{keyword}")
    event = await enrich_event(keyword, search_backend)
    print(f"[事件描述] {event}\n")

    # 选择分析引擎并运行
    engine = SingleAgentEngine() if engine_type == "single" else DialecticEngine()
    result = await engine.analyze(event)

    # 写入报告
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path("outputs") / timestamp
    out_dir.mkdir(parents=True, exist_ok=True)

    full_md = format_full(result)
    summary_md = format_summary(result)

    (out_dir / "report_full.md").write_text(full_md, encoding="utf-8")
    (out_dir / "report_summary.md").write_text(summary_md, encoding="utf-8")
    (out_dir / "report_full.html").write_text(markdown_to_html(full_md, title=keyword), encoding="utf-8")
    (out_dir / "report_summary.html").write_text(markdown_to_html(summary_md, title=keyword), encoding="utf-8")

    print(f"\n[完成] 报告写入 {out_dir}/")
    print(f"  report_summary.html  ← 摘要版（推荐分享）")
    print(f"  report_full.html     ← 完整版（含过程）")


def main():
    parser = argparse.ArgumentParser(description="辩证分析引擎")
    parser.add_argument("keyword", help="事件关键词或描述")
    parser.add_argument("--engine", choices=["full", "single"], default="full",
                        help="分析引擎类型（默认：full）")
    parser.add_argument("--search", choices=["tavily", "mock"], default="tavily",
                        help="搜索后端（默认：tavily）")
    args = parser.parse_args()
    asyncio.run(_run(args.keyword, args.engine, args.search))


if __name__ == "__main__":
    main()
```

> **Dual-output note:** When using `--engine full`, `DialecticEngine` calls `run_dialectic` which still writes its own raw stream log to `outputs/output_<timestamp>.md` (flat). `run.py` then also writes formatted reports to `outputs/<timestamp>/report_*.{md,html}` (subdirectory). Both exist side-by-side; the flat file is the raw stream, the subdirectory contains the formatted reports.

- [ ] **Step 2: Smoke test with mock search + single engine**

```bash
cd dialectic_engine
python run.py "加沙停火" --engine single --search mock
```
Expected: `outputs/YYYYMMDD_HHMMSS/` 目录生成，含4个文件（report_full.md, report_summary.md, report_full.html, report_summary.html）

- [ ] **Step 3: Open HTML to verify newspaper style**

```bash
open outputs/$(ls -t outputs | head -1)/report_summary.html
```
Expected: 浏览器打开，报纸排版，衬线字体，大标题

- [ ] **Step 4: Smoke test with full engine**

```bash
python run.py "加沙停火" --engine full --search mock
```
Expected: 同上，但分析过程更完整

- [ ] **Step 5: Commit**

```bash
git add run.py
git commit -m "feat: new CLI run.py with --engine and --search flags"
```

---

## Final: Run all tests

- [ ] **Run full test suite**

```bash
cd dialectic_engine && python -m pytest tests/ -v
```
Expected: all pass

- [ ] **Commit if any fixes needed**

```bash
git add -p
git commit -m "fix: test suite cleanup"
```
