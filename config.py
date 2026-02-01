#!/usr/bin/env python3
"""
配置文件 - giffgaff 自动化脚本
用户可以在这里修改个人信息和浏览器配置

环境变量优先级: 环境变量 > 代码默认值
"""
import os
from name_generator import NameGenerator, sanitize_address, randomize_address_visible


def _get_bool_env(key: str, default: bool) -> bool:
    """从环境变量获取布尔值"""
    value = os.environ.get(key)
    if value is None:
        return default
    return value.lower() in ("true", "1", "yes", "on")


def _get_str_env(key: str, default: str) -> str:
    """从环境变量获取字符串"""
    return os.environ.get(key, default)


# ============= SOCKS5 代理配置 =============

# 是否启用代理 (环境变量: PROXY_ENABLED)
PROXY_ENABLED = _get_bool_env("PROXY_ENABLED", True)

# 代理服务器地址 (环境变量: PROXY_SERVER)
# 格式: socks5h://host:port (socks5h = 远程DNS解析，推荐使用，防止DNS泄露)
# 支持: http:// | https:// | socks5:// | socks5h://
PROXY_SERVER = _get_str_env("PROXY_SERVER", "socks5h://127.0.0.1:7890")

# 代理认证 (环境变量: PROXY_USERNAME, PROXY_PASSWORD)
PROXY_USERNAME = _get_str_env("PROXY_USERNAME", "")
PROXY_PASSWORD = _get_str_env("PROXY_PASSWORD", "")

# 启用 GeoIP 自动匹配 (环境变量: PROXY_USE_GEOIP)
# 强烈推荐开启，可有效防止因时区/语言不匹配导致的检测
PROXY_USE_GEOIP = _get_bool_env("PROXY_USE_GEOIP", True)

# ============= 随机用户生成配置 =============

# 设置为 True 启用每次运行随机生成姓名和邮箱
USE_RANDOM_NAME = True

# 邮箱域名列表（随机选择其中一个）
EMAIL_DOMAINS = [
    'gmail.com',
    'outlook.com',
    'yahoo.com',
    'hotmail.com',
    'protonmail.com',
]

# ============= 用户信息配置 =============

# 原始地址（可包含任意字符）
_RAW_ADDRESS_1 = 'YOUR_ADDRESS_LINE_1'
_RAW_ADDRESS_2 = 'YOUR_ADDRESS_LINE_2'

# 清理后的基础地址（用于随机化）
_BASE_ADDRESS_1 = sanitize_address(_RAW_ADDRESS_1)
_BASE_ADDRESS_2 = sanitize_address(_RAW_ADDRESS_2)

if USE_RANDOM_NAME:
    # 自动生成随机姓名和邮箱
    _generator = NameGenerator(email_domains=EMAIL_DOMAINS)
    _random_user = _generator.generate_user_info()
    
    USER_INFO = {
        'first_name': _random_user['first_name'],
        'last_name': _random_user['last_name'],
        'email': _random_user['email'],
        'country': 'Your Country',
        'postcode': '12345',
        'address_line_1': randomize_address_visible(_BASE_ADDRESS_1),
        'address_line_2': randomize_address_visible(_BASE_ADDRESS_2),
        'town': 'Example Town',
        'state': 'Example State'
    }
else:
    # 使用静态配置
    USER_INFO = {
        'first_name': 'John',
        'last_name': 'Smith',
        'email': 'john.smith@example.com',
        'country': 'Your Country',
        'postcode': '12345',
        'address_line_1': randomize_address_visible(_BASE_ADDRESS_1),
        'address_line_2': randomize_address_visible(_BASE_ADDRESS_2),
        'town': 'Example Town',
        'state': 'Example State'
    }

# Camoufox 浏览器配置（简化版，避免手动设置导航器属性）
# 窗口大小调整为较小尺寸，便于并发多开
BROWSER_CONFIG = {
    'window.outerHeight': 700,
    'window.outerWidth': 1000,
    'window.innerHeight': 650,
    'window.innerWidth': 1000,
    # 注意：不再手动设置 navigator 属性，让 Camoufox 自动生成
    # 这样可以避免 LeakWarning 警告
}

# 脚本运行配置
SCRIPT_CONFIG = {
    'headless': _get_bool_env("HEADLESS", False),  # 是否无头模式运行（环境变量: HEADLESS）
    'wait_for_confirmation': True,  # 提交前是否等待用户确认
    'screenshot_enabled': False,    # 是否保存截图（默认关闭）
    'screenshot_filename': 'giffgaff_result.png',  # 截图文件名
    'page_load_timeout': 30000,     # 页面加载超时时间（毫秒）
    'element_wait_timeout': 10000,  # 元素等待超时时间（毫秒）
}

# giffgaff 页面 URL
GIFFGAFF_URL = "https://www.giffgaff.com/orders/affiliate/YOUR_AFFILIATE_ID"

# 表单字段选择器配置
# 注意: giffgaff 使用自定义 ARIA 组件，需要使用 role 选择器
SELECTORS = {
    # Cookie 弹窗 - 多个备选选择器
    'cookie_accept': [
        'button:has-text("Accept all cookies")',
        'button:has-text("Accept All")',
        'button:has-text("Accept")',
        '#onetrust-accept-btn-handler',
        '[data-testid="accept-cookies"]',
    ],
    
    # 基本信息字段
    'first_name': 'role=textbox[name="First name"]',
    'last_name': 'role=textbox[name="Last name"]',
    'email': 'role=textbox[name="Email"]',
    'country': 'role=combobox[name="Country"]',
    
    # UK 地址模式 - 邮编查找
    'uk_address_search': 'role=textbox[name="Address"]',  # 初始搜索框，placeholder: "Type your postcode or address"
    # 手动输入链接 - 多个备选选择器
    'uk_manual_entry': [
        'text=I cannot find my address',
        '[title*="cannot find my address"]',
        'div:has-text("I cannot find my address")',
    ],
    
    # UK 手动输入模式（点击 "I cannot find my address" 后显示）
    'uk_postcode': 'role=textbox[name="Postcode"]',
    'uk_address_line_1': 'role=textbox[name="Address line 1"]',
    'uk_address_line_2': 'role=textbox[name="Address line 2 (optional)"]',
    'uk_town': 'role=textbox[name="Town"]',
    
    # 非UK地址模式 - 直接显示所有字段
    'intl_address_line_1': 'role=textbox[name="Address line 1"]',
    'intl_address_line_2': 'role=textbox[name="Address line 2 (optional)"]',
    'intl_town': 'role=textbox[name="Town"]',
    'intl_state': 'role=textbox[name="State"]',
    'intl_postcode': 'role=textbox[name="Postcode"]',
    
    # 提交按钮
    'submit_button': 'role=button[name="Order your free SIM"]'
}

# 延迟配置（秒）
DELAYS = {
    'after_page_load': 2,           # 页面加载后等待时间
    'after_cookie_accept': 1,       # 接受cookie后等待时间
    'between_form_fields': 0.3,     # 表单字段填写间隔
    'after_country_select': 1.5,    # 选择国家后等待时间（等待地址表单切换）
    'before_submit': 1,             # 提交前等待时间
    'after_submit': 3,              # 提交后等待时间
    'after_address_search': 1,      # 地址搜索后等待时间
}
