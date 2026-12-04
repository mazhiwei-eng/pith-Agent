"""extension 机制 —— 外部扩展加载（事件订阅 + 工具注册 + 命令）。"""

from pith_core.extensions.core import (
    CommandHandler,
    ExtensionAPI,
    ExtensionManager,
)

__all__ = ["ExtensionAPI", "ExtensionManager", "CommandHandler"]
