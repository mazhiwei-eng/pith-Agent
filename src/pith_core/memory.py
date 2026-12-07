"""MemoryStore - 条目化长期记忆存储与 System Prompt 冻结快照管理。

采用 Markdown 文件（MEMORY.md / USER.md）持久化存储，支持 `\\n§\\n` 条目分隔、
utf-8-sig 编码容错、唯原子串定位增删改、字符上限约束、文件锁并发保护与原子落盘。
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Literal

from filelock import FileLock  # pyright: ignore[reportMissingImports]

from pith_core.tools import Tool, tool

ENTRY_DELIMITER = "\n§\n"
MEMORY_CHAR_LIMIT = 2200
USER_CHAR_LIMIT = 1375
DEFAULT_LOCK_TIMEOUT = 5.0


class MemoryStore:
    """管理 MEMORY.md 与 USER.md 的持久化记忆存储仓储（支持 Frozen Snapshot、FileLock 与原子落盘）。"""

    def __init__(
        self,
        mem_dir: Path | str,
        memory_char_limit: int = MEMORY_CHAR_LIMIT,
        user_char_limit: int = USER_CHAR_LIMIT,
        user_dir: Path | str | None = None,
        lock_timeout: float = DEFAULT_LOCK_TIMEOUT,
    ) -> None:
        self.mem_dir = Path(mem_dir)
        self.user_dir = Path(user_dir) if user_dir is not None else self.mem_dir
        self.lock_timeout = lock_timeout
        self.limits: dict[str, int] = {
            "memory": memory_char_limit,
            "user": user_char_limit,
        }
        self.files: dict[str, str] = {
            "memory": "MEMORY.md",
            "user": "USER.md",
        }
        self._paths: dict[str, Path] = {
            "memory": self.mem_dir / "MEMORY.md",
            "user": self.user_dir / "USER.md",
        }
        self._entries: dict[str, list[str]] = {"memory": [], "user": []}
        self._snapshot: dict[str, str] = {"memory": "", "user": ""}

    def _lock_path(self, target: str) -> Path:
        path = self._paths[target]
        return path.with_name(f"{path.name}.lock")

    def _read_entries_from_disk(self, target: str) -> list[str]:
        """从磁盘读取单个 target 的最新条目（去重保序，容错 UTF-8 BOM）。"""
        path = self._paths[target]
        if not path.exists():
            return []
        try:
            content = path.read_text(encoding="utf-8-sig").strip()
            if not content:
                return []
            raw_parts = [p.strip() for p in content.split(ENTRY_DELIMITER)]
            return list(dict.fromkeys(p for p in raw_parts if p))
        except Exception:
            return []

    def load_from_disk(self) -> None:
        """从磁盘读取 MEMORY.md 和 USER.md，解析并冻结 System Prompt 快照。"""
        for target, path in self._paths.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with FileLock(str(self._lock_path(target)), timeout=self.lock_timeout):
                entries = self._read_entries_from_disk(target)
            self._entries[target] = entries
            self._snapshot[target] = ENTRY_DELIMITER.join(entries) if entries else ""

    def _atomic_save(self, target: str) -> None:
        """将指定 target 的 entries 原子写入对应文件（调用方需已持有对应文件锁）。"""
        path = self._paths[target]
        path.parent.mkdir(parents=True, exist_ok=True)
        text = ENTRY_DELIMITER.join(self._entries[target])
        tmp_fd, tmp_path = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8-sig") as f:
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, str(path))
        except Exception:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise

    def list(self, target: str) -> str:
        """读取指定 target 最新的记忆条目（同步磁盘最新状态，保持冻结快照不变以护 KV-Cache）。"""
        if target not in self._paths:
            return f"Invalid target '{target}'. Must be 'memory' or 'user'."
        path = self._paths[target]
        if path.parent.exists():
            with FileLock(str(self._lock_path(target)), timeout=self.lock_timeout):
                entries = self._read_entries_from_disk(target)
        else:
            entries = []
        self._entries[target] = entries
        limit = self.limits[target]
        if not entries:
            return f"{target} is empty (0/{limit} chars used)."
        full_text = ENTRY_DELIMITER.join(entries)
        body = "\n---\n".join(entries)
        return f"{target} ({len(full_text)}/{limit} chars used, {len(entries)} entries):\n{body}"

    def add(self, target: str, content: str) -> str:
        """加锁重读磁盘最新条目、校验并追加一条记忆条目原子落盘。"""
        if target not in self._paths:
            return f"Invalid target '{target}'. Must be 'memory' or 'user'."
        text = content.strip()
        if not text:
            return "Content cannot be empty."

        path = self._paths[target]
        path.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(str(self._lock_path(target)), timeout=self.lock_timeout):
            entries = self._read_entries_from_disk(target)
            self._entries[target] = entries
            if text in entries:
                return f"Entry already exists in {target}."

            candidate = entries + [text]
            full_text = ENTRY_DELIMITER.join(candidate)
            limit = self.limits[target]
            if len(full_text) > limit:
                current_dump = "\n---\n".join(entries) if entries else "(empty)"
                return (
                    f"Cannot add: total length ({len(full_text)}) exceeds limit ({limit}) for {target}.\n"
                    f"Please consolidate or remove older entries first.\n"
                    f"Current entries:\n{current_dump}"
                )

            self._entries[target] = candidate
            self._atomic_save(target)
            return f"Added to {target} ({len(full_text)}/{limit} chars used)."

    def replace(self, target: str, old_text: str, new_content: str) -> str:
        """加锁重读磁盘最新条目，根据 old_text 唯原子串匹配定位替换条目并原子落盘。"""
        if target not in self._paths:
            return f"Invalid target '{target}'. Must be 'memory' or 'user'."
        old_needle = old_text.strip()
        if not old_needle:
            return "old_text cannot be empty."
        new_text = new_content.strip()
        if not new_text:
            return "new_content cannot be empty."

        path = self._paths[target]
        path.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(str(self._lock_path(target)), timeout=self.lock_timeout):
            entries = self._read_entries_from_disk(target)
            self._entries[target] = entries
            matches = [i for i, entry in enumerate(entries) if old_needle in entry]

            if not matches:
                return f"Text '{old_needle}' not found in {target}."
            if len(matches) > 1:
                matching_texts = "\n---\n".join(entries[i] for i in matches)
                return (
                    f"Ambiguous match: found {len(matches)} entries matching '{old_needle}' in {target}.\n"
                    f"Please provide a more specific old_text.\nMatching entries:\n{matching_texts}"
                )

            idx = matches[0]
            candidate = list(entries)
            candidate[idx] = new_text

            full_text = ENTRY_DELIMITER.join(candidate)
            limit = self.limits[target]
            if len(full_text) > limit:
                return (
                    f"Cannot replace: total length ({len(full_text)}) exceeds limit ({limit}) for {target}.\n"
                    f"Please consolidate or shorten entries."
                )

            self._entries[target] = candidate
            self._atomic_save(target)
            return f"Replaced in {target} ({len(full_text)}/{limit} chars used)."

    def remove(self, target: str, old_text: str) -> str:
        """加锁重读磁盘最新条目，根据 old_text 唯原子串匹配定位删除条目并原子落盘。"""
        if target not in self._paths:
            return f"Invalid target '{target}'. Must be 'memory' or 'user'."
        old_needle = old_text.strip()
        if not old_needle:
            return "old_text cannot be empty."

        path = self._paths[target]
        path.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(str(self._lock_path(target)), timeout=self.lock_timeout):
            entries = self._read_entries_from_disk(target)
            self._entries[target] = entries
            matches = [i for i, entry in enumerate(entries) if old_needle in entry]

            if not matches:
                return f"Text '{old_needle}' not found in {target}."
            if len(matches) > 1:
                matching_texts = "\n---\n".join(entries[i] for i in matches)
                return (
                    f"Ambiguous match: found {len(matches)} entries matching '{old_needle}' in {target}.\n"
                    f"Please provide a more specific old_text.\nMatching entries:\n{matching_texts}"
                )

            idx = matches[0]
            candidate = [e for i, e in enumerate(entries) if i != idx]
            self._entries[target] = candidate
            self._atomic_save(target)
            limit = self.limits[target]
            curr_len = len(ENTRY_DELIMITER.join(candidate)) if candidate else 0
            return f"Removed from {target} ({curr_len}/{limit} chars used)."

    def format_for_system_prompt(self, target: str) -> str | None:
        """获取冻结的快照字符串（返回 None 代表无内容）。"""
        snapshot = self._snapshot.get(target, "")
        return snapshot if snapshot else None

    def format_all_for_system_prompt(self) -> str:
        """将冻结的快照格式化为注入 System Prompt 的 XML 块（空记忆时仍给出简短引导）。"""
        blocks = []
        mem = self.format_for_system_prompt("memory")
        if mem:
            blocks.append(f"## MEMORY.md (Agent Notes)\n{mem}")
        usr = self.format_for_system_prompt("user")
        if usr:
            blocks.append(f"## USER.md (User Profile)\n{usr}")

        if not blocks:
            return (
                "<MEMORY_CONTEXT>\n"
                "No long-term memory recorded yet. "
                "Use the `memory` tool (`add`/`replace`/`remove`/`list`) to save durable project notes (`memory`) "
                "or user preferences (`user`) across sessions.\n"
                "</MEMORY_CONTEXT>"
            )
        joined = "\n\n".join(blocks)
        return (
            "<MEMORY_CONTEXT>\n"
            "The following is your long-term memory across sessions. "
            "Use the `memory` tool (`add`/`replace`/`remove`/`list`) to inspect or update it when learning new facts or preferences.\n\n"
            f"{joined}\n"
            "</MEMORY_CONTEXT>"
        )


def make_memory_tool(store: MemoryStore) -> Tool:
    """生成受控的 memory 工具，供 Agent 维护与查看长期记忆（add/replace/remove/list）。"""

    @tool(
        name="memory",
        description=(
            "Manage long-term memory across sessions (add/replace/remove/list). "
            "Target 'memory' for agent knowledge/notes, 'user' for user preferences/profile. "
            "Use action='list' to read the latest entries from disk. "
            "Keep entries concise, high-signal, and consolidate when approaching limits."
        ),
    )
    def memory(
        target: Literal["memory", "user"],
        action: Literal["add", "replace", "remove", "list"],
        content: str | None = None,
        old_text: str | None = None,
        new_content: str | None = None,
    ) -> str:
        """执行记忆的增删改查操作。"""
        if action == "list":
            return store.list(target)
        if action == "add":
            if not content:
                raise ValueError("`content` is required when action is 'add'.")
            return store.add(target, content)
        if action == "replace":
            if not old_text:
                raise ValueError("`old_text` is required when action is 'replace'.")
            effective_new = new_content or content
            if not effective_new:
                raise ValueError("`new_content` is required when action is 'replace'.")
            return store.replace(target, old_text, effective_new)
        if action == "remove":
            if not old_text:
                raise ValueError("`old_text` is required when action is 'remove'.")
            return store.remove(target, old_text)
        raise ValueError(f"Unknown action '{action}'. Must be 'add', 'replace', 'remove', or 'list'.")

    return memory
