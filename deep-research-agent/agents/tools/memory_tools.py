"""
记忆工具模块。

把 WorkingMemory 包装成 agent 可调用的 @tool。
main agent 通过 remember/recall 自主管理短期记忆。
"""

from datetime import datetime
from uuid import uuid4

from langchain_core.tools import tool
from memory.base import MemoryItem
from memory.types.working import WorkingMemory


def create_memory_tools(working_memory: WorkingMemory) -> list:
    """创建记忆相关的工具列表（只操作工作记忆）。"""

    @tool
    def remember(content: str) -> str:
        """保存一条信息到工作记忆，方便以后回顾。

        Args:
            content: 要记住的信息内容
        """
        memory_item = MemoryItem(
            id=str(uuid4()),
            content=content,
            memory_type="working",
            user_id="default",
            timestamp=datetime.now(),
            importance=0.5,
        )
        memory_id = working_memory.add(memory_item)
        return f"已记住（ID: {memory_id}）"

    @tool
    def recall(query: str, limit: int = 5) -> str:
        """从工作记忆中搜索相关信息。

        Args:
            query: 要回忆的内容关键词
            limit: 最多返回几条结果
        """
        items = working_memory.retrieve(query=query, limit=limit)
        if not items:
            return "没有找到相关记忆。"

        lines = [f"--- 找到 {len(items)} 条记忆 ---"]
        for i, item in enumerate(items, 1):
            lines.append(
                f"{i}. {item.content[:200]}"
                f"（重要性: {item.importance:.1f}）"
            )
        return "\n".join(lines)

    return [remember, recall]
