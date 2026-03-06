# -*- coding: utf-8 -*-

"""
自动打开指定视频页面并播放 (优化版)
- 使用 Playwright 连接到 Chrome 调试端口 (9222)
- 通过多线程实现 GUI 响应与自动化任务并行
- 增强了对单个页面上多个视频的播放支持
- 新增：整体进度条和实时状态监控
- 更新：新增功能，确保每个视频从头开始播放 (currentTime = 0)
- 新增：支持自定义倍速播放，并自动调整等待时间
- 优化：确保播放完毕或跳过时，原 URL 页面会被关闭
"""

import os
import time
import subprocess
from typing import Optional, List
from datetime import datetime

import requests
import tkinter as tk
from tkinter import scrolledtext, messagebox
import tkinter.ttk as ttk
import threading

# 导入 Playwright 同步 API
try:
    from playwright.sync_api import sync_playwright, Playwright, Page, Error as PlaywrightError
except ImportError:
    print("错误：未安装 playwright。请运行 'pip install playwright' 和 'playwright install'。")
    exit(1)

# ================= 配置 (按需修改) =================
DEBUG_PORT = 9222
# 在此处替换为您需要自动播放的视频 URL 列表
VIDEO_URLS: List[str] = [
    # "https://www.zjce.gov.cn/videos/detail/020405eb153a46bea6e020d0f8bc74fb?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/202375ffc17c4200b3c4c10e98f157e3?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/7f4ab2a98e48472da419056ca689214b?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/95a655d3a12c4b209233353725cb4141?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/ec6e84535b5d478f80db9585198eadca?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/6cd3f0426c6b4978a50743147f25bb4b?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/9e050e3c95874b1a83a1949731681210?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/b4dde3e17f364d00b8785b31e4732820?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/17c804aece024e91af8a55f4053d68ca?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/67ae00b46fe14147a8fa777aab0ccfb2?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/70cf6558d1ec4bda869976fa486b3d71?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/a1211927076945c0942381bd612f4a25?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/d205b9961a9a43cf97e187a1e858e7bb?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/3a640a1ee8d840bd86f4b9567799b446?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/484df9d084b24cdcaf4d3a8f7c763298?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/4765f5f74a1b4a91949eece1162609cb?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/387665b78a14453e864d94ae8b32b09f?bizType=0",
    "https://www.zjce.gov.cn/videos/detail/9b8271a6fc4342cc859b7b0edfdf440a?bizType=0",
    "https://www.zjce.gov.cn/videos/detail/6672e60a75204ac39bef0ecdbe368c10?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/6374260aca3d42d9b023b8ae70f1b605?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/64b764230b7a4e389558baa71962909f?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/5aaf6cd926b1410283dce5dfdc841a12?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/5d700430d18d42e7a9b9137e324f3a73?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/8f67cd4192ef4f838f4f72a7e1e5a777?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/91ee06ade2464c369143c50d36076907?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/ae0f035b28a249b4b78a0645adf8e860?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/66526b468b6d468a8c993eb7b962a8eb?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/59fd23db4dbc469085160c2d0e1739d7?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/58e3d239481142a48aac52aede14d332?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/31f42a760f0245888c2cb3e02b97a6ca?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/995de0333406474099f55677e33e8391?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/f6f833852cf14ed5a4bda05382759ccc?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/500a22af10604e6a9da797b65bc2c879?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/641423dee07c4a8abc67e5f659b1e5da?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/041b9972976e4e90980ec5dfb175e31f?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/b0d17f59b8e743638dbe4e1f1a27d717?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/bee5c16bf0ca4eb2a4e34ac08ee7f2c5?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/d77433aaa57b440ead93af8b349c8fff?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/e00f63782e02476cb2b79f16b4dd1fc9?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/0c3d4324f0d44f8a8ee8e5798f16b55d?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/2515937be0b34d04b9a779c3e59e94fe?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/b16d9f2fc2174d97899a3cc7458e41c4?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/82e46537315b4f6c8fe1b24d0a19c1c1?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/f4def6699d344fd29ba762fd9ae84cda?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/60a334b3fb5d4ebbb4fbf5f412eab6be?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/9771dbbea6e6438fbc0577d9e6f6546b?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/372a57abc1584de69b6ea767148fd4c7?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/5d22269c7c73492988a87ee0456e00d6?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/6a90342512954dea8c3d50b5ff22faf8?bizType=1"
]
# ==================================================

