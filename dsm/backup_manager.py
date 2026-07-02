from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from dsm.config import AppConfig


class BackupManager:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def update_config(self, config: AppConfig) -> None:
        self.config = config

    def create_backup(self) -> Path:
        cluster_dir = self.config.cluster_dir
        if not cluster_dir.exists():
            raise FileNotFoundError(cluster_dir)

        target_root = self.config.resolved_backup_dir / self.config.cluster_name
        target_root.mkdir(parents=True, exist_ok=True)

        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        archive_base = target_root / f"{self.config.cluster_name}_{stamp}"

        archive_path = shutil.make_archive(
            base_name=str(archive_base),
            format="zip",
            root_dir=str(cluster_dir.parent),
            base_dir=cluster_dir.name,
        )
        return Path(archive_path)

    def list_backups(self) -> list[Path]:
        target_root = self.config.resolved_backup_dir / self.config.cluster_name
        if not target_root.exists():
            return []

        return sorted(
            target_root.glob("*.zip"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
