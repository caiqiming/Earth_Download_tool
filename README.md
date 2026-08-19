<img width="795" height="1031" alt="image" src="https://github.com/user-attachments/assets/012e839a-6dbd-4ed1-a75f-9458e4027297" /># Earthdata Auto Resume

这是一个 Windows 自动化小工具，用于解决 NASA Earthdata Download 下载任务因网络波动而中断的问题。
它基于 Python 和 pywinauto 读取 Earthdata Download 的 Windows 界面状态：正常下载时识别 Downloading + Pause 并持续监测；当检测到 Interrupted + Resume 时，自动触发 Resume 继续下载；识别到 Complete 后自动结束程序。
项目还提供了 requirements.txt 和 Windows 打包脚本，可将程序打包为独立 .exe，让没有 Python 环境的用户也能运行。

## 功能

- 检测 `Downloading + Pause`：仅记录下载正在进行。
- 检测 `Interrupted + Resume`：自动恢复下载。
- 检测 `Complete`：自动结束监测程序。
- 默认每 10 秒检查一次。
- 优先通过 Windows 控件调用 Resume，不依赖鼠标坐标。

## 代码说明

- earthdata_auto_resume.py（源代码）
- build_windows.bat（打包文件）
- dist\EarthdataAutoResume.exe（生成的软件）

## 使用方法

1. 在项目目录运行 build_windows.bat
2. 打包后的程序位于 dist\EarthdataAutoResume.exe
3. 双击运行 EarthdataAutoResume.exe。
4. 在 Earthdata Download 中启动下载任务。
5. 保持 Earthdata Download 正在运行；程序会在终端中输出检测状态。
6. 下载完成后，工具自动退出；也可以在终端按 `Ctrl+C` 手动停止。
7. 注意：如需修改检查间隔，例如每 20 秒检查一次：python earthdata_auto_resume.py --interval 20

## 注意事项

- 本工具仅支持 Windows。
- 若 Earthdata Download 以管理员身份运行，也请以管理员身份运行本工具。
- 使用前请确保 Earthdata Download 已打开，且有下载任务。
- 如果软件界面更新导致文字或控件名称变化，可能需要更新脚本。

## 从源码运行

需要 Python 3.9 或更高版本：

```bash
pip install -r requirements.txt
python earthdata_auto_resume.py