# 全局 GUI / 控制变量
log_text_widget: Optional[scrolledtext.ScrolledText] = None
stop_event = threading.Event()
browser_process: Optional[subprocess.Popen] = None
overall_progress_bar: Optional[ttk.Progressbar] = None
status_label: Optional[tk.Label] = None
speed_combobox: Optional[ttk.Combobox] = None  # 新增：倍速选择下拉框


def safe_log(msg: str):
    """线程安全地把日志推送到 Tkinter 文本框，同时输出到 stdout"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    text = f"[{timestamp}] {msg}\n"
    print(text, end="")

    if log_text_widget:
        def append():
            log_text_widget.config(state=tk.NORMAL)
            log_text_widget.insert(tk.END, text)
            log_text_widget.see(tk.END)
            log_text_widget.config(state=tk.DISABLED)

        log_text_widget.after(0, append)


def update_gui_status(status_msg: str, progress_percent: float = -1.0):
    """线程安全地更新状态标签和进度条"""
    if status_label and overall_progress_bar:
        def update():
            status_label.config(text=status_msg)
            if progress_percent != -1.0:
                overall_progress_bar['value'] = int(progress_percent)

        status_label.after(0, update)


def check_debug_port_available(port: int, timeout: int = 2) -> bool:
    """检查 127.0.0.1:port 是否有 /json/version 可访问 (Chrome CDP)"""
    try:
        url = f"http://127.0.0.1:{port}/json/version"
        r = requests.get(url, timeout=timeout)
        if r.status_code == 200:
            safe_log(f"✅ 检测到调试端口 {port} 已被监听 (Chrome CDP 响应)。")
            return True
    except requests.exceptions.RequestException:
        pass
    safe_log(f"调试端口 {port} 暂未检测到监听。")
    return False


def find_chrome_executable() -> Optional[str]:
    """在常见位置搜索系统 Chrome 可执行文件"""
    try:
        from playwright._impl._locator import get_playwright_browsers_path
        p_path = os.path.join(get_playwright_browsers_path(), 'chromium', 'chrome-win')
        if os.path.exists(os.path.join(p_path, 'chrome.exe')):
            safe_log(f"找到 Playwright 内置 Chrome: {p_path}")
            return os.path.join(p_path, 'chrome.exe')
    except Exception:
        pass

    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    if os.name == 'posix':
        candidates.extend([
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/usr/bin/google-chrome",
            "/usr/bin/chromium-browser",
        ])

    for p in candidates:
        if p and os.path.exists(p):
            safe_log(f"找到系统 Chrome 可执行文件: {p}")
            return p

    safe_log("未在常见路径找到 Chrome 可执行文件。")
    return None


def start_chrome_with_debug_port(port: int = DEBUG_PORT, user_profile: Optional[str] = None) -> Optional[
    subprocess.Popen]:
    """启动系统 Chrome 并打开 remote debugging port"""
    global browser_process

    if check_debug_port_available(port):
        safe_log(f"端口 {port} 已在使用，跳过启动。")
        return None

    chrome_path = find_chrome_executable()
    if not chrome_path:
        safe_log("❌ 找不到 Chrome 可执行文件。")
        return None

    if user_profile is None:
        user_profile = os.path.join(os.path.expanduser("~"), ".chrome_debug_profile")

    os.makedirs(user_profile, exist_ok=True)

    cmd = [
        chrome_path,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={user_profile}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-timer-throttling",
    ]

    safe_log("启动 Chrome 命令：" + " ".join(cmd))
    try:
        devnull = subprocess.DEVNULL
        browser_process = subprocess.Popen(cmd, stdout=devnull, stderr=devnull)
        safe_log(f"已启动 Chrome (PID={browser_process.pid})，等待 CDP 接口就绪...")

        time.sleep(2)

        max_wait = 20
        begin = time.time()
        while time.time() - begin < max_wait:
            if check_debug_port_available(port, timeout=1):
                safe_log("✅ Chrome CDP 接口就绪。")
                return browser_process
            if stop_event.is_set():
                break
            time.sleep(1)

        safe_log("❌ Chrome 启动后 CDP 接口未在超时内就绪。")
        return browser_process
    except Exception as e:
        safe_log(f"❌ 启动 Chrome 失败: {e}")
        return None


def get_video_duration(page: Page, video_idx: int) -> float:
    """通过 JS 获取指定索引视频的准确时长"""
    duration = page.evaluate(f"""
        () => {{
            let videos = document.querySelectorAll('video');
            if (videos[{video_idx}] && isFinite(videos[{video_idx}].duration)) {{
                return videos[{video_idx}].duration;
            }}
            return 0;
        }}
    """)
    return float(duration)


def is_video_auto_playing(page: Page, video_idx: int) -> bool:
    """检测视频是否已自动播放"""
    try:
        is_playing = page.evaluate(f"""
            () => {{
                let videos = document.querySelectorAll('video');
                if (videos[{video_idx}]) {{
                    return !videos[{video_idx}].paused;
                }}
                return false;
            }}
        """)
        return bool(is_playing)
    except Exception as e:
        safe_log(f"  ⚠ 检测自动播放状态失败: {e}")
        return False


def set_playback_rate(page: Page, video_idx: int, rate: float):
    """设置指定视频的播放倍速"""
    page.evaluate(f"""
        () => {{
            let videos = document.querySelectorAll('video');
            if (videos[{video_idx}]) {{
                videos[{video_idx}].playbackRate = {rate};
            }}
        }}
    """)
    safe_log(f"  ⚡ 已将视频倍速设置为: {rate}x")


def attempt_play_video(page: Page, video_idx: int) -> bool:
    """尝试通过点击或 JS 触发播放，并确保视频从头开始播放"""
    safe_log(f"  正在处理第 {video_idx + 1} 个视频...")

    # 1. 确保视频从头开始播放 (设置 currentTime = 0)
    page.evaluate(f"""
        () => {{
            let videos = document.querySelectorAll('video');
            if (videos[{video_idx}]) {{
                videos[{video_idx}].currentTime = 0;
            }}
        }}
    """)
    safe_log("  ✓ 已通过 JS 将视频进度重置为 0。")

    # 2. 检测视频是否已自动播放
    time.sleep(1)  # 等待1秒，让视频有时间开始播放
    if is_video_auto_playing(page, video_idx):
        safe_log("  ✅ 检测到视频已自动播放，跳过手动点击。")
        return True

    # 3. 如果未自动播放，尝试找到并点击播放按钮
    safe_log("  视频未自动播放，尝试点击播放按钮...")
    play_selectors = [
        'button:has-text("播放")',
        'button[aria-label*="播放"]',
        '.play-button',
        '.vjs-big-play-button',
        '.video-js-button',
        'div[class*="play"]',
    ]

    for selector in play_selectors:
        try:
            locator = page.locator(f'video:nth-of-type({video_idx + 1}) + {selector}, {selector}')

            if locator.count() > 0:
                for i in range(locator.count()):
                    element = locator.nth(i)
                    try:
                        if element.is_visible(timeout=500):
                            element.click(timeout=1000)
                            safe_log(f"  ✅ 已通过点击选择器 '{selector}' 成功触发播放。")
                            return True
                    except PlaywrightError:
                        continue
        except PlaywrightError:
            continue
        except Exception:
            continue

    # 4. 如果点击失败，尝试使用 JavaScript 直接播放
    safe_log("  ⚠ 未通过点击找到播放按钮，尝试直接使用 JavaScript 播放...")
    try:
        success = page.evaluate(f"""
            () => {{
                let videos = document.querySelectorAll('video');
                if (videos[{video_idx}]) {{
                    videos[{video_idx}].currentTime = 0;
                    videos[{video_idx}].muted = false; 
                    let playPromise = videos[{video_idx}].play();
                    if (playPromise !== undefined) {{
                        playPromise.catch(e => console.log("JS Play Error:", e));
                    }}
                    return true;
                }}
                return false;
            }}
        """)
        if success:
            safe_log("  ✅ 已通过 JS videos[idx].play() 触发播放。")
            return True
        else:
            safe_log("  ❌ 无法找到视频元素进行 JS 播放。")
            return False

    except PlaywrightError as e:
        safe_log(f"  ❌ JS 触发播放失败: {e}")
        return False


# ============= GUI 回调 & 线程 =============

def threaded_start_chrome():
    """线程：仅启动 Chrome（如果未运行）"""
    safe_log("启动线程：开始启动 Chrome。")

    if check_debug_port_available(DEBUG_PORT):
        messagebox.showinfo("提示", "检测到已有浏览器监听 9222，已跳过启动。")
        return

    stop_event.clear()
    t = threading.Thread(target=_start_chrome_thread, daemon=True)
    t.start()


def _start_chrome_thread():
    """启动 Chrome 的核心线程函数"""
    global browser_process

    if browser_process and browser_process.poll() is None:
        safe_log("已存在 Chrome 进程，跳过启动。")
        return

    browser_process = start_chrome_with_debug_port(DEBUG_PORT)
    if browser_process is None:
        safe_log("❌ Chrome 启动失败，请检查 Chrome 是否已安装。")
        log_text_widget.after(0, lambda: messagebox.showerror("错误", "Chrome 启动失败，请检查日志。"))
    else:
        if not check_debug_port_available(DEBUG_PORT):
            log_text_widget.after(0, lambda: messagebox.showwarning("警告",
                                                                    "Chrome 进程已启动，但 CDP 端口 9222 无法连接。可能是防火墙或配置问题。"))
    safe_log("启动线程：结束。")


def threaded_play_videos():
    """线程：依次播放视频"""
    # 在主线程获取倍速值，避免线程安全问题
    try:
        selected_speed = float(speed_combobox.get())
    except ValueError:
        selected_speed = 1.0
        safe_log("⚠️ 无法解析倍速值，默认使用 1.0x")

    safe_log(f"🚀 将使用倍速: {selected_speed}x")

    stop_event.clear()
    t = threading.Thread(target=_play_videos_thread, args=(selected_speed,), daemon=True)
    t.start()


def _play_videos_thread(playback_rate: float):
    """播放视频的核心逻辑"""
    safe_log("\n" + "=" * 60)
    safe_log(f"开始播放视频自动化任务 (倍速: {playback_rate}x)")
    safe_log("=" * 60)

    if not check_debug_port_available(DEBUG_PORT):
        safe_log("❌ 调试端口 9222 未监听，请先启动浏览器")
        log_text_widget.after(0, lambda: messagebox.showerror("错误", "请先点击'启动 9222 浏览器'"))
        return

    total_urls = len(VIDEO_URLS)
    update_gui_status("任务启动中...", 0)

    try:
        with sync_playwright() as p:
            endpoint = f"http://127.0.0.1:{DEBUG_PORT}"
            safe_log(f"连接到 CDP 终端: {endpoint}")

            browser = p.chromium.connect_over_cdp(endpoint)

            page: Optional[Page] = None
            try:
                context = browser.contexts[0] if browser.contexts else browser.new_context()
                page = context.new_page()
                safe_log("✅ 成功获取 Playwright 页面。")
            except Exception as e:
                safe_log(f"❌ 获取页面失败: {e}")

            for idx, video_url in enumerate(VIDEO_URLS, 1):
                if stop_event.is_set():
                    safe_log("⏹ 播放已停止")
                    break

                url_progress_percent = (idx - 1) / total_urls * 100
                url_status_msg = f"处理URL {idx}/{total_urls}: 导航到 {video_url[:50]}..."
                safe_log(f"\n--- 处理第 {idx}/{total_urls} 个 URL ---")
                update_gui_status(url_status_msg, url_progress_percent)
                safe_log(f"导航到页面: {video_url}")

                if page is None or page.is_closed():
                    try:
                        context = browser.contexts[0] if browser.contexts else browser.new_context()
                        page = context.new_page()
                    except Exception as e:
                        safe_log(f"❌ 重新创建页面失败: {e}，跳过此 URL。")
                        continue

                try:
                    page.goto(video_url, wait_until="load", timeout=60000)
                    safe_log("✅ 页面已加载完成。")

                    time.sleep(3)

                    video_count = page.evaluate("() => document.querySelectorAll('video').length;")
                    safe_log(f"检测到 {video_count} 个视频元素")

                    if video_count == 0:
                        safe_log("⚠️ 页面中未找到 <video> 元素，等待 5 秒后重试。")
                        time.sleep(5)
                        video_count = page.evaluate("() => document.querySelectorAll('video').length;")
                        safe_log(f"第二次检测到 {video_count} 个视频元素")

                        if video_count == 0:
                            safe_log("❌ 仍然未找到视频元素，跳过此 URL。")
                            if page:
                                try:
                                    page.close()
                                    page = None
                                    safe_log("✓ 已关闭当前页面 (未找到视频)。")
                                except Exception:
                                    pass
                            continue

                    # 逐个播放页面中的所有视频
                    for video_idx in range(video_count):
                        if stop_event.is_set():
                            break

                        page.evaluate(f"""
                            () => {{
                                let videos = document.querySelectorAll('video');
                                if (videos[{video_idx}]) {{
                                    videos[{video_idx}].scrollIntoView({{behavior: 'smooth', block: 'center'}});
                                }}
                            }}
                        """)
                        time.sleep(1)

                        current_video_status = f"URL {idx}/{total_urls}, 视频 {video_idx + 1}/{video_count}: 尝试播放..."
                        update_gui_status(current_video_status)

                        if not attempt_play_video(page, video_idx):
                            safe_log("  ❌ 播放尝试失败，跳过此视频。")
                            continue

                        # 播放成功后，设置倍速
                        set_playback_rate(page, video_idx, playback_rate)

                        try:
                            duration = get_video_duration(page, video_idx)

                            if duration > 0 and duration < 3600:
                                # 根据倍速计算实际需要等待的时间
                                real_wait_time = (duration / playback_rate) + 5
                                safe_log(
                                    f"  🎬 视频原长: {duration:.1f}s, 倍速: {playback_rate}x, 预计等待: {real_wait_time:.1f}s")

                                for remaining in range(int(real_wait_time), 0, -1):
                                    if stop_event.is_set():
                                        break

                                    if remaining % 10 == 0 or remaining <= 5:
                                        safe_log(f"  ⏳ 剩余时间: {remaining} 秒")

                                    current_video_time_status = f"URL {idx}/{total_urls}, 视频 {video_idx + 1}/{video_count}: 剩余 {remaining} 秒..."
                                    update_gui_status(current_video_time_status)

                                    time.sleep(1)
                                safe_log("  ✅ 视频播放等待结束。")

                            elif duration >= 3600:
                                safe_log(
                                    f"  ⚠️ 视频时长过长 ({duration / 3600:.1f} 小时)，为安全起见，仅等待 5 分钟 (300秒)...")
                                wait_time = 300
                                for remaining in range(wait_time, 0, -1):
                                    if stop_event.is_set(): break
                                    if remaining % 60 == 0 or remaining <= 5:
                                        safe_log(f"  ⏳ 剩余时间: {remaining} 秒")
                                    current_video_time_status = f"URL {idx}/{total_urls}, 视频 {video_idx + 1}/{video_count}: (时长过长) 剩余 {remaining} 秒..."
                                    update_gui_status(current_video_time_status)
                                    time.sleep(1)
                                safe_log("  ✅ 视频播放等待结束。")

                            else:
                                safe_log("  ⚠️ 无法获取到有效视频时长 (duration=0)，等待 60 秒...")
                                for remaining in range(60, 0, -1):
                                    if stop_event.is_set(): break
                                    current_video_time_status = f"URL {idx}/{total_urls}, 视频 {video_idx + 1}/{video_count}: (未知时长) 剩余 {remaining} 秒..."
                                    update_gui_status(current_video_time_status)
                                    time.sleep(1)

                        except PlaywrightError as e:
                            safe_log(f"  ❌ 获取视频时长或等待播放时出错: {e}，跳过等待。")
                            time.sleep(5)

                    if not stop_event.is_set():
                        safe_log(f"✅ 第 {idx} 个 URL 的所有 {video_count} 个视频播放完毕。")

                        if page:
                            try:
                                page.close()
                                page = None
                                safe_log("✓ 播放完毕，已关闭当前页面。")
                            except Exception:
                                pass

                    if idx < len(VIDEO_URLS) and not stop_event.is_set():
                        safe_log(f"准备播放下一个 URL，间隔 5 秒...")
                        time.sleep(5)

                except PlaywrightError as e:
                    safe_log(f"❌ 播放第 {idx} 个 URL 时发生 Playwright 错误: {e}")
                    if page:
                        try:
                            page.close()
                            page = None
                            safe_log("✓ 发生错误，已关闭当前页面。")
                        except Exception:
                            pass
                    continue
                except Exception as e:
                    safe_log(f"❌ 播放第 {idx} 个 URL 时发生未知错误: {e}")
                    if page:
                        try:
                            page.close()
                            page = None
                            safe_log("✓ 发生错误，已关闭当前页面。")
                        except Exception:
                            pass
                    continue

            if page and not page.is_closed():
                page.close()

            if not stop_event.is_set():
                safe_log("\n" + "=" * 60)
                safe_log("🎉 所有视频播放完毕！")
                safe_log("=" * 60)
                update_gui_status("🎉 所有任务完成！", 100)
                log_text_widget.after(0, lambda: messagebox.showinfo("完成", "所有视频播放完毕！"))

    except Exception as e:
        safe_log(f"❌ 播放视频主流程异常: {e}")
        current_progress_value = overall_progress_bar['value'] if overall_progress_bar else 0
        update_gui_status(f"❌ 任务中断: {e}", current_progress_value)
        log_text_widget.after(0, lambda: messagebox.showerror("错误", f"播放失败: {e}"))


def do_stop():
    """停止运行：设置停止事件并尝试终止启动的 Chrome 进程"""
    safe_log("收到停止信号，正在尝试终止线程与子进程...")
    current_progress_value = overall_progress_bar['value'] if overall_progress_bar else 0
    update_gui_status("⏹ 任务已停止...", current_progress_value)
    stop_event.set()
    global browser_process
    if browser_process and browser_process.poll() is None:
        try:
            browser_process.terminate()
            safe_log("已终止 Chrome 启动的子进程。")
        except Exception as e:
            safe_log(f"终止 Chrome 子进程失败: {e}")


# ============= GUI 创建 =============

def create_gui():
    global log_text_widget, status_label, overall_progress_bar, speed_combobox
    root = tk.Tk()
    root.title("视频播放自动化工具 V1.4 (倍速版)")
    root.geometry("900x750")
    root.resizable(True, True)

    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure("green.Horizontal.TProgressbar", foreground='#4CAF50', background='#4CAF50')

    title = tk.Label(root, text="视频播放自动化工具 (倍速版)", font=("Arial", 18, "bold"))
    title.pack(pady=8)

    # 控制栏 Frame
    frame = tk.Frame(root)
    frame.pack(pady=6)

    # 1. 启动浏览器按钮
    btn_start = tk.Button(frame, text="启动 9222 浏览器", command=threaded_start_chrome,
                          width=16, height=2, bg="#4CAF50", fg="white", font=("Arial", 10, "bold"))
    btn_start.grid(row=0, column=0, padx=6)

    # 2. 倍速选择 (Label + Combobox)
    speed_frame = tk.Frame(frame)
    speed_frame.grid(row=0, column=1, padx=6)

    tk.Label(speed_frame, text="播放倍速:", font=("Arial", 10)).pack(anchor="w")
    speed_combobox = ttk.Combobox(speed_frame, values=['1.0', '1.25', '1.5', '2.0', '3.0', '5.0', '10.0', '16.0'],
                                  width=6, font=("Arial", 11))
    speed_combobox.set('1.0')  # 默认值
    speed_combobox.pack()

    # 3. 播放按钮
    btn_play = tk.Button(frame, text="开始播放", command=threaded_play_videos,
                         width=16, height=2, bg="#2196F3", fg="white", font=("Arial", 10, "bold"))
    btn_play.grid(row=0, column=2, padx=6)

    # 4. 停止按钮
    btn_stop = tk.Button(frame, text="停止", command=do_stop,
                         width=16, height=2, bg="#F44336", fg="white", font=("Arial", 10, "bold"))
    btn_stop.grid(row=0, column=3, padx=6)

    # 状态监控区
    monitor_frame = tk.Frame(root)
    monitor_frame.pack(fill=tk.X, padx=10, pady=(10, 0))

    tk.Label(monitor_frame, text="当前状态:", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=(0, 5))

    status_label = tk.Label(monitor_frame, text="等待开始...", fg="blue", font=("Arial", 10))
    status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

    tk.Label(root, text="整体进度 (URL完成百分比):", font=("Arial", 10, "bold")).pack(anchor="w", padx=10, pady=(5, 0))

    overall_progress_bar = ttk.Progressbar(root, orient="horizontal", length=880, mode="determinate", value=0,
                                           style="green.Horizontal.TProgressbar")
    overall_progress_bar.pack(fill=tk.X, padx=10)

    lbl = tk.Label(root, text="日志输出:", font=("Arial", 10, "bold"))
    lbl.pack(anchor="w", padx=10, pady=(10, 0))

    log_text_widget = scrolledtext.ScrolledText(root, height=26, width=120, wrap=tk.WORD, font=("Courier", 9),
                                                state=tk.DISABLED)
    log_text_widget.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

    safe_log("✓ 视频播放自动化工具已就绪 (V1.4 倍速版)")
    safe_log(f"调试端口: {DEBUG_PORT}")
    safe_log(f"待播放 URL 数: {len(VIDEO_URLS)}")
    safe_log("\n使用流程:")
    safe_log("1. 点击 '启动 9222 浏览器' 启动 Chrome")
    safe_log("2. 选择想要的 '播放倍速' (例如 2.0)")
    safe_log("3. 点击 '开始播放'。程序会自动设置倍速并计算剩余时间。")

    def on_closing():
        if messagebox.askokcancel("退出", "确定退出？"):
            do_stop()
            root.after(500, root.destroy)

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    create_gui()