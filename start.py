#!/usr/bin/env python3
"""
战役生成器 — 一键启动器

功能：
  1. 路径自适应（自动检测程序所在目录）
  2. Python 版本检测（需 ≥ 3.10）
  3. 虚拟环境自动创建
  4. 依赖自动检测与安装
  5. API Key 交互式配置（首次使用时引导填写）
  6. 启动服务并打开浏览器

用法：
  python start.py            # 默认端口 8000
  python start.py --port 9090  # 自定义端口
  python start.py --no-browser  # 不自动打开浏览器
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

# ============================================================
# 0. 强制 UTF-8 输出（修复 Windows cmd 乱码）
# ============================================================
if sys.platform == "win32":
    # 方法1: 重新配置 stdout/stderr 为 UTF-8
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    # 方法2: 设置环境变量给子进程
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    os.environ.setdefault("PYTHONUTF8", "1")


# ============================================================
# 0.1 路径自适应
# ============================================================

LAUNCHER_DIR = Path(__file__).resolve().parent  # start.py 所在目录即项目根目录
ENV_FILE = LAUNCHER_DIR / ".env"
ENV_EXAMPLE = LAUNCHER_DIR / ".env.example"
VENV_DIR = LAUNCHER_DIR / ".venv"
REQUIREMENTS = LAUNCHER_DIR / "requirements.txt"

# 根据平台确定 venv 中的 python 路径
if sys.platform == "win32":
    VENV_PYTHON = VENV_DIR / "Scripts" / "python.exe"
    VENV_PIP = VENV_DIR / "Scripts" / "pip.exe"
else:
    VENV_PYTHON = VENV_DIR / "bin" / "python"
    VENV_PIP = VENV_DIR / "bin" / "pip"


# ============================================================
# 终端颜色（Windows 也兼容 ANSI）
# ============================================================

class Style:
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


def banner():
    print(Style.CYAN + Style.BOLD)
    print("  +==========================================+")
    print("  |      Battle Generator -- Campaign Tool   |")
    print("  +==========================================+")
    print(Style.RESET)


def section(msg: str):
    print(f"\n{Style.CYAN}▶ {msg}{Style.RESET}")


def success(msg: str):
    print(f"  {Style.GREEN}✓{Style.RESET} {msg}")


def warn(msg: str):
    print(f"  {Style.YELLOW}⚠{Style.RESET} {msg}")


def error(msg: str):
    print(f"  {Style.RED}✗{Style.RESET} {msg}")


# ============================================================
# 1. Python 版本检测
# ============================================================

def check_python():
    section("检测 Python 版本")
    major, minor = sys.version_info[:2]
    print(f"  当前 Python: {major}.{minor}.{sys.version_info.micro}")
    if (major, minor) < (3, 10):
        error(f"需要 Python 3.10+，当前为 {major}.{minor}")
        sys.exit(1)
    success("Python 版本符合要求 (≥ 3.10)")


# ============================================================
# 2. API Key 配置
# ============================================================

def check_env():
    section("检查 API 配置")
    if ENV_FILE.exists():
        success(f"已找到 .env 配置文件")
        return True

    warn("未找到 .env 配置文件，现在引导你填写 API Key")
    print(f"\n  {Style.BOLD}需要两个 API Key：{Style.RESET}")
    print(f"  1. DeepSeek API Key — 从 https://platform.deepseek.com/api_keys 获取")
    print(f"  2. Tavily API Key   — 从 https://app.tavily.com/home 获取（免费 1000次/月）")
    print()

    deepseek_key = input(f"  {Style.CYAN}请输入 DeepSeek API Key (留空跳过): {Style.RESET}").strip()
    tavily_key = input(f"  {Style.CYAN}请输入 Tavily API Key (留空跳过): {Style.RESET}").strip()
    port = input(f"  {Style.CYAN}服务端口 (默认 8000): {Style.RESET}").strip() or "8000"

    # 从 .env.example 读取模板并替换
    if ENV_EXAMPLE.exists():
        content = ENV_EXAMPLE.read_text(encoding="utf-8")
    else:
        content = (
            "DEEPSEEK_API_KEY=your_deepseek_api_key_here\n"
            "DEEPSEEK_MODEL=deepseek-chat\n"
            "TAVILY_API_KEY=your_tavily_api_key_here\n"
            "PORT=8000\n"
            "SESSION_DIR=./sessions\n"
        )

    content = content.replace("your_deepseek_api_key_here", deepseek_key or "your_deepseek_api_key_here")
    content = content.replace("your_tavily_api_key_here", tavily_key or "your_tavily_api_key_here")

    ENV_FILE.write_text(content, encoding="utf-8")
    success(".env 配置文件已创建")

    if not deepseek_key and not tavily_key:
        warn("两个 API Key 均为空，启动后请手动编辑 .env 文件填入正确的 Key")
    elif not deepseek_key:
        warn("DeepSeek API Key 为空，请手动编辑 .env 填入")
    elif not tavily_key:
        warn("Tavily API Key 为空，请手动编辑 .env 填入")

    return True


# ============================================================
# 3. 虚拟环境
# ============================================================

def ensure_venv():
    section("检查虚拟环境")
    if VENV_PYTHON.exists():
        success("虚拟环境已就绪")
        return True

    warn("未找到虚拟环境，正在创建 .venv ...")
    result = subprocess.run(
        [sys.executable, "-m", "venv", str(VENV_DIR)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        error(f"虚拟环境创建失败:\n{result.stderr}")
        sys.exit(1)
    success("虚拟环境创建完成")
    return True


# ============================================================
# 4. 依赖检测与安装
# ============================================================

REQUIRED_PACKAGES = [
    ("fastapi",      "fastapi"),
    ("uvicorn",      "uvicorn"),
    ("dotenv",       "python-dotenv"),
    ("httpx",        "httpx"),
    ("pydantic",     "pydantic"),
]


def check_and_install_deps():
    section("检查依赖")

    # 升级 pip 先
    subprocess.run(
        [str(VENV_PYTHON), "-m", "pip", "install", "--upgrade", "pip", "--quiet"],
        capture_output=True,
    )

    missing = []
    for import_name, pkg_name in REQUIRED_PACKAGES:
        result = subprocess.run(
            [str(VENV_PYTHON), "-c", f"import {import_name}"],
            capture_output=True,
        )
        if result.returncode != 0:
            missing.append(pkg_name)

    if not missing:
        success("所有依赖已就绪")
        return

    warn(f"缺少 {len(missing)} 个依赖: {', '.join(missing)}")
    print(f"  正在安装，请稍候...")

    # 使用清华镜像加速
    result = subprocess.run(
        [
            str(VENV_PIP), "install",
            *missing,
            "-i", "https://pypi.tuna.tsinghua.edu.cn/simple",
            "--quiet",
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        # 回退到默认源
        warn("清华镜像安装失败，尝试默认源...")
        result = subprocess.run(
            [str(VENV_PIP), "install", *missing, "--quiet"],
            capture_output=True,
            text=True,
        )

    if result.returncode != 0:
        error(f"依赖安装失败:\n{result.stderr}")
        print(f"\n  请手动运行: {VENV_PIP} install -r {REQUIREMENTS}")
        sys.exit(1)

    # 二次验证
    still_missing = []
    for import_name, pkg_name in REQUIRED_PACKAGES:
        result = subprocess.run(
            [str(VENV_PYTHON), "-c", f"import {import_name}"],
            capture_output=True,
        )
        if result.returncode != 0:
            still_missing.append(pkg_name)

    if still_missing:
        error(f"以下依赖安装后仍无法导入: {still_missing}")
        sys.exit(1)

    success("依赖安装完成")


# ============================================================
# 5. 启动服务
# ============================================================

def start_server(port: int, open_browser: bool):
    section("启动服务")

    host = "0.0.0.0"
    url = f"http://localhost:{port}"

    print(f"  服务地址: {Style.BOLD}{url}{Style.RESET}")
    print(f"  按 Ctrl+C 停止服务")
    print(f"{Style.CYAN}{'─' * 40}{Style.RESET}")

    # 使用 venv python 运行 uvicorn
    # 关键：cwd 必须在项目根目录，因为 app.main 使用相对路径引用
    env = os.environ.copy()
    env["PYTHONPATH"] = str(LAUNCHER_DIR)

    # 延迟打开浏览器，给服务器启动时间
    if open_browser:
        def _open():
            time.sleep(1.5)
            webbrowser.open(url)
        import threading
        threading.Thread(target=_open, daemon=True).start()

    try:
        process = subprocess.Popen(
            [
                str(VENV_PYTHON), "-m", "uvicorn",
                "app.main:app",
                "--host", host,
                "--port", str(port),
                "--reload",
            ],
            cwd=str(LAUNCHER_DIR),
            env=env,
        )
        process.wait()
    except KeyboardInterrupt:
        print(f"\n{Style.YELLOW}  正在停止服务...{Style.RESET}")
        process.terminate()
        process.wait()
        success("服务已停止")


# ============================================================
# 主入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="战役生成器 — 一键启动器")
    parser.add_argument("--port", type=int, default=None, help="服务端口 (默认从 .env 读取或使用 8000)")
    parser.add_argument("--no-browser", action="store_true", help="不自动打开浏览器")
    parser.add_argument("--skip-deps", action="store_true", help="跳过依赖检查")
    parser.add_argument("--config-only", action="store_true", help="仅配置 .env，不启动服务")
    args = parser.parse_args()

    banner()

    # Step 1: 环境检测
    check_python()

    # Step 2: API 配置
    check_env()

    if args.config_only:
        print(f"\n{Style.GREEN}  .env 配置完成。可以稍后运行 python start.py 启动程序。{Style.RESET}")
        return

    # 读取端口（优先级：命令行 > .env > 默认 8000）
    port = args.port
    if port is None:
        # 尝试从 .env 读取
        try:
            from dotenv import load_dotenv
            load_dotenv(ENV_FILE)
            port = int(os.getenv("PORT", "8000"))
        except Exception:
            port = 8000

    # Step 3: 虚拟环境
    ensure_venv()

    # Step 4: 依赖
    if not args.skip_deps:
        check_and_install_deps()

    # Step 5: 启动
    start_server(port=port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
