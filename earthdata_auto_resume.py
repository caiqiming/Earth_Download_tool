"""
Automatically watch Earthdata Download jobs on Windows.

The script recognizes three states:
1. Downloading + Pause button: print that Earthdata Download is working.
2. Interrupted + Resume button: click Resume automatically.
3. Complete + no Pause/Resume button: print completion and exit.

Usage:
    python earthdata_auto_resume.py

If pywinauto is missing:
    pip install pywinauto

Keep the Earthdata Download window open while this script runs.
Press Ctrl+C in this terminal to stop.
"""

from __future__ import annotations

# argparse 用来读取命令行参数，例如 --interval 3 或 --dry-run。
import argparse
# datetime 用来给终端日志添加当前时间；这里简写成 dt，后面写起来更短。
import datetime as dt
# sys 用来在缺少依赖时退出程序。
import sys
# time 用来让程序每隔几秒检测一次，而不是一直占满 CPU。
import time
# dataclass 用来快速定义一个只保存数据的小类。
from dataclasses import dataclass


# Earthdata Download 正在下载时，窗口左上角显示的状态文字。
DOWNLOADING_TEXT = "Downloading"
# Earthdata Download 下载中断时，窗口左上角显示的状态文字。
INTERRUPTED_TEXT = "Interrupted"
# Earthdata Download 全部下载完成时，窗口左上角显示的状态文字。
COMPLETE_TEXT = "Complete"
# 正在下载时，右上角第一个按钮通常是 Pause。
PAUSE_BUTTON_TEXT = "Pause"
# 下载中断时，右上角第一个按钮通常变成 Resume。
RESUME_BUTTON_TEXT = "Resume"
# 有些窗口刚恢复或刚置前时，内部控件需要一点时间刷新。
WINDOW_READY_DELAY_SECONDS = 0.5


@dataclass
class WindowSnapshot:
    # controls 保存 Earthdata Download 窗口里读取到的所有控件，
    # 包括按钮、文字、文件列表等。
    controls: list
    # read_ok 表示这次读取控件是否成功。
    # 如果权限不一致或窗口异常，读取可能失败。
    read_ok: bool


def log(message: str) -> None:
    # 生成当前时间字符串，方便你在终端里判断每次检测发生的时间。
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # flush=True 表示立刻把日志显示到终端，避免输出被缓存。
    print(f"[{now}] {message}", flush=True)


def load_pywinauto():
    # pywinauto 是 Windows 自动化库，本脚本靠它识别窗口和点击按钮。
    try:
        from pywinauto import Application, Desktop
    except ImportError:
        # 如果当前 Python 环境没有安装 pywinauto，就提示用户安装并退出。
        log("缺少依赖 pywinauto。请先运行：pip install pywinauto")
        sys.exit(1)
    # Application 目前没有实际使用，但保留返回，方便以后扩展连接指定应用进程。
    # Desktop 是本脚本实际使用的对象，用来查找桌面窗口。
    return Application, Desktop


def find_earthdata_window(desktop, title_regex: str):
    # 在当前桌面所有可见窗口中查找标题匹配 title_regex 的窗口。
    # 默认 title_regex 是 .*Earthdata Download.*，也就是标题包含 Earthdata Download。
    windows = desktop.windows(title_re=title_regex, visible_only=True)
    if not windows:
        # 没找到窗口时返回 None，主循环会打印提示。
        return None

    # Prefer the active-looking top-level Earthdata Download window.
    # 如果找到多个匹配窗口，先使用第一个。
    return windows[0]


def prepare_window_for_automation(window) -> bool:
    # 尽量把 Earthdata Download 从最小化状态恢复，并放到前台。
    # 这样可以解决最小化后无法点击 Resume 的问题，也能减少被其他窗口遮挡导致的失败。
    try:
        if window.is_minimized():
            # restore() 会把最小化窗口恢复到普通显示状态。
            window.restore()
            log("Earthdata Download 窗口处于最小化状态，已尝试恢复窗口。")
            time.sleep(WINDOW_READY_DELAY_SECONDS)
    except Exception as exc:
        # 有些程序不支持 is_minimized/restore，失败时继续尝试 set_focus。
        log(f"检查或恢复窗口最小化状态失败：{exc}")

    try:
        # set_focus() 会尝试把目标窗口切到前台，避免鼠标点击点到遮挡窗口。
        window.set_focus()
        time.sleep(WINDOW_READY_DELAY_SECONDS)
        return True
    except Exception as exc:
        # 如果置前失败，后续仍可尝试用 UIA Invoke 操作按钮。
        log(f"将 Earthdata Download 窗口置前失败：{exc}")
        return False


