# Sub-Agent 调用原始返回内容

## 请求

```json
POST /api/chat
{"message": "请帮我对比一下Python和JavaScript在web开发中的区别"}
```

## 原始响应（节选关键部分）

### 1. 主 Agent 创建待办（Tool: write_todos）

```
[工具: write_todos]
输入: {'todos': [{'content': '保存研究请求到 /research_request.md', 'status': 'completed'}, ...]}


[工具完成: write_todos]
```

### 2. 主 Agent 委派子 Agent（Tool: task）

```
[工具: task]
输入: {'name': 'research-agent', 'args': {...}}


[工具完成: task]
```

### 3. 子 Agent 内部的研究过程

```
[工具: tavily_search]
输入: {'query': 'Python best web development frameworks 2026'}


[工具完成: tavily_search]
```

```
[工具: think_tool]
输入: {'thought': '...'}


[工具完成: think_tool]
```

### 4. 主 Agent 写报告

```
[工具: write_file]
输入: {'file_path': '/reports/python-vs-javascript-web-development.md', 'content': '...'}


[工具完成: write_file]
```

---

## 问题：无法区分主 Agent 和子 Agent

从原始输出可以看到，**主 Agent 和子 Agent 的工具调用混在一起**，格式完全相同：

| 工具 | 谁调用的 | 当前能否区分 |
|------|---------|------------|
| `write_todos` | 主 Agent | ❌ |
| `task` | 主 Agent | ✅ **（唯一由主 Agent 调用的委派工具）** |
| `tavily_search` | 子 Agent | ❌ 无法知道是谁的搜索 |
| `think_tool` | 子 Agent | ❌ |
| `write_file` | 主 Agent | ❌ |

在 [router.py](file:///Users/zhuyq/deepagent/deep-research-agent/agents/mainagent/router.py) 的 `generate()` 函数中，`on_tool_start` 事件只包含 `name` 和 `input`，**没有区分哪个 agent 调用的标识**。
