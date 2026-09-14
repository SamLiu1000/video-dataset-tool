"""程序入口：python -m video_crop_tool [视频文件夹]"""
from __future__ import annotations

import os
import sys


def _auto_ui_scale() -> None:
    """小屏自动整体缩放：界面最小布局约 1500×700 逻辑px（中部控制行 1050 +
    参数面板最小约 330），有效桌面放不下时按比例下调 QT_SCALE_FACTOR，
    让首开窗口完整落在屏幕内（含任务栏），而不是把底部控件挤出屏幕。

    必须在 QApplication 创建前调用（该环境变量只在此刻读取）。Windows 的
    GetSystemMetrics 对非 DPI 感知进程返回虚拟化后的有效分辨率，乘 96 再除
    以系统 DPI 可同时兼容感知/不感知两种进程形态。
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes
        user32 = ctypes.windll.user32
        dpi = user32.GetDpiForSystem() if hasattr(user32, "GetDpiForSystem") else 96
        vw = user32.GetSystemMetrics(0) * 96 / max(96, dpi)
        vh = user32.GetSystemMetrics(1) * 96 / max(96, dpi)
        f = min(1.0, vw / 1500, vh / 700)
        if f < 0.999:
            os.environ["QT_SCALE_FACTOR"] = f"{max(0.75, f):.3f}"
    except Exception:
        pass


def main() -> int:
    # 自包含：无论绿色版还是开发模式，都把内置的 ffmpeg / libmpv 目录加进 PATH，
    # 使 python-mpv 与 subprocess/shutil.which 不依赖系统环境。
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", "")
        if meipass:
            paths = [os.path.join(meipass, "bin"), meipass]
        else:
            paths = []
    else:
        pkg_dir = os.path.dirname(os.path.abspath(__file__))   # .../video_crop_tool
        proj_dir = os.path.dirname(pkg_dir)                    # 项目根
        paths = [os.path.join(proj_dir, "ffmpeg"), os.path.join(proj_dir, "libmpv")]
    if paths:
        os.environ["PATH"] = os.pathsep.join(paths) + os.pathsep + os.environ.get("PATH", "")

    # 必须先于 QApplication 创建设置高分屏适配
    import tempfile
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QApplication

    from .main_window import MainWindow
    from . import style

    _auto_ui_scale()
    app = QApplication(sys.argv)
    app.setFont(QFont("Microsoft YaHei UI", 10))

    # 勾选/箭头图标需在 QApplication 之后生成（QPixmap 依赖 GUI 实例），
    # QSS 用 url() 引用；路径必须用正斜杠，Windows 反斜杠会被 QSS 当转义
    tmp = tempfile.gettempdir().replace("\\", "/")
    icon_path = os.path.join(tmp, "vct_check.png").replace("\\", "/")
    up_path = os.path.join(tmp, "vct_spin_up.png").replace("\\", "/")
    down_path = os.path.join(tmp, "vct_spin_down.png").replace("\\", "/")
    style._write_check_icon(icon_path)
    style._write_chevron_icon(up_path, up=True)
    style._write_chevron_icon(down_path, up=False)
    app.setStyleSheet(style.build_qss(icon_path, up_path, down_path))

    win = MainWindow()
    win.show()

    # 命令行参数：可附带一个视频文件夹
    if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]):
        win.add_files_from_dir(os.path.abspath(sys.argv[1]))

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