def get_window_snapshot(window) -> WindowSnapshot:
    try:
        # descendants() 会读取窗口中的全部子控件。
        # 这里不直接用 title_re 参数筛选，是为了兼容更多 pywinauto 版本。
        return WindowSnapshot(controls=window.descendants(), read_ok=True)
    except Exception as exc:
        # 如果 Earthdata Download 和脚本权限不一致，或窗口刚好关闭，可能读取失败。
        log(f"读取窗口控件失败：{exc}")
        return WindowSnapshot(controls=[], read_ok=False)


def get_window_snapshot_after_optional_restore(window) -> WindowSnapshot:
    # 温和模式下，平时不打扰屏幕；只有窗口控件读取失败时，才尝试恢复窗口再读一次。
    # 这样可以兼顾后台监控和最小化窗口兼容性。
    snapshot = get_window_snapshot(window)
    if snapshot.read_ok and snapshot.controls:
        return snapshot

    log("后台读取窗口控件失败或控件为空，尝试恢复窗口后重新读取。")
    prepare_window_for_automation(window)
    return get_window_snapshot(window)


def control_text(control) -> str:
    # 不同控件暴露文字的方式可能不同，所以按顺序尝试两种读取方法。
    for getter_name in ("window_text", "element_info.name"):
        try:
            if getter_name == "window_text":
                # 常见控件可以通过 window_text() 读取按钮或文本内容。
                text = control.window_text()
            else:
                # 有些 UIA 控件的文字在 element_info.name 里。
                text = control.element_info.name
        except Exception:
            # 当前方法失败就换下一种，不让单个控件影响整个检测流程。
            continue

        if text:
            # 去掉前后空格，避免 " Resume " 这种文字导致匹配失败。
            return str(text).strip()

    # 两种方法都读不到文字时，返回空字符串。
    return ""


def control_type(control) -> str:
    try:
        # 返回控件类型，例如 Button、Text、Pane 等。
        return str(control.element_info.control_type)
    except Exception:
        # 读取失败时返回空字符串，后续判断会自动跳过。
        return ""


def find_visible_enabled_button(snapshot: WindowSnapshot, button_text: str):
    # casefold() 用来做更稳的大小写忽略匹配，例如 Resume 和 resume 视为一样。
    wanted = button_text.strip().casefold()

    # 遍历窗口快照中的所有控件，寻找指定文字的按钮。
    for button in snapshot.controls:
        try:
            # 只关心 Button 类型控件，避免把普通文本误认为按钮。
            if control_type(button) != "Button":
                continue
            # 按钮文字必须和目标文字完全一致，例如 Resume。
            if control_text(button).casefold() != wanted:
                continue
            # 只有按钮可见且可用时才返回，避免点击隐藏或灰色按钮。
            if button.is_visible() and button.is_enabled():
                return button
        except Exception as exc:
            # 单个控件检查失败时只记录日志，继续检查其他控件。
            log(f"检查 {button_text} 按钮时失败：{exc}")

    # 没找到目标按钮。
    return None


def has_visible_text(snapshot: WindowSnapshot, text: str) -> bool:
    # 将要查找的文字标准化，避免大小写差异影响判断。
    wanted = text.strip().casefold()

    # 遍历所有控件，检查是否存在指定可见文字。
    for item in snapshot.controls:
        try:
            # 控件文字不匹配就跳过。
            if control_text(item).casefold() != wanted:
                continue
            # 文字匹配并且可见，说明状态文字确实显示在窗口中。
            if item.is_visible():
                return True
        except Exception:
            # 个别控件读取失败时跳过。
            continue

    # 没找到指定状态文字。
    return False


