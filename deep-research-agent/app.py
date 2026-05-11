"""
FastAPI 入口。

启动方式：
    uv run uvicorn app:app --reload
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

load_dotenv()

sys.path.insert(0, str(Path(__file__).parent))

from agents.mainagent.config import Settings
from agents.mainagent.agent import AgentService
from agents.mainagent.router import router, setup as setup_router
from memory.base import MemoryConfig
from memory.types.working import WorkingMemory

app = FastAPI(title="Deep Research Agent", version="0.1.0")


@app.on_event("startup")
async def startup():
    config = Settings.from_env()

    # 初始化 agent
    agent_service = AgentService(config)
    agent_service.init()

    # 初始化工作记忆
    memory_config = MemoryConfig(
        storage_path=config.memory_storage_path,
    )
    working_memory = WorkingMemory(
        config=memory_config,
        storage_backend=None,
    )

    # 注入到 router
    setup_router(agent_service, working_memory)


app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(router, prefix="/api")


@app.get("/")
async def index():
    return FileResponse("static/index.html")
