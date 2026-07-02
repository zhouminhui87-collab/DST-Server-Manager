from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

import psutil

from dsm.config import AppConfig


PROCESS_NAME = "dontstarve_dedicated_server_nullrenderer_x64.exe"


@dataclass(slots=True)
class ServerStatus:
    master_running: bool
    caves_running: bool
    cpu_percent: float
    memory_mb: float
    process_count: int
    uptime_text: str


class ServerManager:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def update_config(self, config: AppConfig) -> None:
        self.config = config

    def validate_paths(self) -> list[str]:
        problems: list[str] = []

        if not self.config.server_exe.exists():
            problems.append(f"找不到服务器程序：{self.config.server_exe}")

        if not self.config.cluster_dir.exists():
            problems.append(f"找不到 Cluster：{self.config.cluster_dir}")

        if not (self.config.cluster_dir / "Master").exists():
            problems.append("Cluster 中缺少 Master 文件夹")

        if self.config.caves_enabled and not (
            self.config.cluster_dir / "Caves"
        ).exists():
            problems.append("已启用洞穴，但 Cluster 中缺少 Caves 文件夹")

        return problems

    def start_shard(self, shard: str) -> None:
        if shard not in {"Master", "Caves"}:
            raise ValueError(f"不支持的分片：{shard}")

        if self.is_shard_running(shard):
            return

        if not self.config.server_exe.exists():
            raise FileNotFoundError(self.config.server_exe)

        self.config.ugc_dir.mkdir(parents=True, exist_ok=True)

        args = [
            str(self.config.server_exe),
            "-console",
            "-cluster",
            self.config.cluster_name,
            "-shard",
            shard,
            "-skip_update_server_mods",
            "-ugc_directory",
            str(self.config.ugc_dir),
        ]

        flags = subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP

        subprocess.Popen(
            args,
            cwd=str(self.config.server_exe.parent),
            creationflags=flags,
        )

    def stop_all(self) -> int:
        stopped = 0

        for process in list(self._matching_processes()):
            try:
                process.terminate()
                process.wait(timeout=8)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
            except psutil.TimeoutExpired:
                try:
                    process.kill()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            stopped += 1

        return stopped

    def is_shard_running(self, shard: str) -> bool:
        return any(True for _ in self._matching_processes(shard))

    def status(self) -> ServerStatus:
        master_running = False
        caves_running = False
        cpu_percent = 0.0
        memory_mb = 0.0
        processes = list(self._matching_processes())
        earliest_create_time: float | None = None

        for process in processes:
            try:
                command = " ".join(process.cmdline())

                if re.search(r"(?i)-shard\s+Master(?:\s|$)", command):
                    master_running = True

                if re.search(r"(?i)-shard\s+Caves(?:\s|$)", command):
                    caves_running = True

                cpu_percent += process.cpu_percent(interval=None)
                memory_mb += process.memory_info().rss / 1024 / 1024

                create_time = process.create_time()
                if earliest_create_time is None or create_time < earliest_create_time:
                    earliest_create_time = create_time

            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        uptime_text = "--"
        if earliest_create_time is not None:
            seconds = max(
                0,
                int(datetime.now().timestamp() - earliest_create_time),
            )
            hours, remainder = divmod(seconds, 3600)
            minutes, _ = divmod(remainder, 60)
            uptime_text = f"{hours}小时 {minutes}分钟"

        return ServerStatus(
            master_running=master_running,
            caves_running=caves_running,
            cpu_percent=cpu_percent,
            memory_mb=memory_mb,
            process_count=len(processes),
            uptime_text=uptime_text,
        )

    def _matching_processes(
        self,
        shard: str | None = None,
    ) -> Iterable[psutil.Process]:
        cluster_pattern = re.compile(
            rf"(?i)-cluster\s+[\"']?{re.escape(self.config.cluster_name)}[\"']?(?:\s|$)"
        )
        shard_pattern = (
            re.compile(
                rf"(?i)-shard\s+[\"']?{re.escape(shard)}[\"']?(?:\s|$)"
            )
            if shard
            else None
        )

        for process in psutil.process_iter(["name", "cmdline"]):
            try:
                if (process.info["name"] or "").lower() != PROCESS_NAME:
                    continue

                command = " ".join(process.info["cmdline"] or [])

                if not cluster_pattern.search(command):
                    continue

                if shard_pattern and not shard_pattern.search(command):
                    continue

                yield process

            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