def inspect_download_state(window) -> str:
    # 先读取窗口控件快照，后续所有判断都基于同一批控件。
    snapshot = get_window_snapshot_after_optional_restore(window)
    if not snapshot.read_ok:
        # 读取失败时返回特殊状态，主循环会给出权限相关提示。
        return "read_failed"

    # 判断窗口里是否出现 Downloading、Interrupted 或 Complete 状态文字。
    has_downloading = has_visible_text(snapshot, DOWNLOADING_TEXT)
    has_interrupted = has_visible_text(snapshot, INTERRUPTED_TEXT)
    has_complete = has_visible_text(snapshot, COMPLETE_TEXT)
    # 判断窗口里是否出现可点击的 Pause 或 Resume 按钮。
    pause_button = find_visible_enabled_button(snapshot, PAUSE_BUTTON_TEXT)
    resume_button = find_visible_enabled_button(snapshot, RESUME_BUTTON_TEXT)

    # 完成状态的完整特征：左侧显示 Complete，并且右上角没有 Pause 或 Resume 按钮。
    # 截图中进度条会变成绿色，但这里仍优先用文字和按钮判断，避免像素颜色识别不稳定。
    if has_complete and pause_button is None and resume_button is None:
        return "complete"

    # 中断状态的完整特征：左侧显示 Interrupted，右上角有 Resume 按钮。
    if has_interrupted and resume_button is not None:
        return "interrupted"

    # 正常下载的完整特征：左侧显示 Downloading，右上角有 Pause 按钮。
    if has_downloading and pause_button is not None:
        return "downloading"

    # 只发现 Resume 按钮但没有发现 Interrupted 文本。
    # 为避免误判，主循环不会在这种状态下自动点击。
    if resume_button is not None:
        return "resume_button_only"

    # 只发现 Pause 按钮但没有发现 Downloading 文本。
    # 这通常说明下载可能还在进行，但状态文字没被识别到。
    if pause_button is not None:
        return "pause_button_only"

    # 以上状态都不满足时，返回 unknown。
    return "unknown"


def click_resume(window, dry_run: bool = False) -> bool:
    # 点击前重新读取一次窗口控件，避免使用过期按钮对象。
    snapshot = get_window_snapshot(window)
    # 从最新窗口快照中寻找可点击的 Resume 按钮。
    button = find_visible_enabled_button(snapshot, RESUME_BUTTON_TEXT)
    if button is None:
        # 没找到 Resume 按钮，表示无法点击。
        return False

    try:
        # 获取 Resume 按钮在屏幕上的矩形位置，用于日志确认。
        rect = button.rectangle()
        log(
            "发现中断状态和可点击的 Resume 按钮"
            f"：left={rect.left}, top={rect.top}, right={rect.right}, bottom={rect.bottom}"
        )

        if not dry_run:
            # 优先用 invoke() 调用按钮本身。
            # 它比 click_input() 更不依赖鼠标位置，窗口被遮挡时也更可能成功。
            try:
                button.invoke()
                log("已通过控件 Invoke 调用 Resume，等待下载继续。")
            except Exception as invoke_exc:
                # 如果当前按钮不支持 invoke()，再退回真实鼠标点击。
                log(f"Invoke Resume 失败，改用鼠标点击：{invoke_exc}")
                # 点击前再恢复并置前窗口，减少鼠标点到其他窗口的概率。
                prepare_window_for_automation(window)
                # 恢复窗口后重新寻找按钮，避免之前的按钮对象已经失效。
                snapshot = get_window_snapshot(window)
                button = find_visible_enabled_button(snapshot, RESUME_BUTTON_TEXT)
                if button is None:
                    log("恢复窗口后仍未找到可点击的 Resume 按钮。")
                    return False
                button.click_input()
                log("已通过鼠标点击 Resume，等待下载继续。")
        else:
            # dry-run 模式只测试识别能力，不进行真实点击。
            log("dry-run 模式：未实际点击 Resume。")
        return True
    except Exception as exc:
        # 点击失败时记录原因并返回 False，主循环会继续下一轮检测。
        log(f"点击 Resume 时失败：{exc}")
        return False


