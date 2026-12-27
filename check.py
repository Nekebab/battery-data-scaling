import json
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8000"


def request(method, path, body=None, token=None, expected=200):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    req = Request(BASE + path, data=data, headers=headers, method=method)
    try:
        response = urlopen(req, timeout=10)
    except HTTPError as exc:
        response = exc
    with response:
        assert response.status == expected, (method, path, response.status, expected)
        return json.loads(response.read() or b"null")


def verify(password, restart_api):
    credentials = {"username": "demo", "password": password}
    token = request("POST", "/login", credentials)["access_token"]
    body = json.loads(Path("examples/cycle.json").read_text())
    body["battery_id"] = "check-" + secrets.token_hex(6)
    row = request("POST", "/forward", body, token)
    print("POST /forward", row, flush=True)
    assert row["soh_percent"] == 93.34
    url = f"/history/{row['id']}"
    query = "/history?battery_id=" + body["battery_id"]
    request("DELETE", url, expected=401)
    restart_api()
    assert request("GET", query, token=token) == [row]
    request("DELETE", url, token=token, expected=204)
    restart_api()
    assert request("GET", query, token=token) == []
    print("Запись и удаление пережили перезапуск. " + BASE + "/docs")


def compose(*args):
    subprocess.run(["docker", "compose", *args], check=True)


if __name__ == "__main__":
    if not shutil.which("docker"):
        sys.exit("Установите Docker с Compose и запустите Docker Desktop или Docker Engine.")
    os.chdir(Path(__file__).resolve().parent)
    subprocess.run([sys.executable, "init_env.py"], check=True)
    compose("up", "-d", "--build", "--wait")
    compose("exec", "-T", "api", "sh", "-c", 'test "$(id -u)" = 10001 && test ! -e /srv/.env')
    compose("exec", "-T", "api", "python", "-m", "pytest", "-q", "-p", "no:cacheprovider")
    env = dict(
        line.split("=", 1)
        for line in Path(".env").read_text().splitlines()
        if "=" in line and not line.startswith("#")
    )
    verify(
        os.getenv("API_PASSWORD", env["API_PASSWORD"]),
        lambda: compose("up", "-d", "--wait", "--force-recreate", "--no-deps", "api"),
    )
