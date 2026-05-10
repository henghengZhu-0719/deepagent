import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, str(Path(__file__).parent))

from agents.mainagent.config import Settings
from agents.mainagent.agent import AgentService


async def main():
    config = Settings.from_env()
    service = AgentService(config)
    service.init()

    print("=" * 50)
    print("深度研究 Agent 已启动，输入问题开始聊天")
    print("输入 exit 或 quit 退出")
    print("=" * 50)

    while True:
        try:
            user_input = input("\n你: ")
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if user_input.lower() in ("exit", "quit"):
            print("再见！")
            break

        if not user_input.strip():
            continue

        await service.debug_run(user_input)


if __name__ == "__main__":
    asyncio.run(main())
