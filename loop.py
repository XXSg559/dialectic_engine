# loop.py — 辩证迭代主循环

import asyncio
import os
import sys
from datetime import datetime
from agents import (
    run_position_generation,
    run_ab_parallel,
    run_parallax_naming,
    run_convergence_check,
)
from search import fetch_context
from models import RoundResult, AnalysisResult

MAX_ITERATIONS = 5  # 最多迭代轮次，防止无限循环


def _print_separator(char: str = "─", width: int = 60) -> None:
    print(char * width)


def _format_round_header(n: int) -> str:
    return f"\n{'═' * 60}\n  第 {n} 轮\n{'═' * 60}"


async def run_dialectic(original_event: str, prefetched_context: str = "") -> AnalysisResult:
    """
    主辩证循环：
      步骤0  搜索事件背景
      步骤1  生成两个内在逻辑（循环外只跑一次）
      每轮:
        步骤2  逻辑一 & 逻辑二 并行展开
        步骤3  本轮动态背景搜索（结果只流向视差）
        步骤4  视差命名
        步骤5  收敛判断（第2轮起）
    输出同步写入 outputs/output_<timestamp>.md
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs("outputs", exist_ok=True)
    output_path = f"outputs/output_{timestamp}.md"
    tee = _Tee(output_path)
    original_stdout = sys.stdout
    sys.stdout = tee

    try:
        print(f"\n{'★' * 60}")
        print("  辩证分析引擎启动")
        print(f"{'★' * 60}")
        print(f"\n【原始事件】\n{original_event}\n")
        print(f"[输出同步写入] {output_path}\n")

        parallax_history: list[str] = []
        rounds: list[RoundResult] = []
        prev_output_a: str = None
        prev_output_b: str = None

        # ── 步骤0：搜索事件背景（有外部预取时跳过）────────────
        if prefetched_context:
            context = prefetched_context
            print("\n[步骤0] 使用外部预取背景（跳过搜索）。")
        else:
            print("\n[步骤0] 搜索事件背景…")
            context = await fetch_context(original_event)
        if context:
            _print_separator()
            print("[背景信息]")
            print(context[:500] + ("…" if len(context) > 500 else ""))

        # ── 步骤1：生成内在逻辑（循环外只跑一次） ────────────
        _print_separator()
        print("\n[步骤1] 生成内在逻辑…")
        logic_a, logic_b = await run_position_generation(original_event, context)

        _print_separator()
        print(f"[逻辑一] {logic_a}")
        print(f"[逻辑二] {logic_b}")

        for iteration in range(1, MAX_ITERATIONS + 1):
            print(_format_round_header(iteration))

            # ── 步骤2：逻辑一 & 逻辑二 并行展开 ─────────────
            print("\n[步骤2] 逻辑一 & 逻辑二 并行展开中…")
            output_a, output_b = await run_ab_parallel(
                original_event, logic_a, logic_b,
                prev_output_a, prev_output_b,
            )

            _print_separator()
            print(f"[逻辑一]\n{output_a}")
            _print_separator()
            print(f"[逻辑二]\n{output_b}")

            # ── 步骤3：本轮动态搜索（结果只流向视差，不流向agent） ──
            round_query = f"{original_event}（第{iteration}轮）"
            fresh_ctx = await fetch_context(round_query)

            # ── 步骤4：视差命名 ───────────────────────────────
            _print_separator()
            print("[步骤4] 视差命名中…")
            curr_parallax = await run_parallax_naming(output_a, output_b, parallax_history, fresh_ctx)

            _print_separator()
            print("[视差分析]")
            print(curr_parallax)

            parallax_history.append(curr_parallax)
            rounds.append(RoundResult(iteration, output_a, output_b, curr_parallax))

            # ── 步骤5：收敛判断（第2轮起） ───────────────────
            if len(parallax_history) >= 2:
                _print_separator()
                print("[步骤5] 收敛判断中…")
                convergence_output = await run_convergence_check(parallax_history[:-1], curr_parallax)

                _print_separator()
                print("[收敛判断]")
                print(convergence_output)

                if convergence_output.strip().startswith("CONVERGED"):
                    _print_separator("═", 60)
                    print(f"\n  辩证过程收敛于第 {iteration} 轮。")
                    _print_separator("═", 60)
                    return AnalysisResult(original_event, logic_a, logic_b, rounds, iteration, prefetched_context)
            else:
                print("\n[步骤5] 第一轮，跳过收敛检查。")

            # ── 更新上轮输出，供下轮跨轮深化 ─────────────────
            prev_output_a = output_a
            prev_output_b = output_b

        # 达到最大轮次
        _print_separator("═", 60)
        print(f"\n  已达到最大迭代轮次（{MAX_ITERATIONS}轮），辩证过程终止。")
        _print_separator("═", 60)
        return AnalysisResult(original_event, logic_a, logic_b, rounds, None, prefetched_context)

    finally:
        sys.stdout = original_stdout
        tee.close()
        print(f"[完成] 输出已写入 {output_path}")


# ─────────────────────────────────────────────
# 工具类（放在末尾，不遮挡主流程）
# ─────────────────────────────────────────────

class _Tee:
    """同时写入stdout和文件的输出器。"""
    def __init__(self, filepath: str):
        self._file = open(filepath, "w", encoding="utf-8")
        self._stdout = sys.stdout

    def write(self, data: str) -> int:
        self._stdout.write(data)
        self._file.write(data)
        return len(data)

    def flush(self):
        self._stdout.flush()
        self._file.flush()

    def close(self):
        self._file.close()

    @property
    def encoding(self):
        return self._stdout.encoding

    @property
    def errors(self):
        return self._stdout.errors

    def fileno(self):
        return self._stdout.fileno()

    def isatty(self):
        return self._stdout.isatty()
