"""Đọc cấu hình dự án từ config/project.config.json và biến môi trường (.env)."""
import json
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT_DIR / "config"


def load_env(env_path: Path | None = None) -> None:
    """Nạp file .env (nếu có) mà không ghi đè biến môi trường đã tồn tại (ưu tiên GitHub Secrets)."""
    target = env_path or (ROOT_DIR / ".env")
    if not target.exists():
        return
    for raw in target.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def load_project_config() -> dict:
    """Đọc project.config.json; nếu chưa tạo thì fallback sang project.config.example.json."""
    cfg_path = CONFIG_DIR / "project.config.json"
    if not cfg_path.exists():
        cfg_path = CONFIG_DIR / "project.config.example.json"
    return json.loads(cfg_path.read_text(encoding="utf-8"))
