#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
自动打开指定视频页面并播放
"""

import os
import time
import subprocess
from typing import Optional
from datetime import datetime

import requests
import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading

from playwright.sync_api import sync_playwright

# ================= 配置 (按需修改) =================
DEBUG_PORT = 9222
VIDEO_URLS = [
    "https://www.zjce.gov.cn/videos/detail/020405eb153a46bea6e020d0f8bc74fb?bizType=1",
    "https://www.zjce.gov.cn/videos/detail/202375ffc17c4200b3c4c10e98f157e3?bizType=1"
]
# ==================================================

# 全局 GUI / 控制
log_text_widget = None
stop_event = threading.Event()
browser_process: Optional[subprocess.Popen] = None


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


def check_debug_port_available(port: int, timeout: int = 2) -> bool:
    """检查 127.0.0.1:port 是否有 /json/version 可访问（Chrome CDP）"""
    try:
        r = requests.get(f"http://127.0.0.1:{port}/json/version", timeout=timeout)
        if r.status_code == 200:
            safe_log(f"检测到调试端口 {port} 已被监听 (Chrome CDP 响应)。")
            return True
    except Exception:
        pass
    safe_log(f"调试端口 {port} 暂未检测到监听。")
    return False


def find_chrome_executable() -> Optional[str]:
    """在常见位置搜索系统 Chrome 可执行文件（Windows/macOS/Linux）"""
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    try:
        import winreg
        reg_key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, reg_key) as key:
                path = winreg.QueryValue(key, None)
                if path:
                    candidates.append(path)
        except Exception:
            pass
    except Exception:
        pass

    for p in candidates:
        if p and os.path.exists(p):
            safe_log(f"找到 Chrome 可执行文件: {p}")
            return p

    safe_log("未在常见路径找到 Chrome 可执行文件。")
    return None


def start_chrome_with_debug_port(port: int = DEBUG_PORT, user_profile: Optional[str] = None) -> Optional[
    subprocess.Popen]:
    """启动系统 Chrome 并打开 remote debugging port"""
    global browser_process
    chrome_path = find_chrome_executable()
    if not chrome_path:
        safe_log("找不到系统 Chrome，请安装或手动指定路径。")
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
    ]

    safe_log("启动 Chrome 命令：" + " ".join(cmd))
    try:
        devnull = subprocess.DEVNULL
        browser_process = subprocess.Popen(cmd, stdout=devnull, stderr=devnull)
        safe_log(f"已启动 Chrome (PID={browser_process.pid})，等待 CDP 接口就绪...")
        max_wait = 20
        begin = time.time()
        while time.time() - begin < max_wait:
            if check_debug_port_available(port, timeout=1):
                safe_log("Chrome CDP 接口就绪。")
                return browser_process
            if stop_event.is_set():
                break
            time.sleep(0.5)
        safe_log("Chrome 启动后 CDP 接口未在超时内就绪。")
        return browser_process
    except Exception as e:
        safe_log(f"启动 Chrome 失败: {e}")
        return None


# ============= GUI 回调 & 线程 =============

def threaded_start_chrome():
    """线程：仅启动 Chrome（如果未运行）"""
    if check_debug_port_available(DEBUG_PORT):
        messagebox.showinfo("提示", "检测到已有浏览器监听 9222，已跳过启动。")
        return

    stop_event.clear()
    t = threading.Thread(target=_start_chrome_thread, daemon=True)
    t.start()


def _start_chrome_thread():
    safe_log("启动线程：开始启动 Chrome（如有需要）。")
    start_chrome_with_debug_port(DEBUG_PORT)
    safe_log("启动线程：结束。")


def threaded_play_videos():
    """线程：依次播放视频"""
    stop_event.clear()
    t = threading.Thread(target=_play_videos_thread, daemon=True)
    t.start()


def _play_videos_thread():
    """播放视频的核心逻辑"""
    safe_log("\n" + "=" * 60)
    safe_log("开始播放视频")
    safe_log("=" * 60)

    if not check_debug_port_available(DEBUG_PORT):
        safe_log("❌ 调试端口 9222 未监听，请先启动浏览器")
        log_text_widget.after(0, lambda: messagebox.showerror("错误", "请先点击'启动 9222 浏览器'"))
        return

    try:
        with sync_playwright() as p:
            endpoint = f"http://127.0.0.1:{DEBUG_PORT}"
            browser = p.chromium.connect_over_cdp(endpoint)

            # 创建或获取上下文
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            page = None

            for idx, video_url in enumerate(VIDEO_URLS, 1):
                if stop_event.is_set():
                    safe_log("⏹ 播放已停止")
                    break

                safe_log(f"\n--- 处理第 {idx}/{len(VIDEO_URLS)} 个视频 ---")
                safe_log(f"打开页面: {video_url}")

                try:
                    # 关闭之前的页面（如果存在）
                    if page:
                        try:
                            page.close()
                            safe_log("✓ 已关闭上一个页面")
                        except:
                            pass

                    # 创建新页面
                    page = context.new_page()
                    page.goto(video_url, wait_until="load", timeout=30000)
                    safe_log("✓ 页面已加载")

                    # 等待页面完全加载
                    time.sleep(3)

                    # 获取页面中的所有视频
                    safe_log("正在检测页面中的视频...")
                    video_count = page.evaluate("""
                        () => {
                            return document.querySelectorAll('video').length;
                        }
                    """)
                    safe_log(f"检测到 {video_count} 个视频元素")

                    if video_count == 0:
                        safe_log("⚠ 页面中未找到视频元素")
                        continue

                    # 逐个播放页面中的所有视频
                    for video_idx in range(video_count):
                        if stop_event.is_set():
                            safe_log("⏹ 播放已停止")
                            break

                        safe_log(f"\n  [视频 {video_idx + 1}/{video_count}]")

                        # 滚动到该视频
                        page.evaluate(f"""
                            () => {{
                                let videos = document.querySelectorAll('video');
                                if (videos[{video_idx}]) {{
                                    videos[{video_idx}].scrollIntoView({{behavior: 'smooth', block: 'center'}});
                                }}
                            }}
                        """)
                        time.sleep(1)

                        # 尝试找到并点击对应视频的播放按钮
                        safe_log(f"  正在寻找第 {video_idx + 1} 个视频的播放按钮...")

                        play_selectors = [
                            'button[aria-label*="播放"]',
                            'button.play-button',
                            'button.vjs-big-play-button',
                            '.video-play-button',
                            'div[class*="play"]',
                            'button[title*="播放"]',
                        ]

                        play_clicked = False
                        for selector in play_selectors:
                            try:
                                elements = page.locator(selector)
                                if elements.count() > 0:
                                    # 找到第一个可见的按钮并点击
                                    for i in range(elements.count()):
                                        try:
                                            if elements.nth(i).is_visible():
                                                safe_log(f"  找到播放按钮: {selector}")
                                                elements.nth(i).click()
                                                play_clicked = True
                                                safe_log("  ✓ 已点击播放")
                                                break
                                        except:
                                            pass
                                    if play_clicked:
                                        break
                            except:
                                pass

                        if not play_clicked:
                            safe_log("  ⚠ 未找到播放按钮，尝试直接触发播放...")
                            # 尝试使用JavaScript直接播放
                            page.evaluate(f"""
                                () => {{
                                    let videos = document.querySelectorAll('video');
                                    if (videos[{video_idx}]) {{
                                        videos[{video_idx}].play();
                                        return true;
                                    }}
                                    return false;
                                }}
                            """)

                        # 等待视频播放
                        time.sleep(2)
                        safe_log(f"  🎬 视频已开始播放")

                        # 获取视频时长
                        try:
                            video_info = page.evaluate(f"""
                                () => {{
                                    let videos = document.querySelectorAll('video');
                                    if (videos[{video_idx}]) {{
                                        return {{
                                            duration: videos[{video_idx}].duration,
                                            currentTime: videos[{video_idx}].currentTime
                                        }};
                                    }}
                                    return null;
                                }}
                            """)

                            if video_info and video_info['duration'] > 0:
                                duration = video_info['duration']
                                safe_log(f"  视频时长: {duration:.0f} 秒")

                                # 等待视频播放完毕
                                safe_log(f"  等待视频播放完毕...")
                                wait_time = duration + 5
                                safe_log(f"  预计等待时间: {wait_time:.0f} 秒")

                                for remaining in range(int(wait_time), 0, -1):
                                    if stop_event.is_set():
                                        safe_log("  ⏹ 播放已停止")
                                        break

                                    # 每10秒输出一次日志
                                    if remaining % 10 == 0 or remaining <= 5:
                                        safe_log(f"  ⏳ 剩余时间: {remaining} 秒")
                                    time.sleep(1)
                            else:
                                safe_log("  ⚠ 无法获取视频时长，等待60秒...")
                                time.sleep(60)
                        except Exception as e:
                            safe_log(f"  ⚠ 获取视频信息失败: {e}，等待60秒...")
                            time.sleep(60)

                        safe_log(f"  ✓ 第 {video_idx + 1} 个视频播放完毕")

                        # 视频之间稍作停顿
                        if video_idx < video_count - 1:
                            time.sleep(2)

                    safe_log(f"✓ 第 {idx} 个页面的所有视频播放完毕")

                    # 关闭当前页面
                    if page:
                        try:
                            page.close()
                            safe_log("✓ 已关闭当前页面")
                        except:
                            pass
                        page = None

                    # 视频之间的间隔
                    if idx < len(VIDEO_URLS):
                        safe_log(f"准备播放下一个视频，稍候...")
                        time.sleep(2)

                except Exception as e:
                    safe_log(f"❌ 播放第 {idx} 个视频时出错: {e}")
                    if page:
                        try:
                            page.close()
                        except:
                            pass
                        page = None
                    continue

            browser.close()
            safe_log("\n" + "=" * 60)
            safe_log("✓ 所有视频播放完毕！")
            safe_log("=" * 60)
            log_text_widget.after(0, lambda: messagebox.showinfo("完成", "所有视频播放完毕！"))

    except Exception as e:
        safe_log(f"❌ 播放视频异常: {e}")
        log_text_widget.after(0, lambda: messagebox.showerror("错误", f"播放失败: {e}"))


def do_stop():
    """停止运行：设置停止事件并尝试终止启动的 Chrome 进程（如果有）"""
    safe_log("收到停止信号，正在尝试终止线程与子进程...")
    stop_event.set()
    global browser_process
    if browser_process:
        try:
            browser_process.terminate()
            safe_log("已终止 Chrome 启动的子进程。")
        except Exception as e:
            safe_log(f"终止 Chrome 子进程失败: {e}")


# ============= GUI 创建 =============

def create_gui():
    global log_text_widget
    root = tk.Tk()
    root.title("视频播放自动化")
    root.geometry("900x650")
    root.resizable(True, True)

    title = tk.Label(root, text="视频播放自动化", font=("Arial", 18, "bold"))
    title.pack(pady=8)

    frame = tk.Frame(root)
    frame.pack(pady=6)

    btn_start = tk.Button(frame, text="启动 9222 浏览器", command=threaded_start_chrome,
                          width=20, height=2, bg="#4CAF50", fg="white", font=("Arial", 11, "bold"))
    btn_start.grid(row=0, column=0, padx=6)

    btn_play = tk.Button(frame, text="播放视频", command=threaded_play_videos,
                         width=20, height=2, bg="#2196F3", fg="white", font=("Arial", 11, "bold"))
    btn_play.grid(row=0, column=1, padx=6)

    btn_stop = tk.Button(frame, text="停止", command=do_stop,
                         width=20, height=2, bg="#F44336", fg="white", font=("Arial", 11, "bold"))
    btn_stop.grid(row=0, column=2, padx=6)

    lbl = tk.Label(root, text="日志输出:", font=("Arial", 10, "bold"))
    lbl.pack(anchor="w", padx=10)

    log_text_widget = scrolledtext.ScrolledText(root, height=26, width=120, wrap=tk.WORD, font=("Courier", 9),
                                                state=tk.DISABLED)
    log_text_widget.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

    # 初始日志更新
    safe_log("✓ 视频播放自动化工具已就绪")
    safe_log(f"调试端口: {DEBUG_PORT}")
    safe_log(f"待播放视频数: {len(VIDEO_URLS)}")
    safe_log("\n使用流程:")
    safe_log("1. 点击 '启动 9222 浏览器' 启动 Chrome")
    safe_log("2. 点击 '播放视频' 开始自动播放视频")
    safe_log("3. 点击 '停止' 可随时停止播放")

    def on_closing():
        if messagebox.askokcancel("退出", "确定退出？"):
            do_stop()
            root.after(500, root.destroy)

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    create_gui()