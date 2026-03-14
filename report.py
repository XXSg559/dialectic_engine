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

    if result.context:
        lines += ["", "---", "", "## 背景信息", "", result.context, ""]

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
