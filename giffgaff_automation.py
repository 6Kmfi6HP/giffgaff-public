#!/usr/bin/env python3
"""
Camoufox 自动化脚本 - giffgaff SIM 卡订单
使用 Camoufox 反检测浏览器自动填写 giffgaff 订单表单

支持两种地址模式：
1. UK 地址：邮编查找 → 手动输入
2. 非UK地址：直接填写所有字段
"""

import asyncio
import json
import time
from typing import Any, Optional
from camoufox.async_api import AsyncCamoufox
from config import (
    USER_INFO, BROWSER_CONFIG, SCRIPT_CONFIG, GIFFGAFF_URL, SELECTORS, DELAYS,
    PROXY_ENABLED, PROXY_SERVER, PROXY_USERNAME, PROXY_PASSWORD, PROXY_USE_GEOIP
)


class GiffgaffAutomation:
    def __init__(self, context: Any = None, page: Any = None):
        """
        初始化自动化实例

        Args:
            context: 外部传入的浏览器上下文（用于浏览器池模式）
            page: 外部传入的页面实例（用于浏览器池模式）

        如果不传入 context 和 page，将使用传统模式自行管理浏览器
        """
        self.browser_context: Optional[AsyncCamoufox] = None
        self.browser: Any = None
        self.page: Any = page
        self._external_context: Any = context
        self._external_page: Any = page
        self._using_external_context = context is not None

    async def setup_browser(self):
        """初始化 Camoufox 浏览器"""
        # 如果使用外部上下文，跳过浏览器启动
        if self._using_external_context:
            print("[*] Using external browser context (pool mode)")
            return

        print("[*] Starting Camoufox browser...")

        # 简化配置，使用较小窗口便于并发多开
        simplified_config = {
            'window.outerHeight': BROWSER_CONFIG.get('window.outerHeight', 700),
            'window.outerWidth': BROWSER_CONFIG.get('window.outerWidth', 1000),
        }

        # Firefox 首选项：禁用后台节流，支持后台运行
        # 解决浏览器在后台时页面无法正常加载的问题
        firefox_prefs = {
            # 关键！禁用 Windows 窗口遮挡检测，允许后台渲染
            "widget.windows.window_occlusion_tracking.enabled": False,
            # 减少后台定时器最小延迟 (默认1000ms -> 10ms)
            "dom.min_background_timeout_value": 10,
            # 禁用后台 JS 预算节流
            "dom.timeout.enable_budget_timer_throttling": False,
            # 禁用后台标签页节流
            "dom.timeout.throttling_delay": 0,
            # 允许后台标签页全速运行
            "privacy.reduceTimerPrecision": False,
            # SOCKS5 远程 DNS 解析 (防止 DNS 泄露)
            "network.proxy.socks_remote_dns": True,
        }

        # 构建启动参数
        launch_kwargs = {
            "config": simplified_config,
            "headless": SCRIPT_CONFIG['headless'],
            "firefox_user_prefs": firefox_prefs,
            "i_know_what_im_doing": True,
        }

        # 添加代理配置
        if PROXY_ENABLED and PROXY_SERVER:
            proxy_config = {"server": PROXY_SERVER}
            if PROXY_USERNAME:
                proxy_config["username"] = PROXY_USERNAME
            if PROXY_PASSWORD:
                proxy_config["password"] = PROXY_PASSWORD
            
            launch_kwargs["proxy"] = proxy_config
            print(f"  - Proxy: {PROXY_SERVER}")
            
            # GeoIP 自动匹配代理地理位置 (时区/语言/坐标)
            if PROXY_USE_GEOIP:
                launch_kwargs["geoip"] = True
                print("  - GeoIP: enabled (auto-matching timezone/locale)")
        else:
            print("  - Proxy: disabled")

        print("  - Auto-detecting Camoufox executable path")
        print("  - Applying background execution preferences")

        self.browser_context = AsyncCamoufox(**launch_kwargs)
        self.browser = await self.browser_context.__aenter__()
        self.page = await self.browser.new_page()
        
        proxy_status = "with proxy" if PROXY_ENABLED else "without proxy"
        print(f"[OK] Browser started successfully ({proxy_status})")

    def is_browser_alive(self) -> bool:
        """检查浏览器是否仍然活跃"""
        try:
            return self.page is not None and not self.page.is_closed()
        except Exception:
            return False

    async def navigate_to_page(self):
        """导航到 giffgaff 订单页面"""
        print(f"🌐 导航到页面: {GIFFGAFF_URL}")
        await self.page.goto(GIFFGAFF_URL, wait_until='domcontentloaded')
        await asyncio.sleep(DELAYS['after_page_load'])
        print("✅ 页面加载完成")

    async def handle_cookies(self):
        """处理 cookie 弹窗 - 使用多个备选选择器"""
        print("🍪 检查 cookie 弹窗...")

        cookie_selectors = SELECTORS['cookie_accept']
        if isinstance(cookie_selectors, str):
            cookie_selectors = [cookie_selectors]

        # 短超时，快速检测
        cookie_timeout = 3000  # 3秒

        for selector in cookie_selectors:
            try:
                accept_button = await self.page.wait_for_selector(
                    selector,
                    timeout=cookie_timeout,
                    state='visible'
                )
                if accept_button:
                    await accept_button.click()
                    print(f"✅ Cookie 弹窗已处理")
                    await asyncio.sleep(DELAYS['after_cookie_accept'])
                    return True
            except Exception:
                continue

        print("ℹ️ 未检测到 cookie 弹窗，继续执行")
        return False

    async def fill_field(self, selector: str, value: str, field_name: str, timeout: int = None) -> bool:
        """填写单个表单字段，带错误处理"""
        if not value:
            print(f"    ⏭️ 跳过 {field_name}（值为空）")
            return True

        if timeout is None:
            timeout = SCRIPT_CONFIG['element_wait_timeout']

        try:
            # 等待元素出现
            element = await self.page.wait_for_selector(
                selector,
                timeout=timeout,
                state='visible'
            )

            if element:
                # 点击、清空并填写
                await element.click()
                await element.fill('')  # 先清空
                await element.fill(value)
                await asyncio.sleep(DELAYS['between_form_fields'])
                print(f"    ✓ {field_name}")
                return True
            else:
                print(f"    ⚠️ {field_name} 元素未找到")
                return False

        except Exception as e:
            print(f"    ⚠️ {field_name} 填写失败: {str(e)[:50]}")
            return False

    async def select_country(self, value: str) -> bool:
        """选择国家下拉框"""
        try:
            selector = SELECTORS['country']
            element = await self.page.wait_for_selector(
                selector,
                timeout=SCRIPT_CONFIG['element_wait_timeout'],
                state='visible'
            )

            if element:
                await element.click()
                await asyncio.sleep(0.3)

                # 尝试直接选择选项
                option_selector = f'role=option[name="{value}"]'
                try:
                    option = await self.page.wait_for_selector(option_selector, timeout=2000)
                    if option:
                        await option.click()
                        await asyncio.sleep(DELAYS['after_country_select'])
                        print(f"    ✓ Country: {value}")
                        return True
                except Exception:
                    # 回退：使用 select_option
                    await element.select_option(label=value)
                    await asyncio.sleep(DELAYS['after_country_select'])
                    print(f"    ✓ Country: {value}")
                    return True

            return False
        except Exception as e:
            print(f"    ⚠️ Country 选择失败: {str(e)[:50]}")
            return False

    async def fill_uk_address(self) -> bool:
        """
        填写 UK 地址 - 使用邮编查找 + 手动输入流程
        
        流程：
        1. 在地址搜索框输入邮编
        2. 等待下拉菜单出现
        3. 点击 "I cannot find my address. Let me type it in"
        4. 填写手动输入表单
        """
        print("  - UK 地址模式（邮编查找 + 手动输入）")

        # Step 1: 在地址搜索框输入邮编
        try:
            address_search = await self.page.wait_for_selector(
                SELECTORS['uk_address_search'],
                timeout=SCRIPT_CONFIG['element_wait_timeout'],
                state='visible'
            )

            if address_search:
                await address_search.click()
                # 逐字符输入以触发自动完成
                await address_search.type(USER_INFO['postcode'], delay=100)
                print(f"    ✓ 输入邮编: {USER_INFO['postcode']}")
                # 等待自动完成下拉菜单出现
                await asyncio.sleep(DELAYS['after_address_search'])
            else:
                print("    ⚠️ 地址搜索框未找到")
                return False
        except Exception as e:
            print(f"    ⚠️ 地址搜索失败: {str(e)[:50]}")
            return False

        # Step 2: 点击 "I cannot find my address" 进入手动输入模式
        manual_entry_selectors = SELECTORS['uk_manual_entry']
        if isinstance(manual_entry_selectors, str):
            manual_entry_selectors = [manual_entry_selectors]
        
        clicked = False
        for selector in manual_entry_selectors:
            try:
                manual_entry = await self.page.wait_for_selector(
                    selector,
                    timeout=3000,
                    state='visible'
                )
                if manual_entry:
                    await manual_entry.click()
                    print("    ✓ 切换到手动输入模式")
                    await asyncio.sleep(0.5)
                    clicked = True
                    break
            except Exception:
                continue
        
        if not clicked:
            print("    ⚠️ 手动输入选项未找到，尝试等待更长时间...")
            # 再等待一下，可能下拉菜单还没加载完
            await asyncio.sleep(1)
            for selector in manual_entry_selectors:
                try:
                    manual_entry = await self.page.wait_for_selector(
                        selector,
                        timeout=3000,
                        state='visible'
                    )
                    if manual_entry:
                        await manual_entry.click()
                        print("    ✓ 切换到手动输入模式（重试成功）")
                        await asyncio.sleep(0.5)
                        clicked = True
                        break
                except Exception:
                    continue
            
            if not clicked:
                print("    ⚠️ 无法切换到手动输入模式")
                return False

        # Step 3: 填写手动输入表单
        # 等待表单字段出现
        await asyncio.sleep(0.5)
        
        # 注意：Postcode 字段已经自动填入了搜索值，但需要确认
        await self.fill_field(SELECTORS['uk_postcode'], USER_INFO['postcode'], 'Postcode')
        await self.fill_field(SELECTORS['uk_address_line_1'], USER_INFO['address_line_1'], 'Address line 1')
        await self.fill_field(SELECTORS['uk_address_line_2'], USER_INFO.get('address_line_2', ''), 'Address line 2')
        await self.fill_field(SELECTORS['uk_town'], USER_INFO['town'], 'Town')

        return True

    async def fill_international_address(self) -> bool:
        """
        填写非UK地址 - 直接填写所有字段
        
        字段顺序：Address line 1, Address line 2, Town, State, Postcode
        """
        print("  - 国际地址模式（直接填写）")

        await self.fill_field(SELECTORS['intl_address_line_1'], USER_INFO['address_line_1'], 'Address line 1')
        await self.fill_field(SELECTORS['intl_address_line_2'], USER_INFO.get('address_line_2', ''), 'Address line 2')
        await self.fill_field(SELECTORS['intl_town'], USER_INFO['town'], 'Town')
        
        # State 字段（某些国家需要）
        state_value = USER_INFO.get('state', '')
        if state_value:
            await self.fill_field(SELECTORS['intl_state'], state_value, 'State')

        await self.fill_field(SELECTORS['intl_postcode'], USER_INFO['postcode'], 'Postcode')

        return True

    async def fill_form(self):
        """填写订单表单"""
        if not self.is_browser_alive():
            raise Exception("浏览器已关闭，无法填写表单")

        print("📝 开始填写表单...")

        # 填写基本信息
        print("  - 基本信息")
        await self.fill_field(SELECTORS['first_name'], USER_INFO['first_name'], 'First name')
        await self.fill_field(SELECTORS['last_name'], USER_INFO['last_name'], 'Last name')
        await self.fill_field(SELECTORS['email'], USER_INFO['email'], 'Email')

        # 选择国家
        print("  - 选择国家")
        await self.select_country(USER_INFO['country'])

        # 根据国家选择不同的地址填写流程
        country = USER_INFO['country']
        if country == 'United Kingdom':
            await self.fill_uk_address()
        else:
            await self.fill_international_address()

        print("✅ 表单填写完成")

    async def submit_order(self) -> bool:
        """提交订单"""
        if not self.is_browser_alive():
            raise Exception("浏览器已关闭，无法提交订单")

        print("🚀 提交订单...")
        try:
            await asyncio.sleep(DELAYS['before_submit'])

            # 查找并点击提交按钮
            submit_button = await self.page.wait_for_selector(
                SELECTORS['submit_button'],
                timeout=SCRIPT_CONFIG['element_wait_timeout'],
                state='visible'
            )

            if submit_button:
                await submit_button.click()

                # 等待页面响应
                await asyncio.sleep(DELAYS['after_submit'])

                # 等待可能的页面跳转
                try:
                    await self.page.wait_for_load_state('domcontentloaded', timeout=10000)
                except Exception:
                    pass

                # 检查是否成功
                current_url = self.page.url
                if 'success' in current_url or 'thank' in current_url.lower() or 'confirmation' in current_url.lower():
                    print("✅ 订单提交成功！")
                    return True
                else:
                    print(f"⚠️ 订单已提交，当前URL: {current_url}")
                    return True  # 仍然认为成功，因为按钮被点击了
            else:
                print("❌ 未找到提交按钮")
                return False

        except Exception as e:
            print(f"❌ 订单提交失败: {e}")
            return False

    async def take_screenshot(self, filename: str = None):
        """截图保存结果"""
        if not SCRIPT_CONFIG['screenshot_enabled']:
            return

        if not self.is_browser_alive():
            print("⚠️ 浏览器已关闭，无法截图")
            return

        if filename is None:
            filename = SCRIPT_CONFIG['screenshot_filename']

        try:
            await self.page.screenshot(path=filename, full_page=True)
            print(f"📸 截图已保存: {filename}")
        except Exception as e:
            print(f"⚠️ 截图失败: {e}")

    async def cleanup(self):
        """清理资源"""
        # 如果使用外部上下文，不关闭浏览器（由浏览器池管理）
        if self._using_external_context:
            # 只重置引用，不关闭资源
            self.page = None
            self._external_context = None
            self._external_page = None
            return

        if self.browser_context:
            try:
                await self.browser_context.__aexit__(None, None, None)
                print("[OK] Browser closed")
            except Exception as e:
                print(f"[!] Error closing browser: {e}")

        # 重置实例变量
        self.browser_context = None
        self.browser = None
        self.page = None

    async def run_with_user(self, user_info: dict) -> bool:
        """
        使用指定用户信息执行完整流程
        
        此方法用于批量循环执行，每次使用不同的用户信息。
        注意: 调用此方法后，需要手动调用 cleanup() 清理资源。
        
        Args:
            user_info: 包含用户信息的字典，必须包含:
                - first_name: 名
                - last_name: 姓
                - email: 邮箱
                - country: 国家
                - postcode: 邮编
                - address_line_1: 地址行1
                - town: 城镇
                以及可选的:
                - address_line_2: 地址行2
                - state: 州/省
        
        Returns:
            bool: 是否成功提交订单
        """
        # 临时保存原始 USER_INFO
        from config import USER_INFO as GLOBAL_USER_INFO
        original_user_info = GLOBAL_USER_INFO.copy()
        
        try:
            # 更新全局 USER_INFO
            GLOBAL_USER_INFO.clear()
            GLOBAL_USER_INFO.update(user_info)
            
            # 执行自动化流程
            await self.setup_browser()
            await self.navigate_to_page()
            await self.handle_cookies()
            
            # 检查浏览器状态
            if not self.is_browser_alive():
                raise Exception("浏览器意外关闭")
            
            await self.fill_form()
            
            # 批量模式下不等待用户确认
            success = await self.submit_order()
            
            # 截图
            screenshot_name = f"result_{user_info['first_name']}_{user_info['last_name']}.png"
            await self.take_screenshot(screenshot_name)
            
            return success
            
        finally:
            # 恢复原始 USER_INFO
            GLOBAL_USER_INFO.clear()
            GLOBAL_USER_INFO.update(original_user_info)

    async def run(self):
        """运行完整的自动化流程"""
        try:
            await self.setup_browser()
            await self.navigate_to_page()
            await self.handle_cookies()

            # 检查浏览器状态
            if not self.is_browser_alive():
                raise Exception("浏览器意外关闭")

            await self.fill_form()

            # 等待用户确认（可选）
            if SCRIPT_CONFIG['wait_for_confirmation']:
                print("\n⏳ 即将提交订单，按 Enter 继续或 Ctrl+C 取消...")
                await asyncio.get_event_loop().run_in_executor(None, input)

            success = await self.submit_order()
            await self.take_screenshot()

            if success:
                print("\n🎉 自动化脚本执行成功！SIM 卡订单已提交。")
            else:
                print("\n⚠️ 自动化脚本执行完成，但订单状态需要手动确认。")

        except KeyboardInterrupt:
            print("\n⏹️ 用户取消操作")
        except Exception as e:
            print(f"\n❌ 执行过程中出现错误: {e}")
            # 尝试截图以便调试
            await self.take_screenshot('error_screenshot.png')
        finally:
            await self.cleanup()


async def main():
    """主函数"""
    print("🚀 giffgaff SIM 卡自动订单脚本")
    print("=" * 50)
    print(f"👤 用户: {USER_INFO['first_name']} {USER_INFO['last_name']}")
    print(f"📧 邮箱: {USER_INFO['email']}")
    print(f"📍 国家: {USER_INFO['country']}")
    print(f"📮 邮编: {USER_INFO['postcode']}")
    print("=" * 50)

    automation = GiffgaffAutomation()
    await automation.run()


if __name__ == "__main__":
    asyncio.run(main())
