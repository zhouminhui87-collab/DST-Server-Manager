from __future__ import annotations

import os
from pathlib import Path


SERVER_EXE_NAME = "dontstarve_dedicated_server_nullrenderer_x64.exe"


def _existing_unique(paths: list[Path]) -> list[Path]:
    result: list[Path] = []
    seen: set[str] = set()

    for path in paths:
        try:
            resolved = str(path.resolve()).lower()
        except OSError:
            resolved = str(path).lower()

        if resolved in seen or not path.exists():
            continue

        seen.add(resolved)
        result.append(path)

    return result


def discover_server_dirs() -> list[Path]:
    candidates: list[Path] = [
        Path(r"C:\DSTServer"),
        Path(r"C:\dstserver"),
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"))
        / "Steam"
        / "steamapps"
        / "common"
        / "Don't Starve Together Dedicated Server",
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
        / "Steam"
        / "steamapps"
        / "common"
        / "Don't Starve Together Dedicated Server",
    ]

    for drive_letter in ("C", "D", "E", "F"):
        drive = Path(f"{drive_letter}:\\")
        candidates.extend(
            [
                drive
                / "SteamLibrary"
                / "steamapps"
                / "common"
                / "Don't Starve Together Dedicated Server",
                drive
                / "Steam"
                / "steamapps"
                / "common"
                / "Don't Starve Together Dedicated Server",
            ]
        )

    valid: list[Path] = []
    for candidate in _existing_unique(candidates):
        exe = candidate / "bin64" / SERVER_EXE_NAME
        if exe.exists():
            valid.append(candidate)

    return valid


def discover_cluster_roots() -> list[Path]:
    home = Path.home()
    candidates = [
        home / "Documents" / "Klei" / "DoNotStarveTogether",
        home / "文档" / "Klei" / "DoNotStarveTogether",
        home / "OneDrive" / "Documents" / "Klei" / "DoNotStarveTogether",
        home / "OneDrive" / "文档" / "Klei" / "DoNotStarveTogether",
    ]
    return _existing_unique(candidates)


def discover_clusters(cluster_root: Path) -> list[str]:
    if not cluster_root.exists():
        return []

    clusters: list[str] = []
    for child in cluster_root.iterdir():
        if not child.is_dir():
            continue
        if (child / "cluster.ini").exists() and (child / "Master").exists():
            clusters.append(child.name)

    return sorted(clusters, key=str.lower)
