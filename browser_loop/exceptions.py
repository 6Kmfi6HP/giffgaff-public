"""
自定义异常模块
定义浏览器循环控制相关的异常类
"""


class BrowserLoopError(Exception):
    """
    浏览器循环控制基础异常
    
    所有自定义异常的基类
    """
    pass


# ============= 可重试异常 (Transient) =============

class TransientError(BrowserLoopError):
    """
    瞬态错误 - 应该重试
    
    这类错误通常是暂时性的，重试可能成功
    """
    pass


class NetworkError(TransientError):
    """
    网络错误
    
    如: 连接超时、DNS解析失败、连接被重置等
    """
    pass


class TaskTimeoutError(TransientError):
    """
    任务超时错误
    
    单个任务执行超过配置的超时时间
    """
    pass


class BrowserCrashedError(TransientError):
    """
    浏览器崩溃错误
    
    浏览器进程意外终止，需要重新启动浏览器后重试
    """
    pass


class PageCrashedError(TransientError):
    """
    页面崩溃错误
    
    单个页面崩溃，但浏览器仍在运行
    """
    pass


# ============= 不可重试异常 (Permanent) =============

class PermanentError(BrowserLoopError):
    """
    永久错误 - 不应重试
    
    这类错误是确定性的，重试不会改变结果
    """
    pass


class InvalidConfigError(PermanentError):
    """
    配置错误
    
    配置参数无效或缺失
    """
    pass


class ElementNotFoundError(PermanentError):
    """
    元素未找到错误
    
    目标页面上找不到预期的元素，可能是页面结构变化
    """
    pass


class AuthenticationError(PermanentError):
    """
    认证错误
    
    如: 401 Unauthorized, 403 Forbidden 等
    """
    pass


class RateLimitError(PermanentError):
    """
    频率限制错误
    
    请求被目标网站限流，如 429 Too Many Requests
    """
    pass


# ============= 控制流异常 =============

class LoopControlError(BrowserLoopError):
    """
    循环控制异常基类
    
    用于控制循环流程的特殊异常
    """
    pass


class LoopStoppedError(LoopControlError):
    """
    循环被停止
    
    用户手动请求停止循环（如 Ctrl+C）
    """
    pass


class MaxRetriesExceededError(LoopControlError):
    """
    超过最大重试次数
    
    任务已重试指定次数，仍然失败
    """
    pass


class CircuitBreakerOpenError(LoopControlError):
    """
    熔断器打开
    
    连续失败次数过多，暂停执行以防止资源浪费
    """
    pass


# ============= 异常分类辅助函数 =============

def is_retryable(error: Exception) -> bool:
    """
    判断异常是否可重试

    Args:
        error: 异常实例

    Returns:
        bool: 如果可重试返回 True
    """
    # 自定义的可重试异常
    if isinstance(error, TransientError):
        return True

    # Python 标准库的可重试异常
    retryable_types = (
        TimeoutError,
        ConnectionError,
        ConnectionResetError,
        ConnectionRefusedError,
        ConnectionAbortedError,
    )

    if isinstance(error, retryable_types):
        return True

    # 检查异常消息中的关键词（包括中英文）
    error_msg = str(error).lower()
    retryable_keywords = [
        # 英文关键词
        "timeout",
        "timed out",
        "connection reset",
        "connection refused",
        "target closed",
        "browser closed",
        "browser has been closed",
        "page crashed",
        "context or browser",
        "net::",  # Chromium 网络错误
        # 中文关键词
        "浏览器意外关闭",
        "浏览器已关闭",
        "浏览器崩溃",
    ]

    return any(keyword in error_msg for keyword in retryable_keywords)


def categorize_error(error: Exception) -> str:
    """
    对异常进行分类
    
    Args:
        error: 异常实例
        
    Returns:
        str: 错误分类标签
    """
    if isinstance(error, TransientError):
        return "transient"
    elif isinstance(error, PermanentError):
        return "permanent"
    elif isinstance(error, LoopControlError):
        return "control"
    elif isinstance(error, (TimeoutError, ConnectionError)):
        return "transient"
    else:
        return "unknown"
