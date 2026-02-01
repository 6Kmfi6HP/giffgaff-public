"""
浏览器池模块
管理多个浏览器实例的生命周期，每个并发槽位使用独立的浏览器
"""

import asyncio
import logging
from typing import Optional, Any
from dataclasses import dataclass

logger = logging.getLogger("browser_loop.browser_pool")


@dataclass
class BrowserPoolConfig:
    """浏览器池配置"""

    max_contexts_per_browser: int = 10
    """每个浏览器实例处理多少个任务后重启"""

    health_check_enabled: bool = True
    """是否启用健康检查"""

    context_close_timeout: float = 5.0
    """关闭上下文的超时时间(秒)"""

    browser_close_timeout: float = 10.0
    """关闭浏览器的超时时间(秒)"""


class BrowserInstance:
    """
    单个浏览器实例的封装

    每个实例独立管理自己的生命周期
    """

    def __init__(self, instance_id: int, config: BrowserPoolConfig):
        self.instance_id = instance_id
        self.config = config

        self._browser_context_manager: Any = None
        self._browser: Any = None
        self._context_count = 0
        self._lock = asyncio.Lock()
        self._initialized = False

    async def initialize(self) -> None:
        """初始化浏览器实例"""
        async with self._lock:
            if self._initialized:
                return
            await self._start_browser()
            self._initialized = True

    async def _start_browser(self) -> None:
        """启动浏览器"""
        from camoufox.async_api import AsyncCamoufox
        from config import (
            BROWSER_CONFIG, SCRIPT_CONFIG,
            PROXY_ENABLED, PROXY_SERVER, PROXY_USERNAME, PROXY_PASSWORD, PROXY_USE_GEOIP
        )

        simplified_config = {
            'window.outerHeight': BROWSER_CONFIG.get('window.outerHeight', 700),
            'window.outerWidth': BROWSER_CONFIG.get('window.outerWidth', 1000),
        }

        firefox_prefs = {
            "widget.windows.window_occlusion_tracking.enabled": False,
            "dom.min_background_timeout_value": 10,
            "dom.timeout.enable_budget_timer_throttling": False,
            "dom.timeout.throttling_delay": 0,
            "privacy.reduceTimerPrecision": False,
            "network.proxy.socks_remote_dns": True,
        }

        launch_kwargs = {
            "config": simplified_config,
            "headless": SCRIPT_CONFIG['headless'],
            "firefox_user_prefs": firefox_prefs,
            "i_know_what_im_doing": True,
        }

        if PROXY_ENABLED and PROXY_SERVER:
            proxy_config = {"server": PROXY_SERVER}
            if PROXY_USERNAME:
                proxy_config["username"] = PROXY_USERNAME
            if PROXY_PASSWORD:
                proxy_config["password"] = PROXY_PASSWORD
            launch_kwargs["proxy"] = proxy_config

            if PROXY_USE_GEOIP:
                launch_kwargs["geoip"] = True

        logger.info(f"Browser #{self.instance_id}: Starting...")
        self._browser_context_manager = AsyncCamoufox(**launch_kwargs)
        self._browser = await self._browser_context_manager.__aenter__()
        self._context_count = 0
        logger.info(f"Browser #{self.instance_id}: Ready")

    async def _stop_browser(self) -> None:
        """停止浏览器"""
        if self._browser_context_manager:
            try:
                await asyncio.wait_for(
                    self._browser_context_manager.__aexit__(None, None, None),
                    timeout=self.config.browser_close_timeout
                )
                logger.info(f"Browser #{self.instance_id}: Closed")
            except asyncio.TimeoutError:
                logger.warning(f"Browser #{self.instance_id}: Close timeout, force kill")
            except Exception as e:
                logger.warning(f"Browser #{self.instance_id}: Close error: {e}")
            finally:
                self._browser_context_manager = None
                self._browser = None
                self._initialized = False

    async def restart(self) -> None:
        """重启浏览器"""
        async with self._lock:
            logger.info(f"Browser #{self.instance_id}: Restarting (processed {self._context_count} contexts)")
            await self._stop_browser()
            await asyncio.sleep(0.5)
            await self._start_browser()
            self._initialized = True

    async def is_healthy(self) -> bool:
        """检查浏览器是否健康"""
        if not self._browser or not self._initialized:
            return False

        try:
            test_page = await self._browser.new_page()
            await test_page.evaluate("1 + 1")
            await test_page.close()
            return True
        except Exception as e:
            logger.warning(f"Browser #{self.instance_id}: Health check failed: {e}")
            return False

    def needs_restart(self) -> bool:
        """检查是否需要重启"""
        return self._context_count >= self.config.max_contexts_per_browser

    async def create_context_and_page(self) -> tuple[Any, Any]:
        """创建新的上下文和页面"""
        async with self._lock:
            if not self._initialized:
                await self._start_browser()
                self._initialized = True

            if self.needs_restart():
                await self.restart()

            context = await self._browser.new_context()
            page = await context.new_page()
            self._context_count += 1
            return context, page

    async def release_context(self, context: Any, page: Any) -> None:
        """释放上下文和页面"""
        try:
            if page and not page.is_closed():
                await asyncio.wait_for(
                    page.close(),
                    timeout=self.config.context_close_timeout
                )
        except Exception as e:
            logger.debug(f"Browser #{self.instance_id}: Page close error: {e}")

        try:
            if context:
                await asyncio.wait_for(
                    context.close(),
                    timeout=self.config.context_close_timeout
                )
        except Exception as e:
            logger.debug(f"Browser #{self.instance_id}: Context close error: {e}")

    async def close(self) -> None:
        """关闭浏览器实例"""
        await self._stop_browser()


