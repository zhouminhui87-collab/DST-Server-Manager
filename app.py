from __future__ import annotations

import sys
import traceback
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from dsm.config import app_data_dir, config_exists, load_config
from dsm.main_window import MainWindow
from dsm.setup_dialog import SetupDialog


def install_exception_hook() -> None:
    def handle_exception(exc_type, exc_value, exc_traceback) -> None:
        error_text = "".join(
            traceback.format_exception(exc_type, exc_value, exc_traceback)
        )

        log_dir = app_data_dir()
        log_path = log_dir / "startup_error.log"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(f"\n[{timestamp}]\n{error_text}\n")

        QMessageBox.critical(
            None,
            "DST 服务器管理器启动失败",
            "程序启动时发生错误。\n\n"
            f"错误日志已保存到：\n{log_path}\n\n"
            f"错误摘要：\n{exc_value}",
        )

    sys.excepthook = handle_exception


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("DST Server Manager")
    app.setOrganizationName("zhouminhui87-collab")
    install_exception_hook()

    if not config_exists():
        setup = SetupDialog()
        if setup.exec() != SetupDialog.DialogCode.Accepted:
            return 0

    window = MainWindow(load_config())
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
