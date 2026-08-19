# Earthdata Auto Resume

一个 Windows 小工具：监测 Earthdata Download 的下载状态；当下载显示 `Interrupted` 且出现 `Resume` 按钮时，自动点击 `Resume` 继续下载。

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

1. 安装并打开 Earthdata Download。
2. 在 Earthdata Download 中启动下载任务。
3. 下载 [EarthdataAutoResume.exe](../../releases)。
4. 双击运行 `EarthdataAutoResume.exe`。
5. 保持 Earthdata Download 正在运行；程序会在终端中输出检测状态。
6. 下载完成后，工具自动退出；也可以在终端按 `Ctrl+C` 手动停止。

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
