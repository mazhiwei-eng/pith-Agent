# Pith
![alt text](demo.gif)
<p align="center">
  <strong>极简、透明、高确定性的纯原生 Python Coding Agent 微内核与 Pi-TUI 终端交互套件。</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/node-18+-339933?style=flat-square&logo=nodedotjs&logoColor=white" alt="Node.js 18+" />
  <img src="https://img.shields.io/badge/tests-900%2B%20python%20%7C%2080%20tui-brightgreen?style=flat-square" alt="Tests" />
  <img src="https://img.shields.io/badge/Terminal--Bench%202.1-71%2F89%20(83.53%25%20valid)-0EA5E9?style=flat-square" alt="Terminal-Bench 2.1" />
</p>

---

## 简介

**Pith**（意为“核心、精髓”）是一个驻留在终端中的编程智能体（Coding Agent）与可扩展 Agent 运行时框架。

它**不依赖 LangChain / LangGraph 等重型编排黑盒**，从零手写 Python 异步微内核，搭配基于 `@earendil-works/pi-tui` 的 TypeScript 差量渲染终端界面，通过标准输入输出（stdio JSON-RPC 2.0）进行前后端解耦通信：

- **清晰分层**：模型边界、通用微内核、编码产品层、终端展示层与基准评测套件彼此正交解耦；
- **高确定性工程**：严格遵循 TDD 与离线单元测试，具备 Never-Throw 工具边界隔离、原子落盘与孤儿工具调用自愈能力；
- **既可即装即用，也可作 SDK 嵌入**：既能通过 `pith` 命令直接作为终端编程助手使用，也能只引入 `pith_core` / `pith_llm` 搭建自定义 Agent。

---

## 架构概览

```text
pith-tui (Node.js / Pi-TUI)  ⇄  [stdio JSON-RPC 2.0]  ⇄  pith_coding  →  pith_core  →  pith_llm
```

| 模块 | 目录 | 职责说明 |
| :--- | :--- | :--- |
| **`pith_llm`** | `src/pith_llm/` | **模型边界层**：统一封装 OpenAI、DeepSeek、Anthropic、Antigravity 多提供商流式事件、结构化 `ToolCall`、认证管理与额度查询 |
| **`pith_core`** | `src/pith_core/` | **通用 Agent 微内核**：双层异步 ReAct 循环、14 类生命周期事件、5 大 Hook 决策拦截点、DAG 树状会话、前缀保护压缩、Skills / Plugins / Extensions / Memory / Subagents / Codemode |
| **`pith_coding`** | `src/pith_coding/` | **编码产品层**：7 大工作区文件与 Shell 工具、`FileMutationQueue` 单文件写锁、`PermissionGate` 权限门禁、MCP 客户端桥接、stdio JSON-RPC 2.0 服务端与 CLI 入口 |
| **`pith-tui`** | `pith-tui/` | **终端表现层**：基于 `@earendil-works/pi-tui` 的无闪烁差量渲染 TUI，提供斜杠命令、可视选择器、思维链折叠与流式工具卡片 |
| **`pith-eval`** | `pith-eval/` | **基准评测套件**：基于 Harbor 的 Terminal-Bench 2.1 容器沙箱适配器、并发调度脚本与战报生成工具 |

---

## 核心特性

### 1. 事件驱动微内核与动态干预
- **双层 Loop 调度**：内层 ReAct 轮次循环驱动工具执行与自动续写，外层支持 Follow-up 任务队列顺延接力；
- **动态转向（Steering）与优雅中断**：执行中可通过 `/steer` 或直接输入插话纠偏，按 `Esc` 中断时自动清理子进程树并修复历史上下文；
- **完整可观测与拦截体系**：14 类只读生命周期事件（`AgentStart`、`TurnStart`、`MessageUpdate`、`ToolExecutionStart`、`ContextCompacted` 等）与 5 大 Hook 拦截点（`UserInputHook`、`AgentStartHook`、`BeforeModelCallHook`、`ToolCallHook`、`ToolResultHook`）。

### 2. DAG 树状会话与前缀保护压缩
- **树状分支持久化**：采用 Append-Only JSONL 增量落盘，支持 `/tree` 查看会话拓扑、`/branch` 节点回退开辟新分支、`/fork` 与 `/clone` 派生独立会话；
- **自适应三层上下文压缩**：结合剩余轮次收益估算决定压缩时机，超大工具输出自动本地落盘，结构化语义摘要严格保护工具调用配对与前缀不变性，长程任务实测 KV-Cache 命中率达 **96.7%**。

### 3. 工具执行韧性与细粒度并发安全
- **7 大核心编码工具**：`read`、`write`、`edit`、`bash`、`grep`、`find`、`ls`（支持多块精确编辑与图片多模态读取）；
- **单文件排队写锁（`FileMutationQueue`）**：实现跨文件并发、同文件严格串行写入，防止并发覆写冲突；
- **三级权限门禁（`PermissionGate`）**：支持 `review`（默认，写操作与敏感命令确认）、`yolo`（全自动放行）与 `strict`（严格拦截）；
- **Never-Throw 与断头自愈**：工具异常转译为语义化结果驱动模型自主纠偏；异常中断时通过 `ToolHistoryRepair` 自动补齐未闭合的工具调用结果，杜绝 API 校验死锁。

