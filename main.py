#!/usr/bin/env python3
# main.py — 辩证分析引擎入口

import asyncio
import sys
from loop import run_dialectic

DEFAULT_EVENT = (
    "纯粹的有与纯粹的无"
)


def main():
    if len(sys.argv) > 1:
        # 从命令行参数读取事件
        event = " ".join(sys.argv[1:])
    else:
        # 使用默认示例事件
        print("未提供事件描述，使用内置示例事件。")
        print("用法：python main.py <事件描述>\n")
        event = DEFAULT_EVENT

    asyncio.run(run_dialectic(event))


if __name__ == "__main__":
    main()
