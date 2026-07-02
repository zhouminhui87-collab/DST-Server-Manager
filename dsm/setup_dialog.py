from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from dsm.config import AppConfig, save_config
from dsm.discovery import (
    discover_cluster_roots,
    discover_clusters,
    discover_server_dirs,
)


class SetupDialog(QDialog):
    def __init__(self, initial: AppConfig | None = None) -> None:
        super().__init__()

        self.setWindowTitle("DST 服务器管理器 - 首次配置")
        self.resize(760, 420)

        root = QVBoxLayout(self)

        title = QLabel("首次配置")
        title.setStyleSheet("font-size: 24px; font-weight: 700;")
        root.addWidget(title)

        description = QLabel(
            "选择 DST 专用服务器目录和 Cluster。"
            "设置会保存在当前 Windows 用户的 AppData 中。"
        )
        description.setWordWrap(True)
        root.addWidget(description)

        form = QFormLayout()

        self.server_combo = QComboBox()
        self.server_combo.setEditable(True)
        server_row = QHBoxLayout()
        server_row.addWidget(self.server_combo)
        server_browse = QPushButton("浏览")
        server_browse.clicked.connect(self.browse_server)
        server_row.addWidget(server_browse)
        server_scan = QPushButton("自动检测")
        server_scan.clicked.connect(self.scan_server_dirs)
        server_row.addWidget(server_scan)
        form.addRow("DST 服务器目录", server_row)

        self.cluster_root_combo = QComboBox()
        self.cluster_root_combo.setEditable(True)
        self.cluster_root_combo.currentTextChanged.connect(
            self.refresh_clusters
        )
        cluster_root_row = QHBoxLayout()
        cluster_root_row.addWidget(self.cluster_root_combo)
        root_browse = QPushButton("浏览")
        root_browse.clicked.connect(self.browse_cluster_root)
        cluster_root_row.addWidget(root_browse)
        root_scan = QPushButton("自动检测")
        root_scan.clicked.connect(self.scan_cluster_roots)
        cluster_root_row.addWidget(root_scan)
        form.addRow("世界根目录", cluster_root_row)

        self.cluster_combo = QComboBox()
        self.cluster_combo.setEditable(True)
        form.addRow("Cluster", self.cluster_combo)

        self.caves_checkbox = QCheckBox("启用洞穴")
        self.caves_checkbox.setChecked(True)
        form.addRow("洞穴", self.caves_checkbox)

        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(1, 60)
        self.delay_spin.setValue(8)
        self.delay_spin.setSuffix(" 秒")
        form.addRow("洞穴启动延迟", self.delay_spin)

        self.backup_combo = QComboBox()
        self.backup_combo.setEditable(True)
        backup_row = QHBoxLayout()
        backup_row.addWidget(self.backup_combo)
        backup_browse = QPushButton("浏览")
        backup_browse.clicked.connect(self.browse_backup)
        backup_row.addWidget(backup_browse)
        form.addRow("备份目录", backup_row)

        root.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(
            QDialogButtonBox.StandardButton.Save
        ).setText("保存并进入")
        buttons.button(
            QDialogButtonBox.StandardButton.Cancel
        ).setText("取消")
        buttons.accepted.connect(self.save_and_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self.scan_server_dirs()
        self.scan_cluster_roots()

        if initial is not None:
            self.server_combo.setCurrentText(initial.server_dir)
            self.cluster_root_combo.setCurrentText(initial.cluster_root)
            self.refresh_clusters(initial.cluster_root)
            self.cluster_combo.setCurrentText(initial.cluster_name)
            self.caves_checkbox.setChecked(initial.caves_enabled)
            self.delay_spin.setValue(initial.caves_delay_seconds)
            self.backup_combo.setCurrentText(initial.backup_dir)

    def scan_server_dirs(self) -> None:
        current = self.server_combo.currentText()
        self.server_combo.clear()
        for path in discover_server_dirs():
            self.server_combo.addItem(str(path))
        if current:
            self.server_combo.setCurrentText(current)

    def scan_cluster_roots(self) -> None:
        current = self.cluster_root_combo.currentText()
        self.cluster_root_combo.clear()
        for path in discover_cluster_roots():
            self.cluster_root_combo.addItem(str(path))
        if current:
            self.cluster_root_combo.setCurrentText(current)
        self.refresh_clusters(self.cluster_root_combo.currentText())

    def refresh_clusters(self, root_text: str) -> None:
        current = self.cluster_combo.currentText()
        self.cluster_combo.clear()

        root_path = Path(root_text.strip())
        for cluster in discover_clusters(root_path):
            self.cluster_combo.addItem(cluster)

        if current:
            self.cluster_combo.setCurrentText(current)

    def browse_server(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self,
            "选择 DST Dedicated Server 安装目录",
            self.server_combo.currentText(),
        )
        if selected:
            self.server_combo.setCurrentText(selected)

    def browse_cluster_root(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self,
            "选择 Klei\\DoNotStarveTogether 世界根目录",
            self.cluster_root_combo.currentText(),
        )
        if selected:
            self.cluster_root_combo.setCurrentText(selected)
            self.refresh_clusters(selected)

    def browse_backup(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self,
            "选择备份保存目录",
            self.backup_combo.currentText(),
        )
        if selected:
            self.backup_combo.setCurrentText(selected)

    def build_config(self) -> AppConfig:
        return AppConfig(
            server_dir=self.server_combo.currentText().strip(),
            cluster_root=self.cluster_root_combo.currentText().strip(),
            cluster_name=self.cluster_combo.currentText().strip(),
            caves_enabled=self.caves_checkbox.isChecked(),
            caves_delay_seconds=self.delay_spin.value(),
            backup_dir=self.backup_combo.currentText().strip(),
        )

    def save_and_accept(self) -> None:
        config = self.build_config()
        problems: list[str] = []

        if not config.server_exe.exists():
            problems.append(f"找不到服务器程序：\n{config.server_exe}")

        if not config.cluster_dir.exists():
            problems.append(f"找不到 Cluster：\n{config.cluster_dir}")

        if not config.cluster_name:
            problems.append("Cluster 名称不能为空")

        if problems:
            QMessageBox.warning(
                self,
                "配置有误",
                "\n\n".join(problems),
            )
            return

        save_config(config)
        self.accept()
