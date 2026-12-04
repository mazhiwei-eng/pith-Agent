"""文件工具包：7 个核心工具工厂（对齐 Pi 原厂 read/write/edit/bash/grep/find/ls）+ build_coding_tools 装配入口。"""

from pathlib import Path
from typing import TYPE_CHECKING

from pith_core.tools import Tool  # pyright: ignore[reportMissingImports]

if TYPE_CHECKING:
    from pith_core.background import (  # pyright: ignore[reportMissingImports]
        BackgroundRunner,
    )

from pith_coding.mutation_queue import FileMutationQueue
from pith_coding.tools.base import is_binary_file, resolve_path
from pith_coding.tools.bash import make_bash_tool
from pith_coding.tools.edit import EditBlock, make_edit_tool
from pith_coding.tools.find import make_find_tool
from pith_coding.tools.grep import make_grep_tool
from pith_coding.tools.ls import make_ls_tool
from pith_coding.tools.read import make_read_tool
from pith_coding.tools.write import make_write_tool


def build_coding_tools(
    workspace: str | Path,
    mutation_queue: FileMutationQueue | None = None,
    background_runner: "BackgroundRunner | None" = None,
) -> list[Tool]:
    """返回 7 个核心文件工具（read/write/edit/bash/grep/find/ls），各绑定 workspace。"""
    workspace_path = Path(workspace).resolve()
    queue = mutation_queue or FileMutationQueue()
    return [
        make_read_tool(workspace_path),
        make_write_tool(workspace_path, mutation_queue=queue),
        make_edit_tool(workspace_path, mutation_queue=queue),
        make_bash_tool(workspace_path, background_runner=background_runner),
        make_grep_tool(workspace_path),
        make_find_tool(workspace_path),
        make_ls_tool(workspace_path),
    ]


__all__ = [
    "build_coding_tools",
    "resolve_path",
    "is_binary_file",
    "make_read_tool",
    "make_write_tool",
    "make_edit_tool",
    "EditBlock",
    "make_bash_tool",
    "make_grep_tool",
    "make_find_tool",
    "make_ls_tool",
]
