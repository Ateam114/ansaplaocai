import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TELEGRAM_CONFIG_FILE = BASE_DIR / "telegram_config.json"
STATE_FILE = BASE_DIR / "telegram_bot_state.json"
LONG_POLL_SECONDS = 30


def load_config() -> tuple[str, str]:
    with TELEGRAM_CONFIG_FILE.open("r", encoding="utf-8") as f:
        config = json.load(f)
    token = config.get("bot_token", "").strip()
    chat_id = str(config.get("chat_id", "")).strip()
    if not token or not chat_id:
        raise ValueError("Telegram config must include bot_token and chat_id")
    return token, chat_id


def load_offset() -> int:
    if not STATE_FILE.exists():
        return 0
    with STATE_FILE.open("r", encoding="utf-8") as f:
        return int(json.load(f).get("offset", 0))


def save_offset(offset: int) -> None:
    STATE_FILE.write_text(
        json.dumps({"offset": offset}), encoding="utf-8"
    )
    try:
        STATE_FILE.chmod(0o600)
    except OSError:
        pass


def telegram_request(token: str, method: str, data: dict) -> dict:
    url = f"https://api.telegram.org/bot{token}/{method}"
    body = urllib.parse.urlencode(data).encode("utf-8")
    request = urllib.request.Request(url, data=body, method="POST")
    with urllib.request.urlopen(request, timeout=LONG_POLL_SECONDS + 10) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not result.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {result.get('description', 'unknown error')}")
    return result


def send_message(token: str, chat_id: str, text: str) -> None:
    telegram_request(token, "sendMessage", {"chat_id": chat_id, "text": text})


def handle_update(token: str, authorized_chat_id: str, update: dict) -> None:
    message = update.get("message", {})
    chat_id = str(message.get("chat", {}).get("id", ""))
    if chat_id != authorized_chat_id:
        return

    text = message.get("text", "").strip()
    command = text.split(maxsplit=1)[0].split("@", maxsplit=1)[0].lower() if text else ""
    if command in ("/start", "/help"):
        send_message(
            token,
            authorized_chat_id,
            "Bot đang hoạt động.\nGửi /baocao để nhận báo cáo Facebook và YouTube.",
        )
    elif command in ("/baocao", "/thongke"):
        from thong_ke_kenh import main as send_channel_report

        send_channel_report()
    elif command.startswith("/"):
        send_message(
            token,
            authorized_chat_id,
            "Lệnh chưa hỗ trợ. Dùng /baocao để lấy báo cáo kênh.",
        )


def run() -> None:
    token, chat_id = load_config()
    if STATE_FILE.exists():
        offset = load_offset()
    else:
        pending = telegram_request(
            token,
            "getUpdates",
            {"offset": 0, "timeout": 0, "allowed_updates": json.dumps(["message"])},
        ).get("result", [])
        offset = int(pending[-1]["update_id"]) + 1 if pending else 0
        save_offset(offset)
    print("Telegram command bot is running.")

    while True:
        try:
            result = telegram_request(
                token,
                "getUpdates",
                {
                    "offset": offset,
                    "timeout": LONG_POLL_SECONDS,
                    "allowed_updates": json.dumps(["message"]),
                },
            )
            for update in result.get("result", []):
                update_id = int(update["update_id"])
                handle_update(token, chat_id, update)
                offset = update_id + 1
                save_offset(offset)
        except urllib.error.URLError as exc:
            print(f"Telegram connection failed: {type(exc).__name__}")
            time.sleep(5)
        except Exception as exc:
            print(f"Bot iteration failed: {type(exc).__name__}: {exc}")
            time.sleep(5)


if __name__ == "__main__":
    run()
