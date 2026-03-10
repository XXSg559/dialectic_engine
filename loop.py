# loop.py — 辩证迭代主循环

import asyncio
from agents import (
    run_ab_parallel,
    run_crack_naming,
    run_convergence_check,
    extract_x,
)

MAX_ITERATIONS = 5  # 最多迭代轮次，防止无限循环


def _print_separator(char: str = "─", width: int = 60) -> None:
    print(char * width)


def _format_round_header(n: int) -> str:
    return f"\n{'═' * 60}\n  第 {n} 轮\n{'═' * 60}"


async def run_dialectic(original_event: str) -> None:
    """
    主辩证循环。
    - 每轮：并发运行A和B → 裂缝命名 → 收敛判断
    - 迭代时：将原始事件 + 当前X！一起作为下一轮输入（保留具体性锚点）
    - 收敛或达到最大轮次时终止
    """
    print(f"\n{'★' * 60}")
    print("  辩证分析引擎启动")
    print(f"{'★' * 60}")
    print(f"\n【原始事件】\n{original_event}\n")

    prev_x: str | None = None
    current_event = original_event  # 第一轮直接用原始事件

    for iteration in range(1, MAX_ITERATIONS + 1):
        print(_format_round_header(iteration))

        # ── 1. 并发运行A和B ──────────────────────────────
        print("\n[运行中] 象征界读法（A）& 症候读法（B）并行分析中…")
        output_a, output_b = await run_ab_parallel(current_event)

        _print_separator()
        print("[象征界读法 / Agent A]")
        print(output_a)

        _print_separator()
        print("[症候读法 / Agent B]")
        print(output_b)

        # ── 2. 裂缝命名 ──────────────────────────────────
        _print_separator()
        print("[运行中] 裂缝命名中…")
        crack_output = await run_crack_naming(output_a, output_b)

        _print_separator()
        print("[裂缝命名 / 视差 + Real]")
        print(crack_output)

        curr_x = extract_x(crack_output)

        _print_separator("─", 60)
        print(f"[本轮X！] {curr_x}")

        # ── 3. 收敛判断（第一轮跳过，没有prev_x可比） ──────
        if prev_x is not None:
            _print_separator()
            print("[运行中] 收敛判断中…")
            convergence_output = await run_convergence_check(prev_x, curr_x)

            _print_separator()
            print("[收敛判断]")
            print(convergence_output)

            if convergence_output.strip().startswith("CONVERGED"):
                _print_separator("═", 60)
                print(f"\n  辩证过程收敛于第 {iteration} 轮。")
                print(f"  最终命名：{curr_x}")
                _print_separator("═", 60)
                return
        else:
            print("\n[收敛判断] 第一轮，跳过收敛检查。")

        # ── 4. 准备下一轮输入（保留原始事件锚点）──────────
        prev_x = curr_x
        current_event = (
            f"原始事件：{original_event}\n\n"
            f"当前分析停在：{curr_x}\n\n"
            "请在这个张力下重新运行辩证分析。"
        )

    # 达到最大轮次
    _print_separator("═", 60)
    print(f"\n  已达到最大迭代轮次（{MAX_ITERATIONS}轮），辩证过程终止。")
    print(f"  最终命名：{prev_x}")
    _print_separator("═", 60)
