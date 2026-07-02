from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QCloseEvent, QDesktopServices
from PySide6.QtWidgets import (
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from dsm.backup_manager import BackupManager
from dsm.config import AppConfig, load_config
from dsm.log_reader import find_recent_errors, tail_text
from dsm.server_manager import ServerManager
from dsm.setup_dialog import SetupDialog


STYLE = """
QMainWindow, QWidget {
    background: #15181d;
    color: #e8edf2;
    font-family: "Microsoft YaHei UI";
    font-size: 14px;
}
QListWidget {
    background: #101318;
    border: none;
    padding: 10px;
}
QListWidget::item {
    padding: 12px 10px;
    border-radius: 7px;
    margin: 2px 0;
}
QListWidget::item:selected {
    background: #2b78d0;
    color: white;
}
QGroupBox {
    border: 1px solid #303640;
    border-radius: 10px;
    margin-top: 12px;
    padding: 16px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}
QPushButton {
    background: #2b78d0;
    color: white;
    border: none;
    border-radius: 7px;
    padding: 10px 16px;
}
QPushButton:hover {
    background: #3b89df;
}
QPushButton#dangerButton {
    background: #c94f4f;
}
QPlainTextEdit {
    background: #0f1217;
    color: #dfe7ef;
    border: 1px solid #303640;
    border-radius: 7px;
    font-family: Consolas;
    font-size: 12px;
}
QLabel#pageTitle {
    font-size: 26px;
    font-weight: 700;
}
QLabel#cardValue {
    font-size: 23px;
    font-weight: 700;
}
QLabel#online {
    color: #55cf8a;
    font-size: 23px;
    font-weight: 700;
}
QLabel#offline {
    color: #e06b6b;
    font-size: 23px;
    font-weight: 700;
}
"""


class StatusCard(QGroupBox):
    def __init__(self, title: str) -> None:
        super().__init__(title)
        layout = QVBoxLayout(self)
        self.value = QLabel("--")
        self.value.setObjectName("cardValue")
        layout.addWidget(self.value)

    def set_value(self, text: str, online: bool | None = None) -> None:
        self.value.setText(text)

        if online is True:
            object_name = "online"
        elif online is False:
            object_name = "offline"
        else:
            object_name = "cardValue"

        self.value.setObjectName(object_name)
        self.value.style().unpolish(self.value)
        self.value.style().polish(self.value)


class MainWindow(QMainWindow):
    def __init__(self, config: AppConfig) -> None:
        super().__init__()

        self.config = config
        self.manager = ServerManager(config)
        self.backups = BackupManager(config)

        self.setWindowTitle("DST 服务器管理器 v0.3 通用版")
        self.resize(1240, 800)
        self.setStyleSheet(STYLE)

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        self.setCentralWidget(central)

        self.navigation = QListWidget()
        self.navigation.setFixedWidth(190)
        self.navigation.addItems(
            ["仪表盘", "实时日志", "备份管理", "设置"]
        )
        self.navigation.currentRowChanged.connect(self.change_page)

        self.pages = QStackedWidget()
        root.addWidget(self.navigation)
        root.addWidget(self.pages, 1)

        self.dashboard_page = self.build_dashboard_page()
        self.logs_page = self.build_logs_page()
        self.backup_page = self.build_backup_page()
        self.settings_page = self.build_settings_page()

        self.pages.addWidget(self.dashboard_page)
        self.pages.addWidget(self.logs_page)
        self.pages.addWidget(self.backup_page)
        self.pages.addWidget(self.settings_page)

        self.navigation.setCurrentRow(0)

        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.refresh_status)
        self.status_timer.start(2000)

        self.log_timer = QTimer(self)
        self.log_timer.timeout.connect(self.refresh_logs)
        self.log_timer.start(3000)

        self.refresh_status()
        self.refresh_logs()
        self.refresh_backups()

    def page_layout(self, title_text: str) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 18, 20, 18)

        title = QLabel(title_text)
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        return page, layout

    def build_dashboard_page(self) -> QWidget:
        page, root = self.page_layout("DST 服务器管理中心")

        subtitle = QLabel(
            f"当前 Cluster：{self.config.cluster_name}"
        )
        subtitle.setStyleSheet("color: #9aa5b1;")
        root.addWidget(subtitle)

        cards = QGridLayout()

        self.master_card = StatusCard("Master")
        self.caves_card = StatusCard("Caves")
        self.cpu_card = StatusCard("服务器 CPU")
        self.memory_card = StatusCard("服务器内存")
        self.uptime_card = StatusCard("运行时间")
        self.process_card = StatusCard("进程数量")

        cards.addWidget(self.master_card, 0, 0)
        cards.addWidget(self.caves_card, 0, 1)
        cards.addWidget(self.cpu_card, 0, 2)
        cards.addWidget(self.memory_card, 1, 0)
        cards.addWidget(self.uptime_card, 1, 1)
        cards.addWidget(self.process_card, 1, 2)

        root.addLayout(cards)

        action_group = QGroupBox("快捷操作")
        actions = QHBoxLayout(action_group)

        start_button = QPushButton("启动服务器")
        start_button.clicked.connect(self.start_server)

        stop_button = QPushButton("停止服务器")
        stop_button.setObjectName("dangerButton")
        stop_button.clicked.connect(self.stop_server)

        restart_button = QPushButton("重启服务器")
        restart_button.clicked.connect(self.restart_server)

        backup_button = QPushButton("立即备份")
        backup_button.clicked.connect(self.create_backup)

        open_cluster_button = QPushButton("打开世界目录")
        open_cluster_button.clicked.connect(self.open_cluster_folder)

        for button in (
            start_button,
            stop_button,
            restart_button,
            backup_button,
            open_cluster_button,
        ):
            actions.addWidget(button)

        root.addWidget(action_group)

        self.notice = QLabel("准备就绪")
        self.notice.setStyleSheet("color: #9aa5b1; padding: 8px;")
        root.addWidget(self.notice)
        root.addStretch()

        return page

    def build_logs_page(self) -> QWidget:
        page, root = self.page_layout("实时日志")

        splitter = QSplitter()

        master_group = QGroupBox("Master")
        master_layout = QVBoxLayout(master_group)
        self.master_log = QPlainTextEdit()
        self.master_log.setReadOnly(True)
        master_layout.addWidget(self.master_log)

        caves_group = QGroupBox("Caves")
        caves_layout = QVBoxLayout(caves_group)
        self.caves_log = QPlainTextEdit()
        self.caves_log.setReadOnly(True)
        caves_layout.addWidget(self.caves_log)

        splitter.addWidget(master_group)
        splitter.addWidget(caves_group)

        root.addWidget(splitter, 1)

        error_group = QGroupBox("最近错误摘要")
        error_layout = QVBoxLayout(error_group)
        self.error_log = QPlainTextEdit()
        self.error_log.setReadOnly(True)
        self.error_log.setMaximumHeight(170)
        error_layout.addWidget(self.error_log)

        root.addWidget(error_group)

        return page

    def build_backup_page(self) -> QWidget:
        page, root = self.page_layout("备份管理")

        button_row = QHBoxLayout()

        create_button = QPushButton("创建备份")
        create_button.clicked.connect(self.create_backup)

        open_button = QPushButton("打开备份目录")
        open_button.clicked.connect(self.open_backup_folder)

        refresh_button = QPushButton("刷新列表")
        refresh_button.clicked.connect(self.refresh_backups)

        button_row.addWidget(create_button)
        button_row.addWidget(open_button)
        button_row.addWidget(refresh_button)
        button_row.addStretch()

        root.addLayout(button_row)

        self.backup_list = QListWidget()
        root.addWidget(self.backup_list, 1)

        tip = QLabel(
            "当前版本先提供安全备份。恢复存档将在后续版本加入。"
        )
        tip.setStyleSheet("color: #9aa5b1;")
        root.addWidget(tip)

        return page

    def build_settings_page(self) -> QWidget:
        page, root = self.page_layout("设置")

        summary = QLabel(
            "通用版不会写死用户名、安装盘或 Cluster。"
            "点击下面按钮重新运行配置向导。"
        )
        summary.setWordWrap(True)
        root.addWidget(summary)

        info_group = QGroupBox("当前配置")
        info_layout = QVBoxLayout(info_group)

        self.settings_info = QLabel()
        self.settings_info.setTextInteractionFlags(
            self.settings_info.textInteractionFlags()
            | Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.settings_info.setWordWrap(True)
        info_layout.addWidget(self.settings_info)

        root.addWidget(info_group)

        reconfigure_button = QPushButton("重新配置")
        reconfigure_button.clicked.connect(self.reconfigure)
        root.addWidget(reconfigure_button)
        root.addStretch()

        self.refresh_settings_info()

        return page

    def change_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)

    def start_server(self) -> None:
        problems = self.manager.validate_paths()
        if problems:
            QMessageBox.critical(
                self,
                "无法启动",
                "\n".join(problems),
            )
            return

        try:
            self.manager.start_shard("Master")
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Master 启动失败",
                str(exc),
            )
            return

        if self.config.caves_enabled:
            self.notice.setText(
                f"Master 已启动，{self.config.caves_delay_seconds} 秒后启动 Caves"
            )
            QTimer.singleShot(
                self.config.caves_delay_seconds * 1000,
                self.start_caves_after_delay,
            )
        else:
            self.notice.setText("Master 启动命令已发送")

    def start_caves_after_delay(self) -> None:
        try:
            self.manager.start_shard("Caves")
            self.notice.setText("Master 与 Caves 启动命令已发送")
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Caves 启动失败",
                str(exc),
            )

    def stop_server(self) -> None:
        answer = QMessageBox.warning(
            self,
            "确认停止",
            "当前版本会结束 Master 和 Caves 进程。\n"
            "建议先在游戏中保存，并创建备份。\n\n"
            "确定继续吗？",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        count = self.manager.stop_all()
        self.notice.setText(f"已结束 {count} 个服务器进程")
        QTimer.singleShot(1200, self.refresh_status)

    def restart_server(self) -> None:
        answer = QMessageBox.question(
            self,
            "确认重启",
            "将先结束当前服务器进程，再重新启动。\n"
            "建议先保存并备份。\n\n"
            "确定继续吗？",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.manager.stop_all()
        QTimer.singleShot(2500, self.start_server)

    def refresh_status(self) -> None:
        status = self.manager.status()

        self.master_card.set_value(
            "在线" if status.master_running else "离线",
            status.master_running,
        )

        if self.config.caves_enabled:
            self.caves_card.set_value(
                "在线" if status.caves_running else "离线",
                status.caves_running,
            )
        else:
            self.caves_card.set_value("未启用")

        self.cpu_card.set_value(f"{status.cpu_percent:.1f}%")
        self.memory_card.set_value(f"{status.memory_mb:.0f} MB")
        self.uptime_card.set_value(status.uptime_text)
        self.process_card.set_value(str(status.process_count))

    def refresh_logs(self) -> None:
        self.master_log.setPlainText(
            tail_text(self.config.log_path("Master"))
        )

        if self.config.caves_enabled:
            self.caves_log.setPlainText(
                tail_text(self.config.log_path("Caves"))
            )
        else:
            self.caves_log.setPlainText("当前配置未启用洞穴。")

        errors: list[str] = []
        errors.extend(find_recent_errors(self.config.log_path("Master")))

        if self.config.caves_enabled:
            errors.extend(find_recent_errors(self.config.log_path("Caves")))

        if errors:
            self.error_log.setPlainText("\n".join(errors[-100:]))
        else:
            self.error_log.setPlainText("暂未检测到明显错误。")

        for widget in (
            self.master_log,
            self.caves_log,
            self.error_log,
        ):
            widget.verticalScrollBar().setValue(
                widget.verticalScrollBar().maximum()
            )

    def create_backup(self) -> None:
        running = self.manager.status()

        if running.master_running or running.caves_running:
            answer = QMessageBox.question(
                self,
                "服务器正在运行",
                "为了获得更可靠的备份，建议先在游戏中保存。\n"
                "仍然立即备份吗？",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

        try:
            archive = self.backups.create_backup()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "备份失败",
                str(exc),
            )
            return

        self.notice.setText(f"备份完成：{archive.name}")
        self.refresh_backups()

        QMessageBox.information(
            self,
            "备份完成",
            f"备份已保存到：\n{archive}",
        )

    def refresh_backups(self) -> None:
        self.backup_list.clear()

        for backup in self.backups.list_backups():
            size_mb = backup.stat().st_size / 1024 / 1024
            self.backup_list.addItem(
                f"{backup.name}    {size_mb:.1f} MB"
            )

        if self.backup_list.count() == 0:
            self.backup_list.addItem("暂无备份")

    def open_cluster_folder(self) -> None:
        self.open_folder(self.config.cluster_dir)

    def open_backup_folder(self) -> None:
        target = (
            self.config.resolved_backup_dir
            / self.config.cluster_name
        )
        target.mkdir(parents=True, exist_ok=True)
        self.open_folder(target)

    def open_folder(self, path: Path) -> None:
        if not path.exists():
            QMessageBox.warning(
                self,
                "目录不存在",
                str(path),
            )
            return

        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def reconfigure(self) -> None:
        setup = SetupDialog(self.config)

        if setup.exec() != SetupDialog.DialogCode.Accepted:
            return

        self.config = load_config()
        self.manager.update_config(self.config)
        self.backups.update_config(self.config)

        self.refresh_settings_info()
        self.refresh_status()
        self.refresh_logs()
        self.refresh_backups()

        QMessageBox.information(
            self,
            "配置已更新",
            "新的服务器配置已经生效。",
        )

    def refresh_settings_info(self) -> None:
        self.settings_info.setText(
            f"DST 服务器目录：{self.config.server_dir}\n\n"
            f"世界根目录：{self.config.cluster_root}\n\n"
            f"Cluster：{self.config.cluster_name}\n\n"
            f"洞穴：{'启用' if self.config.caves_enabled else '未启用'}\n\n"
            f"备份目录：{self.config.resolved_backup_dir}"
        )

    def closeEvent(self, event: QCloseEvent) -> None:
        status = self.manager.status()

        if status.master_running or status.caves_running:
            answer = QMessageBox.question(
                self,
                "服务器仍在运行",
                "关闭管理器不会停止 DST 服务器。\n"
                "仍然关闭管理器吗？",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )

            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return

        event.accept()
