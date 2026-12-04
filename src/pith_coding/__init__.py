"""pith_coding 公共 API（产品层：文件工具 + MCP + 业务装配）。"""

from pith_coding.agent import CodingAgent
from pith_coding.file_reference import FileReferenceParser
from pith_coding.macro import MacroEngine
from pith_coding.mcp import MCPClientManager, MCPConnection, MCPServerConfig
from pith_coding.mutation_queue import FileMutationQueue
from pith_coding.paths import AgentPaths
from pith_coding.permissions import PermissionGate, PermissionMode, PermissionRequest
from pith_coding.prompt import build_default_coding_prompt
from pith_coding.settings import CompactionSettings, Settings, load_settings, save_settings
from pith_coding.tools import (
    EditBlock,
    build_coding_tools,
    make_bash_tool,
    make_edit_tool,
    make_find_tool,
    make_grep_tool,
    make_ls_tool,
    make_read_tool,
    make_write_tool,
    resolve_path,
)

__all__ = [
    "AgentPaths",
    "CodingAgent",
    "CompactionSettings",
    "FileReferenceParser",
    "MacroEngine",
    "Settings",
    "load_settings",
    "save_settings",
    "build_coding_tools",
    "build_default_coding_prompt",
    "FileMutationQueue",
    "resolve_path",
    "EditBlock",
    "make_read_tool",
    "make_write_tool",
    "make_edit_tool",
    "make_bash_tool",
    "make_grep_tool",
    "make_find_tool",
    "make_ls_tool",
    "MCPServerConfig",
    "MCPConnection",
    "MCPClientManager",
    "PermissionGate",
    "PermissionRequest",
    "PermissionMode",
]
