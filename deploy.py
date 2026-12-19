#!/usr/bin/env python3
"""
[RETIRED] Legacy deployment helper for the old Django stack.

Production cut over to Nuxt 3 + FastAPI on 2026-12-19. This entrypoint now
refuses to run; use docs/production-deployment.md for the current rollout
and rollback procedure.

Use: (historical) python deploy.py -m "сообщение коммита"
"""

from __future__ import annotations

import argparse
import datetime
import os
import subprocess
import sys
from pathlib import Path

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

REMOTE_BRANCH = "main"
REMOTE_REPO_DIR = "/root/safeisol-prod"


def load_env(path: Path) -> dict:
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        env[key.strip()] = value.strip()
    return env


def run_local(cmd: list[str], cwd: Path | None = None) -> None:
    print(f"\n>>> [local] {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if proc.stdout:
        print(proc.stdout.rstrip())
    if proc.stderr:
        print(proc.stderr.rstrip(), file=sys.stderr)
    if proc.returncode != 0:
        raise RuntimeError(f"Локальная команда завершилась с кодом {proc.returncode}: {' '.join(cmd)}")


def git_modified_files() -> list[str]:
    """Изменённые/неотслеживаемые файлы (кроме .env и логов).

    `git status --porcelain -z`: записи разделены NUL, поэтому пути
    с пробелами приходят как есть, без кавычек и C-экранирования.
    """
    out = subprocess.run(
        ["git", "status", "--porcelain", "-z"],
        text=True,
        capture_output=True,
        encoding="utf-8",
    ).stdout
    entries = out.split("\0")
    files = []
    skip_next = False
    for entry in entries:
        if not entry or skip_next:
            skip_next = False
            continue
        if len(entry) < 4:
            continue
        status = entry[:2].strip()
        path = entry[3:]
        if "R" in status or "C" in status:
            skip_next = True
        if status in ("D", "DD", "AU", "UD", "UA", "DU", "AA", "UU"):
            print(f"    предупреждение: пропускаю удалённый/конфликтный файл: {path}")
            continue
        files.append(path)
    return files


def deploy_on_server(server: str, password: str, branch: str) -> None:
    """Запускает серверный deploy.sh и транслирует его вывод."""
    import paramiko

    print(f"\n>>> Подключение к серверу {server} ...")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        server,
        username="root",
        password=password,
        timeout=20,
        look_for_keys=False,
        allow_agent=False,
        banner_timeout=30,
    )
    try:
        cmd = f"cd {REMOTE_REPO_DIR} && ./deploy.sh {branch}"
        print(f"\n>>> [server] {cmd}")
        _, stdout, stderr = client.exec_command(cmd, timeout=1800, get_pty=False)
        out = stdout.read().decode("utf-8", "replace")
        err = stderr.read().decode("utf-8", "replace")
        code = stdout.channel.recv_exit_status()
        if out:
            print(out.rstrip())
        if err:
            print(err.rstrip(), file=sys.stderr)
        if code != 0:
            raise RuntimeError(f"deploy.sh на сервере завершился с кодом {code}")
    finally:
        client.close()


def main() -> int:
    # Retired after the 2026-12-19 production cutover to Nuxt 3 + FastAPI.
    # Do not commit/push/restart the legacy Django stack from this entrypoint;
    # see docs/production-deployment.md for the current rollout and rollback.
    print(
        "Legacy deployment entrypoint is retired. Production now runs the Nuxt 3/FastAPI stack; "
        "see docs/production-deployment.md.",
        file=sys.stderr,
    )
    return 2

    parser = argparse.ArgumentParser(description="Коммит + деплой safeisol")
    parser.add_argument("-m", "--message", dest="message", default="",
                        help="Сообщение коммита (по умолчанию — с датой)")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    os.chdir(root)

    message = args.message.strip() or f"deploy: {datetime.datetime.now():%Y-%m-%d %H:%M}"

    env = load_env(root / ".env")
    server = env.get("SERVER")
    password = env.get("SERVER_PASS")
    if not server or not password:
        print("ОШИБКА: в .env не заданы SERVER и/или SERVER_PASS.", file=sys.stderr)
        return 2

    print(f"Сервер: {server}\nСообщение коммита: {message}")

    modified = [f for f in git_modified_files() if not f.startswith("screens")]
    if modified:
        run_local(["git", "add", "--", *modified])
        run_local(["git", "commit", "-m", message])
    else:
        print("\n>>> Изменений для коммита нет — пушу уже существующий HEAD.")

    run_local(["git", "push", "origin", REMOTE_BRANCH])
    deploy_on_server(server, password, REMOTE_BRANCH)

    print("\n=== ГОТОВО: код запушен, сервер развёрнут и проверен ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())