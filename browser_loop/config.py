"""
循环控制配置模块
定义 LoopConfig 和 RetryConfig 配置类
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class RetryConfig:
    """重试策略配置"""
    
    max_attempts: int = 3
    """最大重试次数"""
    
    initial_delay: float = 2.0
    """初始延迟(秒)"""
    
    max_delay: float = 30.0
    """最大延迟(秒)"""
    
    exponential_base: float = 2.0
    """指数退避基数"""


@dataclass
class LoopConfig:
    """
    循环控制主配置

    用法示例:
        # 默认配置: 5次循环, 3并发
        config = LoopConfig()

        # 自定义配置
        config = LoopConfig(loop_count=10, max_concurrent=5)

        # 无限循环
        config = LoopConfig(loop_count=None)
    """

    # === 循环控制 ===
    loop_count: Optional[int] = 5
    """循环次数, None 表示无限循环"""

    # === 并发控制 ===
    max_concurrent: int = 3
    """
    最大并发数

    建议值 (基于内存):
    - 4GB RAM: 2-3 并发
    - 8GB RAM: 4-5 并发
    - 16GB RAM: 6-8 并发

    每个 Camoufox 浏览器约占用 100-150MB 内存
    """

    # === 超时设置 ===
    task_timeout: float = 120.0
    """单任务超时(秒)"""

    # === 任务间隔 ===
    cooldown_between_tasks: float = 2.0
    """
    任务间冷却时间(秒)

    模拟人类行为，避免被网站检测为机器人
    """

    # === 浏览器池设置 ===
    browser_restart_interval: int = 15
    """
    浏览器重启间隔（每处理多少个任务后重启浏览器）

    定期重启可以防止内存泄漏和浏览器状态异常
    建议值: 10-20
    """

    # === 重试策略 ===
    retry: RetryConfig = field(default_factory=RetryConfig)
    """重试配置"""

    # === 结果保存 ===
    save_results: bool = True
    """是否保存结果到文件"""

    results_file: str = "loop_results.json"
    """结果保存文件名"""

    # === 错误处理 ===
    stop_on_failure: bool = False
    """失败时是否停止整个循环 (False = 继续执行其他任务)"""

    # === 截图设置 ===
    screenshot_on_success: bool = False
    """成功时是否截图（默认关闭）"""

    screenshot_on_failure: bool = False
    """失败时是否截图（默认关闭）"""


# ============= 预设配置 =============

DEFAULT_CONFIG = LoopConfig()
"""默认配置: 5次循环, 3并发"""

CONSERVATIVE_CONFIG = LoopConfig(
    loop_count=3,
    max_concurrent=2,
    task_timeout=180.0,
    cooldown_between_tasks=5.0,
)
"""保守配置: 适合低配机器或不稳定网络"""

BALANCED_CONFIG = LoopConfig(
    loop_count=10,
    max_concurrent=3,
    task_timeout=120.0,
    cooldown_between_tasks=2.0,
)
"""平衡配置: 适合大多数场景"""

AGGRESSIVE_CONFIG = LoopConfig(
    loop_count=50,
    max_concurrent=5,
    task_timeout=90.0,
    cooldown_between_tasks=1.0,
)
"""激进配置: 适合高配机器和稳定网络"""

INFINITE_CONFIG = LoopConfig(
    loop_count=None,
    max_concurrent=3,
    task_timeout=120.0,
)
"""无限循环配置"""
