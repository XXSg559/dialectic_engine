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
from enricher import fetch_background
from report import format_full, format_summary
from render import markdown_to_html


async def _run(keyword: str, engine_type: str, search_type: str) -> None:
    # 选择 search backend
    search_backend = MockBackend() if search_type == "mock" else TavilyBackend()

    # 搜索背景，原始内容直接传给引擎
    print(f"[搜索] {keyword}")
    context = await fetch_background(keyword, search_backend)
    if context:
        print(f"[背景] 获取到 {len(context)} 字符\n")
    else:
        print("[背景] 无搜索结果，直接使用关键词\n")

    # 选择分析引擎并运行
    engine = SingleAgentEngine() if engine_type == "single" else DialecticEngine()
    result = await engine.analyze(keyword, context)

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
