"""
Agent 工厂模块。

负责把模型、工具、prompt、子 agent 等零件装配成一个完整的 deep agent。
这里是修改 agent 行为的主要入口。
"""

from datetime import datetime
from pathlib import Path

from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend

from agents.research_agent import (
    tavily_search,
    think_tool,
    RESEARCHER_INSTRUCTIONS,
    RESEARCH_WORKFLOW_INSTRUCTIONS,
    SUBAGENT_DELEGATION_INSTRUCTIONS,
)
from .config import Settings

MEMORY_INSTRUCTIONS = """

## 记忆能力

你有两个记忆工具可用：
1. **remember**：当你发现用户的重要偏好、关键信息或需要跨会话保留的内容时，主动保存
2. **recall**：当需要回顾之前提到过的信息时，搜索记忆库
"""


class ResearchAgentFactory:
    """深度研究 agent 的工厂。

    使用方式：
        config = Settings.from_env()
        agent = ResearchAgentFactory.create(config)

    如果需要修改 agent 行为（换模型、改 prompt、换工具等），
    修改这个类的方法即可，不用动 AgentService。
    """

    @staticmethod
    def build_main_prompt(config: Settings) -> str:
        """组装主 agent 的系统提示词。

        将研究工作流 + 子代理委派策略拼成完整的 instructions。
        """
        current_date = datetime.now().strftime("%Y-%m-%d")
        prompt = (
            RESEARCH_WORKFLOW_INSTRUCTIONS
            + "\n\n"
            + "=" * 80
            + "\n\n"
            + SUBAGENT_DELEGATION_INSTRUCTIONS.format(
                max_concurrent_research_units=config.max_concurrent_research_units,
                max_researcher_iterations=config.max_researcher_iterations,
            )
            + f"今天是{current_date}"
        )
        if config.memory_enabled:
            prompt += MEMORY_INSTRUCTIONS
        return prompt

    @staticmethod
    def build_research_sub_agent(config: Settings) -> dict:
        """构建 research-agent 子 agent 的配置。

        子 agent 负责具体的搜索任务，有自己的 prompt 和工具集。
        """
        current_date = datetime.now().strftime("%Y-%m-%d")
        return {
            "name": "research-agent",
            "description": "Delegate research to the sub-agent researcher. Only give this researcher one topic at a time.",
            "system_prompt": RESEARCHER_INSTRUCTIONS.format(date=current_date),
            "tools": [tavily_search, think_tool],
        }

    @staticmethod
    def _build_tools(config: Settings) -> list:
        """根据配置构建工具列表。"""
        tools = [tavily_search, think_tool]

        if config.memory_enabled:
            from memory.base import MemoryConfig
            from memory.types.working import WorkingMemory
            from agents.tools.memory_tools import create_memory_tools

            memory_config = MemoryConfig(
                storage_path=Path(config.memory_storage_path)
            )
            working_memory = WorkingMemory(
                config=memory_config, storage_backend=None
            )
            tools += create_memory_tools(working_memory)

        return tools

    @staticmethod
    def create(config: Settings):
        """创建并返回一个完整的 deep agent。"""
        return create_deep_agent(
            model=ChatOpenAI(
                model=config.model,
                api_key=config.api_key,
                base_url=config.base_url,
            ),
            tools=ResearchAgentFactory._build_tools(config),
            system_prompt=ResearchAgentFactory.build_main_prompt(config),
            subagents=[ResearchAgentFactory.build_research_sub_agent(config)],
            backend=FilesystemBackend(
                root_dir=config.agent_root,
                virtual_mode=True,
            ),
        )
