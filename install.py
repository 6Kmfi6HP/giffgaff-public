#!/usr/bin/env python3
"""
安装脚本 - giffgaff 自动化脚本
自动安装所需依赖和 Camoufox 浏览器
"""

import subprocess
import sys
import os

def run_command(command, description):
    """运行命令并显示进度"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} 完成")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} 失败: {e}")
        print(f"错误输出: {e.stderr}")
        return False

def check_python_version():
    """检查 Python 版本"""
    print("🐍 检查 Python 版本...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ 需要 Python 3.8 或更高版本")
        return False
    print(f"✅ Python 版本: {version.major}.{version.minor}.{version.micro}")
    return True

def install_dependencies():
    """安装 Python 依赖"""
    dependencies = [
        "camoufox[geoip]",
        "asyncio"
    ]
    
    for dep in dependencies:
        if not run_command(f"pip install -U {dep}", f"安装 {dep}"):
            return False
    return True

def setup_camoufox():
    """设置 Camoufox 浏览器"""
    print("🦊 设置 Camoufox 浏览器...")
    
    # 检查是否已安装
    try:
        result = subprocess.run("camoufox version", shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Camoufox 已安装")
        else:
            print("📥 下载 Camoufox 浏览器...")
            if not run_command("camoufox fetch", "下载 Camoufox"):
                # 尝试使用 Python 模块方式
                if not run_command("python -m camoufox fetch", "下载 Camoufox (备用方法)"):
                    return False
    except FileNotFoundError:
        print("📥 下载 Camoufox 浏览器...")
        if not run_command("python -m camoufox fetch", "下载 Camoufox"):
            return False
    
    return True

def create_example_config():
    """创建示例配置文件"""
    if os.path.exists("config.py"):
        print("⚠️ config.py 已存在，跳过创建")
        return True
        
    print("📝 创建示例配置文件...")
    # config.py 应该已经存在，这里只是检查
    if os.path.exists("config.py"):
        print("✅ 配置文件已存在")
        return True
    else:
        print("❌ 配置文件不存在，请确保 config.py 文件在当前目录")
        return False

def test_installation():
    """测试安装是否成功"""
    print("🧪 测试安装...")
    
    # 测试导入
    try:
        import camoufox
        print("✅ Camoufox 模块导入成功")
    except ImportError as e:
        print(f"❌ Camoufox 模块导入失败: {e}")
        return False
    
    # 测试 Camoufox 路径
    try:
        result = subprocess.run("camoufox path", shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Camoufox 路径: {result.stdout.strip()}")
        else:
            result = subprocess.run("python -m camoufox path", shell=True, capture_output=True, text=True)
            if result.returncode == 0:
                print(f"✅ Camoufox 路径: {result.stdout.strip()}")
            else:
                print("⚠️ 无法获取 Camoufox 路径，但这不影响使用")
    except Exception as e:
        print(f"⚠️ 测试 Camoufox 路径时出错: {e}")
    
    return True

def main():
    """主安装流程"""
    print("🚀 giffgaff 自动化脚本安装程序")
    print("=" * 50)
    
    # 检查 Python 版本
    if not check_python_version():
        sys.exit(1)
    
    # 安装依赖
    if not install_dependencies():
        print("❌ 依赖安装失败")
        sys.exit(1)
    
    # 设置 Camoufox
    if not setup_camoufox():
        print("❌ Camoufox 设置失败")
        sys.exit(1)
    
    # 创建配置文件
    if not create_example_config():
        print("❌ 配置文件创建失败")
        sys.exit(1)
    
    # 测试安装
    if not test_installation():
        print("❌ 安装测试失败")
        sys.exit(1)
    
    print("\n🎉 安装完成！")
    print("=" * 50)
    print("📋 下一步操作：")
    print("1. 编辑 config.py 文件，填写你的个人信息")
    print("2. 运行脚本: python giffgaff_automation.py")
    print("3. 查看 README.md 了解更多使用说明")
    print("\n⚠️ 注意：请确保填写真实的英国地址信息！")

if __name__ == "__main__":
    main()
