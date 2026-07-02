from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path


APP_NAME = "DSTServerManager"


def app_data_dir() -> Path:
    base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    path = base / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


CONFIG_PATH = app_data_dir() / "config.json"


@dataclass(slots=True)
class AppConfig:
    server_dir: str
    cluster_root: str
    cluster_name: str
    caves_enabled: bool = True
    caves_delay_seconds: int = 8
    backup_dir: str = ""

    @property
    def server_exe(self) -> Path:
        return (
            Path(self.server_dir)
            / "bin64"
            / "dontstarve_dedicated_server_nullrenderer_x64.exe"
        )

    @property
    def ugc_dir(self) -> Path:
        return Path(self.server_dir) / "ugc_mods"

    @property
    def cluster_dir(self) -> Path:
        return Path(self.cluster_root) / self.cluster_name

    @property
    def resolved_backup_dir(self) -> Path:
        if self.backup_dir.strip():
            return Path(self.backup_dir)
        return Path.home() / "Documents" / APP_NAME / "Backups"

    def log_path(self, shard: str) -> Path:
        return self.cluster_dir / shard / "server_log.txt"


def config_exists() -> bool:
    return CONFIG_PATH.exists()


def load_config() -> AppConfig:
    raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return AppConfig(
        server_dir=str(raw["server_dir"]),
        cluster_root=str(raw["cluster_root"]),
        cluster_name=str(raw["cluster_name"]),
        caves_enabled=bool(raw.get("caves_enabled", True)),
        caves_delay_seconds=int(raw.get("caves_delay_seconds", 8)),
        backup_dir=str(raw.get("backup_dir", "")),
    )


def save_config(config: AppConfig) -> None:
    CONFIG_PATH.write_text(
        json.dumps(asdict(config), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
