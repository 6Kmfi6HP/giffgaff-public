#!/usr/bin/env python3
"""
简单的 Camoufox 测试脚本
用于验证 Camoufox 是否能正常启动
"""

import asyncio
from camoufox.async_api import AsyncCamoufox

async def test_camoufox():
    """测试 Camoufox 基本功能"""
    print("🧪 测试 Camoufox 基本功能...")
    
    try:
        # 最简单的配置
        print("  - 尝试启动 Camoufox...")
        async with AsyncCamoufox(
            headless=True,
            i_know_what_im_doing=True
        ) as browser:
            print("  ✅ Camoufox 启动成功")
            
            # 创建页面
            page = await browser.new_page()
            print("  ✅ 页面创建成功")
            
            # 导航到测试页面
            await page.goto('https://httpbin.org/user-agent')
            print("  ✅ 页面导航成功")
            
            # 获取页面标题
            title = await page.title()
            print(f"  ✅ 页面标题: {title}")
            
            # 等待一下
            await asyncio.sleep(2)
            
        print("🎉 Camoufox 测试成功！")
        return True
        
    except Exception as e:
        print(f"❌ Camoufox 测试失败: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_camoufox())
    if success:
        print("\n✅ 所有测试通过！Camoufox 工作正常。")
    else:
        print("\n❌ 测试失败，请检查 Camoufox 安装。")
