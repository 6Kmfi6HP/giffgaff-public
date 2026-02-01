#!/usr/bin/env python3
"""
配置测试脚本 - giffgaff 自动化脚本
验证配置文件是否正确设置
"""

import re
import sys
from config import USER_INFO, BROWSER_CONFIG, SCRIPT_CONFIG, GIFFGAFF_URL, SELECTORS, DELAYS

def test_user_info():
    """测试用户信息配置"""
    print("👤 测试用户信息配置...")
    errors = []
    
    # 检查必填字段
    required_fields = ['first_name', 'last_name', 'email', 'country', 'postcode', 'address_line_1', 'town']
    for field in required_fields:
        if not USER_INFO.get(field) or USER_INFO[field].strip() == '':
            errors.append(f"  ❌ {field} 不能为空")
    
    # 检查邮箱格式
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if USER_INFO.get('email') and not re.match(email_pattern, USER_INFO['email']):
        errors.append("  ❌ 邮箱格式不正确")
    
    # 检查国家必须是 United Kingdom
    if USER_INFO.get('country') != 'United Kingdom':
        errors.append("  ❌ 国家必须设置为 'United Kingdom'")
    
    # 检查英国邮编格式
    uk_postcode_pattern = r'^[A-Z]{1,2}[0-9R][0-9A-Z]? [0-9][A-Z]{2}$'
    if USER_INFO.get('postcode') and not re.match(uk_postcode_pattern, USER_INFO['postcode'].upper()):
        errors.append("  ❌ 英国邮编格式不正确 (例如: SW1A 1AA)")
    
    if errors:
        print("❌ 用户信息配置有误:")
        for error in errors:
            print(error)
        return False
    else:
        print("✅ 用户信息配置正确")
        return True

def test_browser_config():
    """测试浏览器配置"""
    print("🦊 测试浏览器配置...")
    
    required_keys = [
        'window.outerHeight', 'window.outerWidth', 'window.innerHeight', 'window.innerWidth',
        'navigator.userAgent', 'navigator.language', 'navigator.platform'
    ]
    
    errors = []
    for key in required_keys:
        if key not in BROWSER_CONFIG:
            errors.append(f"  ❌ 缺少配置项: {key}")
    
    if errors:
        print("❌ 浏览器配置有误:")
        for error in errors:
            print(error)
        return False
    else:
        print("✅ 浏览器配置正确")
        return True

def test_script_config():
    """测试脚本配置"""
    print("⚙️ 测试脚本配置...")
    
    errors = []
    
    # 检查布尔值配置
    bool_configs = ['headless', 'wait_for_confirmation', 'screenshot_enabled']
    for config in bool_configs:
        if config in SCRIPT_CONFIG and not isinstance(SCRIPT_CONFIG[config], bool):
            errors.append(f"  ❌ {config} 必须是布尔值 (True/False)")
    
    # 检查超时配置
    timeout_configs = ['page_load_timeout', 'element_wait_timeout']
    for config in timeout_configs:
        if config in SCRIPT_CONFIG:
            if not isinstance(SCRIPT_CONFIG[config], (int, float)) or SCRIPT_CONFIG[config] <= 0:
                errors.append(f"  ❌ {config} 必须是正数")
    
    if errors:
        print("❌ 脚本配置有误:")
        for error in errors:
            print(error)
        return False
    else:
        print("✅ 脚本配置正确")
        return True

def test_selectors():
    """测试选择器配置"""
    print("🎯 测试选择器配置...")
    
    required_selectors = [
        'cookie_accept', 'first_name', 'last_name', 'email', 'country',
        'postcode', 'address_line_1', 'town', 'submit_button'
    ]
    
    errors = []
    for selector in required_selectors:
        if selector not in SELECTORS or not SELECTORS[selector]:
            errors.append(f"  ❌ 缺少选择器: {selector}")
    
    if errors:
        print("❌ 选择器配置有误:")
        for error in errors:
            print(error)
        return False
    else:
        print("✅ 选择器配置正确")
        return True

def test_delays():
    """测试延迟配置"""
    print("⏱️ 测试延迟配置...")
    
    errors = []
    for key, value in DELAYS.items():
        if not isinstance(value, (int, float)) or value < 0:
            errors.append(f"  ❌ {key} 必须是非负数")
    
    if errors:
        print("❌ 延迟配置有误:")
        for error in errors:
            print(error)
        return False
    else:
        print("✅ 延迟配置正确")
        return True

def test_url():
    """测试 URL 配置"""
    print("🌐 测试 URL 配置...")
    
    if not GIFFGAFF_URL or not GIFFGAFF_URL.startswith('https://www.giffgaff.com/'):
        print("❌ URL 配置不正确")
        return False
    else:
        print("✅ URL 配置正确")
        return True

def display_config_summary():
    """显示配置摘要"""
    print("\n📋 配置摘要:")
    print("=" * 50)
    print(f"用户姓名: {USER_INFO.get('first_name', '')} {USER_INFO.get('last_name', '')}")
    print(f"邮箱地址: {USER_INFO.get('email', '')}")
    print(f"国家: {USER_INFO.get('country', '')}")
    print(f"邮编: {USER_INFO.get('postcode', '')}")
    print(f"地址: {USER_INFO.get('address_line_1', '')}")
    if USER_INFO.get('address_line_2'):
        print(f"地址2: {USER_INFO.get('address_line_2', '')}")
    print(f"城市: {USER_INFO.get('town', '')}")
    print(f"无头模式: {'是' if SCRIPT_CONFIG.get('headless', False) else '否'}")
    print(f"等待确认: {'是' if SCRIPT_CONFIG.get('wait_for_confirmation', True) else '否'}")
    print(f"保存截图: {'是' if SCRIPT_CONFIG.get('screenshot_enabled', True) else '否'}")

def main():
    """主测试流程"""
    print("🧪 giffgaff 自动化脚本配置测试")
    print("=" * 50)
    
    tests = [
        test_user_info,
        test_browser_config,
        test_script_config,
        test_selectors,
        test_delays,
        test_url
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("📊 测试结果:")
    print("=" * 50)
    print(f"通过: {passed}/{total}")
    
    if passed == total:
        print("🎉 所有配置测试通过！")
        display_config_summary()
        print("\n✅ 可以运行主脚本: python giffgaff_automation.py")
        return True
    else:
        print("❌ 部分配置测试失败，请检查 config.py 文件")
        print("📖 参考 README.md 了解正确的配置方法")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
