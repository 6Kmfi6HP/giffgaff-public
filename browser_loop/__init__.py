"""
Browser Loop Control System
浏览器循环控制系统 - 支持并行执行、自动重试、优雅关闭
"""

from .config import LoopConfig, RetryConfig, DEFAULT_CONFIG, INFINITE_CONFIG
from .controller import BrowserLoopController
from .models import TaskResult
from .browser_pool import BrowserPool, BrowserPoolConfig, BrowserInstance
from .exceptions import (
    BrowserLoopError,
    TransientError,
    PermanentError,
    TaskTimeoutError,
    BrowserCrashedError,
)

__all__ = [
    # 配置
    "LoopConfig",
    "RetryConfig",
    "DEFAULT_CONFIG",
    "INFINITE_CONFIG",
    # 控制器
    "BrowserLoopController",
    # 浏览器池
    "BrowserPool",
    "BrowserPoolConfig",
    "BrowserInstance",
    # 模型
    "TaskResult",
    # 异常
    "BrowserLoopError",
    "TransientError",
    "PermanentError",
    "TaskTimeoutError",
    "BrowserCrashedError",
]

__version__ = "1.1.0"