### 4. 可扩展生态
- **多模型支持**：原生支持 OpenAI、DeepSeek、Anthropic、Antigravity，可通过 `/login`、`/model`、`/thinking` 随时切换；
- **MCP / Skills / Plugins / Extensions**：原生支持 `.mcp.json` MCP Server 挂载、Claude Code 风格插件发现、自定义扩展命令与跨会话持久化 Memory；
- **Subagent 与后台任务**：支持隔离子会话的任务委派（防递归死循环）、DAG Todo 任务跟踪与后台长时作业管理。

---

## 快速开始

### 环境要求
- **Python** `>= 3.11`（推荐使用 [uv](https://docs.astral.sh/uv/) 管理虚拟环境与依赖）
- **Node.js** `>= 18`（用于运行 Pi-TUI 终端界面）

### 安装与构建

```bash
# 1. 同步 Python 依赖并安装 pith 可编辑包
uv sync

# 2. 安装并编译 TypeScript TUI 前端
npm install
npm run build
```

### 启动方式

在项目根目录下任选一种方式启动：

```bash
# 方式 1：通过 uv 启动
uv run pith

# 方式 2：通过 npm 启动
npm start

# 方式 3：直接运行虚拟环境 CLI（Windows PowerShell）
.\.venv\Scripts\pith.exe
```

如需在电脑任意目录下直接输入 `pith` 启动，可在仓库根目录执行一次全局链接（二选一）：

```bash
npm link
# 或
uv tool install -e .
```

### 常用 CLI 参数

```bash
pith [options] [prompt]

  -w, --workspace <dir>   指定目标工作区目录（默认当前目录）
  -m, --model <model>     指定模型（如 deepseek-chat）
  --thinking <level>      思考深度等级：off | minimal | low | medium | high | max
  --mode <mode>           权限模式：review（默认）| yolo | strict
  -c, --continue          续接当前工作区最近一次历史会话
  -r, --resume [id]       打开历史会话选择器或恢复指定会话
  --new-session           强制开启全新会话
  -n, --name <title>      为当前会话命名
  --no-session            无痕模式（不写入持久化会话文件）
  -d, --debug             启用事件级 Debug 日志落盘
  -h, --help              查看完整帮助说明
```

> 首次进入界面后，输入 `/login` 配置模型 API Key，凭据将安全保存在 `~/.pith/auth.json`（可通过环境变量 `PITH_HOME` 自定义数据根目录）。

---

## 交互命令与快捷键

| 分类 | 命令 / 快捷方式 | 说明 |
| :--- | :--- | :--- |
| **会话与分支** | `/new` `/resume` `/name` `/tree` `/branch` `/fork` `/clone` `/compact` | 新建/恢复会话、DAG 树导航、回退分叉与手动上下文压缩 |
| **模型与配置** | `/model` `/thinking` `/login` `/logout` `/settings` `/theme` `/quota` | 切换模型与思考深度、管理凭据、修改配置与配色主题 |
| **执行干预** | `/steer <text>` `/followup <text>` `Esc` | 运行中插话转向、排队追问或中断当前执行 |
| **效率与工具** | `@<path>` `!<cmd>` `/copy` `/reload` `/trust` `/debug` `/help` | 引用文件、直接执行 Shell 宏、热重载资源与导出调试日志 |
| **常用快捷键** | `Ctrl+O` / `Ctrl+C` / `Ctrl+D` | 展开/折叠详情、清空输入或退出终端 |

---

## 作为 Python SDK 使用

`pith_core` 与 `pith_llm` 可脱离 TUI 独立嵌入到你的 Python 应用或自动化脚本中：

```python
import asyncio
from pathlib import Path

from pith_core import Agent, Session, tool
from pith_llm import Config, LLM


@tool
def add(a: int, b: int) -> int:
    """计算两个整数之和。"""
    return a + b


async def main() -> None:
    llm = LLM(
        config=Config(
            provider="deepseek",
            model="deepseek-chat",
            api_key="sk-your-api-key",
        )
    )
    session = Session(path=Path(".pith_core/sessions/demo.jsonl"))
    agent = Agent(
        llm=llm,
        tools=[add],
        session=session,
        system_prompt="You are a concise engineering assistant.",
    )
    answer = await agent.run("计算 12345 + 67890")
    print(answer)


if __name__ == "__main__":
    asyncio.run(main())
```

## 目录结构

```text
pith/
├── src/
│   ├── pith_llm/          # 多模型统一流式客户端与认证中心
│   ├── pith_core/         # 通用 Agent 微内核（Loop / Events / Hooks / Session / Context）
│   └── pith_coding/       # Coding Agent 产品层（7大工具 / 写锁 / 门禁 / MCP / RPC / CLI）
├── pith-tui/              # TypeScript Pi-TUI 终端表现层与交互组件
├── pith-eval/             # Harbor Terminal-Bench 2.1 评测适配器与战报
├── tests/                 # 离线单元测试套件（core / coding / llm / eval）
├── scripts/               # 跨平台打包脚本（build_dist.py 等）
├── examples/              # MCP 等集成示例
├── pyproject.toml         # Python 项目与依赖配置
└── package.json           # Node.js Workspace 与 CLI 配置
```

---

## 开发与测试

```bash
# 运行全部 Python 离线测试
uv run pytest

# 编译并运行 TUI 单元测试
npm run build
npm test

# 代码静态检查
uv run ruff check src pith-eval/src

# 构建跨平台便携发布包 (.zip / .tar.gz)
uv run python scripts/build_dist.py
```
