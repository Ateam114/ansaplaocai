import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

RUNTIME_CONFIGS = {
    "FACEBOOK_CONFIG_JSON": "facebook_config.json",
    "TELEGRAM_CONFIG_JSON": "telegram_config.json",
    "YOUTUBE_CLIENT_SECRET_JSON": "client_secret.json",
    "YOUTUBE_TOKEN_JSON": "token.json",
}


def prepare_runtime_config(base_dir: Path = BASE_DIR) -> None:
    configs = {}
    for env_name, filename in RUNTIME_CONFIGS.items():
        raw_value = os.environ.get(env_name)
        if not raw_value:
            raise RuntimeError(f"Required environment variable is missing: {env_name}")
        try:
            value = json.loads(raw_value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{env_name} must contain valid JSON") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{env_name} must contain a JSON object")
        configs[filename] = value

    base_dir.mkdir(parents=True, exist_ok=True)
    for filename, value in configs.items():
        config_path = base_dir / filename
        config_path.write_text(
            json.dumps(value, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        try:
            config_path.chmod(0o600)
        except OSError:
            pass


if __name__ == "__main__":
    prepare_runtime_config()