class BrowserPool:
    """
    浏览器池

    为每个并发槽位维护一个独立的浏览器实例，避免共享导致的问题。

    用法:
        pool = BrowserPool(max_concurrent=3, config=config)
        await pool.initialize()

        # 获取一个浏览器实例的上下文
        instance, context, page = await pool.acquire()
        try:
            # 执行任务...
        finally:
            await pool.release(instance, context, page)

        await pool.close()
    """

    def __init__(
        self,
        max_concurrent: int = 3,
        config: BrowserPoolConfig = None,
    ):
        self.max_concurrent = max_concurrent
        self.config = config or BrowserPoolConfig()

        # 每个并发槽位一个浏览器实例
        self._instances: list[BrowserInstance] = []
        # 可用实例队列
        self._available: asyncio.Queue[BrowserInstance] = asyncio.Queue()
        self._initialized = False
        self._lock = asyncio.Lock()

        # 统计
        self._total_acquires = 0
        self._total_releases = 0

    async def initialize(self) -> None:
        """初始化浏览器池"""
        async with self._lock:
            if self._initialized:
                return

            logger.info(f"BrowserPool: Initializing {self.max_concurrent} browser instances...")

            # 创建浏览器实例
            for i in range(self.max_concurrent):
                instance = BrowserInstance(i + 1, self.config)
                await instance.initialize()
                self._instances.append(instance)
                await self._available.put(instance)

            self._initialized = True
            logger.info(f"BrowserPool: Ready with {self.max_concurrent} instances")

    async def acquire(self) -> tuple[BrowserInstance, Any, Any]:
        """
        获取一个浏览器实例的上下文

        会等待直到有可用的实例

        Returns:
            tuple: (instance, context, page)
        """
        if not self._initialized:
            await self.initialize()

        # 从队列获取可用实例（会阻塞直到有可用的）
        instance = await self._available.get()

        try:
            # 健康检查
            if self.config.health_check_enabled:
                if not await instance.is_healthy():
                    logger.warning(f"Browser #{instance.instance_id}: Unhealthy, restarting...")
                    await instance.restart()

            # 创建上下文和页面
            context, page = await instance.create_context_and_page()
            self._total_acquires += 1

            logger.debug(f"BrowserPool: Acquired browser #{instance.instance_id}")
            return instance, context, page

        except Exception as e:
            # 如果获取失败，把实例放回队列
            await self._available.put(instance)
            raise

    async def release(self, instance: BrowserInstance, context: Any, page: Any) -> None:
        """
        释放浏览器实例

        Args:
            instance: 浏览器实例
            context: 浏览器上下文
            page: 页面实例
        """
        try:
            await instance.release_context(context, page)
        except Exception as e:
            logger.warning(f"BrowserPool: Release error: {e}")

        # 把实例放回可用队列
        await self._available.put(instance)
        self._total_releases += 1

        logger.debug(f"BrowserPool: Released browser #{instance.instance_id}")

    async def close(self) -> None:
        """关闭浏览器池"""
        async with self._lock:
            logger.info("BrowserPool: Closing all instances...")

            for instance in self._instances:
                try:
                    await instance.close()
                except Exception as e:
                    logger.warning(f"BrowserPool: Error closing instance: {e}")

            self._instances.clear()
            self._initialized = False

            logger.info(
                f"BrowserPool: Closed | Total acquires: {self._total_acquires} | "
                f"Total releases: {self._total_releases}"
            )

    def get_stats(self) -> dict:
        """获取统计信息"""
        return {
            "initialized": self._initialized,
            "max_concurrent": self.max_concurrent,
            "total_acquires": self._total_acquires,
            "total_releases": self._total_releases,
            "available_instances": self._available.qsize() if self._initialized else 0,
        }