def main() -> int:
    # 创建命令行参数解析器，让用户可以调整检测间隔、窗口标题规则和测试模式。
    parser = argparse.ArgumentParser(
        description="Watch Earthdata Download and click Resume when downloads are interrupted."
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=10.0,
        # 例如 --interval 3 表示每 3 秒检测一次。
        help="检测间隔，单位秒。默认 10 秒。",
    )
    parser.add_argument(
        "--title-regex",
        default=r".*Earthdata Download.*",
        # 如果以后窗口标题变化，可以通过这个参数临时指定新的匹配规则。
        help=r"Earthdata Download 窗口标题正则。默认：.*Earthdata Download.*",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        # 加上 --dry-run 后只识别和打印日志，不会真的点击 Resume。
        help="只检测不点击，用于测试。",
    )
    # 解析用户在终端里输入的参数。
    args = parser.parse_args()

    # 加载 pywinauto；Application 暂时不用，所以用 _ 接收。
    _, Desktop = load_pywinauto()
    # 使用 Windows UI Automation 后端识别现代 Windows 桌面控件。
    desktop = Desktop(backend="uia")

    # 打印启动信息，告诉用户脚本已经开始工作。
    log("开始监控 Earthdata Download。按 Ctrl+C 停止。")
    log(f"窗口标题匹配：{args.title_regex}")
    log(f"检测间隔：{args.interval} 秒")

    # 无限循环监控，直到用户按 Ctrl+C。
    while True:
        try:
            # 每一轮先查找 Earthdata Download 窗口。
            window = find_earthdata_window(desktop, args.title_regex)
            if window is None:
                # 找不到窗口时不退出，等待下一轮继续找。
                log("未找到 Earthdata Download 窗口。请确认软件已打开。")
            else:
                # 找到窗口后先打印确认信息，让用户知道脚本已经看见软件。
                log("已识别到 Earthdata Download 窗口正在打开。")
                # 温和模式：这里不主动恢复或置前窗口，避免每隔几秒打扰屏幕。
                # 只有后台读取失败，或需要鼠标点击 Resume 时，才会恢复窗口。
                # 识别当前下载状态。
                state = inspect_download_state(window)

                if state == "downloading":
                    # 正常下载：只提示，不点击任何按钮。
                    log("已识别到 Earthdata Download 正在工作：状态为 Downloading，右上角按钮为 Pause。")
                elif state == "interrupted":
                    # 下载中断：提示后自动点击 Resume。
                    log("已识别到 Earthdata Download 下载中断：状态为 Interrupted，右上角按钮为 Resume。")
                    click_resume(window, dry_run=args.dry_run)
                elif state == "complete":
                    # 下载完成：打印提示并退出循环。
                    log("已识别到 Earthdata Download 下载完成：状态为 Complete，右上角没有 Pause/Resume。程序将退出。")
                    return 0
                elif state == "resume_button_only":
                    # 只看到 Resume 但没看到 Interrupted，谨慎起见不点击。
                    log("发现 Resume 按钮，但未同时识别到 Interrupted 文本；为避免误判，本轮先不点击。")
                elif state == "pause_button_only":
                    # 只看到 Pause 但没看到 Downloading，通常表示下载可能还在继续。
                    log("发现 Pause 按钮，但未同时识别到 Downloading 文本；下载可能正在进行。")
                elif state == "read_failed":
                    # 窗口找到了但控件读不到，常见原因是权限不一致。
                    log("窗口已找到，但读取内部控件失败；请尝试以普通权限重新打开终端和 Earthdata Download。")
                else:
                    # 未识别出两种已知状态，等待下一轮。
                    log("已找到窗口，但未识别到 Downloading/Pause 或 Interrupted/Resume 组合。")

            # 每轮检测后等待指定秒数。
            time.sleep(args.interval)
        except KeyboardInterrupt:
            # 用户按 Ctrl+C 时优雅退出。
            log("已停止监控。")
            return 0
        except Exception as exc:
            # 其他异常只影响当前这一轮，记录后继续监控。
            log(f"本轮检测出错：{exc}")
            time.sleep(args.interval)


if __name__ == "__main__":
    # 只有直接运行本文件时才执行 main()。
    # raise SystemExit 可以把 main() 的返回值作为程序退出码。
    raise SystemExit(main())
