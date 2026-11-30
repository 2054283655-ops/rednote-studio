from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import requests


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
CONFIG_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "RednoteStudio"
CONFIG_PATH = CONFIG_DIR / "wechat_sync.json"


def choose_folder() -> Path:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    selected = filedialog.askdirectory(title="选择微信自动保存图片的文件夹")
    root.destroy()
    if not selected:
        raise SystemExit("没有选择文件夹，已退出。")
    return Path(selected)


def load_or_create_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            folder = Path(config["watch_folder"])
            if folder.is_dir() and config.get("supabase_url") and config.get("supabase_anon_key"):
                return config
        except (KeyError, json.JSONDecodeError, OSError):
            pass

    print("首次运行需要配置 Supabase 和图片目录。")
    print("请选择微信设置中实际使用的自动保存目录，支持 jpg、png、webp。")
    watch_folder = choose_folder()
    supabase_url = input("Supabase Project URL: ").strip().rstrip("/")
    anon_key = input("Supabase anon/public key: ").strip()
    if not supabase_url.startswith("https://") or not anon_key:
        raise SystemExit("Supabase URL 或 anon key 无效。")
    config = {
        "watch_folder": str(watch_folder),
        "supabase_url": supabase_url,
        "supabase_anon_key": anon_key,
        "bucket": "studio-assets",
        "poll_seconds": 15,
        "max_file_mb": 10,
    }
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"本机同步设置保存在 {CONFIG_PATH}")
    return config


def wait_until_stable(path: Path, interval: float = 2.0) -> bytes | None:
    try:
        first_size = path.stat().st_size
        if first_size == 0:
            return None
        time.sleep(interval)
        second_size = path.stat().st_size
        if first_size != second_size:
            return None
        data = path.read_bytes()
        return data if len(data) == second_size else None
    except OSError:
        return None


def storage_upload(config: dict, object_path: str, data: bytes, content_type: str) -> None:
    url = f"{config['supabase_url']}/storage/v1/object/{config['bucket']}/{quote(object_path, safe='/')}"
    headers = {
        "apikey": config["supabase_anon_key"],
        "Content-Type": content_type,
        "x-upsert": "false",
    }
    if not config["supabase_anon_key"].startswith("sb_publishable_"):
        headers["Authorization"] = f"Bearer {config['supabase_anon_key']}"
    response = requests.post(url, headers=headers, data=data, timeout=90)
    if response.status_code == 409 or (
        response.status_code == 400
        and any(word in response.text.lower() for word in ("already exists", "duplicate", "already been uploaded"))
    ):
        return
    response.raise_for_status()


def upload_image(config: dict, path: Path, data: bytes) -> None:
    digest = hashlib.sha256(data).hexdigest()
    extension = path.suffix.lower()
    object_path = f"wechat-inbox/{digest}{extension}"
    content_type = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}[extension]
    storage_upload(config, object_path, data, content_type)
    metadata = {
        "id": digest[:20],
        "filename": path.name,
        "context": "从指定的微信图片文件夹自动同步，作品背景待补充。",
        "permission_confirmed": False,
        "source": "wechat_folder_sync",
        "received_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "object_path": object_path,
        "metadata_path": f"{object_path}.json",
    }
    storage_upload(
        config,
        metadata["metadata_path"],
        json.dumps(metadata, ensure_ascii=False, indent=2).encode("utf-8"),
        "application/json",
    )
    print(f"已同步：{path.name}")


def scan_once(config: dict, known: set[str]) -> None:
    folder = Path(config["watch_folder"])
    for path in folder.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        try:
            stat = path.stat()
            identity = f"{path.resolve()}|{stat.st_size}|{stat.st_mtime_ns}"
        except OSError:
            continue
        if identity in known:
            continue
        data = wait_until_stable(path)
        if data is None or len(data) > config.get("max_file_mb", 10) * 1024 * 1024:
            continue
        try:
            upload_image(config, path, data)
            known.add(identity)
        except requests.RequestException as error:
            print(f"上传失败 {path.name}：{error}")


def main() -> None:
    config = load_or_create_config()
    folder = Path(config["watch_folder"])
    if not folder.is_dir():
        raise SystemExit(f"监视目录不存在：{folder}")
    max_size = config.get("max_file_mb", 10)
    print(f"正在监视 {folder}，仅上传 jpg、png、webp，单张最大 {max_size} MB。")
    print("按 Ctrl+C 可停止。已上传的文件不会重复传输。")
    known: set[str] = set()
    while True:
        scan_once(config, known)
        time.sleep(config.get("poll_seconds", 15))


if __name__ == "__main__":
    main()
