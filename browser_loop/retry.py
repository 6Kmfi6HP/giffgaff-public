"""
重试处理模块
使用 tenacity 库实现指数退避重试
"""

import functools
import asyncio
import logging
from typing import Callable, TypeVar, Any

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
    RetryError,
)

from .config import RetryConfig
from .exceptions import (
    TransientError,
    NetworkError,
    TaskTimeoutError,
    BrowserCrashedError,
    is_retryable,
)

# 类型变量，用于装饰器的类型提示
T = TypeVar('T')

# 默认可重试的异常类型
DEFAULT_RETRYABLE_EXCEPTIONS = (
    TransientError,
    TimeoutError,
    ConnectionError,
    asyncio.TimeoutError,
)

# 模块级别的 logger
logger = logging.getLogger("browser_loop.retry")


def create_retry_decorator(
    config: RetryConfig,
    custom_logger: logging.Logger = None
) -> Callable:
    """
    根据配置创建重试装饰器
    
    Args:
        config: 重试配置
        custom_logger: 自定义 logger (可选)
        
    Returns:
        Callable: 重试装饰器
    """
    log = custom_logger or logger
    
    return retry(
        stop=stop_after_attempt(config.max_attempts),
        wait=wait_exponential(
            multiplier=config.initial_delay,
            min=config.initial_delay,
            max=config.max_delay,
            exp_base=config.exponential_base,
        ),
        retry=retry_if_exception_type(DEFAULT_RETRYABLE_EXCEPTIONS),
        before_sleep=before_sleep_log(log, logging.WARNING),
        reraise=True,
    )


def with_retry(
    max_attempts: int = 3,
    initial_delay: float = 2.0,
    max_delay: float = 30.0,
):
    """
    简单的重试装饰器
    
    用法:
        @with_retry(max_attempts=3)
        async def my_task():
            ...
    
    Args:
        max_attempts: 最大尝试次数
        initial_delay: 初始延迟(秒)
        max_delay: 最大延迟(秒)
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @retry(
            stop=stop_after_attempt(max_attempts),
            wait=wait_exponential(
                multiplier=initial_delay,
                min=initial_delay,
                max=max_delay,
            ),
            retry=retry_if_exception_type(DEFAULT_RETRYABLE_EXCEPTIONS),
            reraise=True,
        )
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            return await func(*args, **kwargs)
        return wrapper
    return decorator


class RetryHandler:
    """
    重试处理器类
    
    提供更灵活的重试控制，支持回调和统计
    """
    
    def __init__(self, config: RetryConfig):
        self.config = config
        self.total_retries = 0
        self.successful_retries = 0
        self.failed_after_retries = 0
    
    async def execute_with_retry(
        self,
        func: Callable,
        *args,
        on_retry: Callable[[int, Exception], None] = None,
        **kwargs
    ) -> tuple[Any, int]:
        """
        执行函数，失败时自动重试
        
        Args:
            func: 要执行的异步函数
            *args: 函数参数
            on_retry: 重试时的回调 (attempt, error)
            **kwargs: 函数关键字参数
            
        Returns:
            tuple: (结果, 尝试次数)
            
        Raises:
            最后一次尝试的异常 (如果所有重试都失败)
        """
        last_exception = None
        attempt = 0
        delay = self.config.initial_delay
        
        while attempt < self.config.max_attempts:
            attempt += 1
            
            try:
                result = await func(*args, **kwargs)
                
                # 如果是重试后成功，记录统计
                if attempt > 1:
                    self.successful_retries += 1
                
                return result, attempt
                
            except Exception as e:
                last_exception = e
                
                # 检查是否可重试
                if not is_retryable(e):
                    logger.warning(f"不可重试的错误: {e}")
                    raise
                
                # 检查是否还有重试机会
                if attempt >= self.config.max_attempts:
                    self.failed_after_retries += 1
                    logger.error(f"重试 {attempt} 次后仍失败: {e}")
                    raise
                
                # 记录重试
                self.total_retries += 1
                logger.warning(
                    f"第 {attempt} 次尝试失败: {e}, "
                    f"{delay:.1f}秒后重试..."
                )
                
                # 调用重试回调
                if on_retry:
                    try:
                        on_retry(attempt, e)
                    except Exception:
                        pass  # 忽略回调错误
                
                # 等待后重试
                await asyncio.sleep(delay)
                
                # 指数退避
                delay = min(
                    delay * self.config.exponential_base,
                    self.config.max_delay
                )
        
        # 不应该到达这里，但为了安全
        raise last_exception
    
    def get_stats(self) -> dict:
        """获取重试统计"""
        return {
            "total_retries": self.total_retries,
            "successful_retries": self.successful_retries,
            "failed_after_retries": self.failed_after_retries,
        }
