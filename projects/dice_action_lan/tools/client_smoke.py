"""客户端端到端冒烟测试：真的跑 client.py 的代码路径，但用离屏渲染。

启动一个（弱化过的）服务端，让真实的 client.App 走完
连接 → 选职业 → 准备 → 打完全程 → 看到通关/覆灭。

用法：python tools/client_smoke.py
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import tempfile
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import client  # noqa: E402  （会顺带 import pygame）


def make_fast_levels() -> str:
    with open(os.path.join(ROOT, "levels.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    for spec in data.get("battles", {}).values():
        spec.update(hp=1, attack=0, hit_dc=1, dodge_dc=1)
    for spec in data.get("bosses", {}).values():
        spec.update(hp=1, attack=0, hit_dc=1, dodge_dc=1)
    for phase in data.get("final_boss", {}).get("phases", []):
        phase.update(hp=1, attack=0, hit_dc=1, dodge_dc=1)
    fd, path = tempfile.mkstemp(prefix="levels_smoke_", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    return path


def free_port() -> int:
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    levels = make_fast_levels()
    port = free_port()
    rng_seed = random.randint(1, 99999)
    log_fd, log_path = tempfile.mkstemp(prefix="smoke_server_", suffix=".log")
    log_file = os.fdopen(log_fd, "w", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT, "server.py"), "--port", str(port),
         "--host", "127.0.0.1", "--levels", levels, "--seed", str(rng_seed)],
        stdout=log_file, stderr=subprocess.STDOUT,
        env=dict(os.environ, PYTHONIOENCODING="utf-8"),
    )
    time.sleep(1.2)

    failures: list[str] = []
    app = client.App()
    try:
        if proc.poll() is not None:
            print("服务端没有起来")
            return 1

        app.in_name.value = "冒烟测试"
        app.in_ip.value = "127.0.0.1"
        app.in_port.value = str(port)
        app.do_connect()
        if app.screen_name != "lobby":
            failures.append("do_connect 后没有进入大厅")

        sent_choose = sent_ready = False
        steps = 0
        deadline = time.time() + 90
        final_phase = None

        while time.time() < deadline and steps < 4000:
            steps += 1
            app.pump_net()

            st = app.state
            if st is None:
                time.sleep(0.01)
                continue

            phase = st.get("phase")
            if phase in ("victory", "defeat"):
                final_phase = phase
                break

            if st.get("phase") == "lobby":
                if not sent_choose:
                    app.selected_class = "astrologer"
                    app.net.send({"type": "choose", "class": "astrologer"})
                    sent_choose = True
                elif not sent_ready:
                    app.net.send({"type": "ready"})
                    sent_ready = True
            elif st.get("phase") == "playing":
                if st.get("turn_pid") == st.get("you"):
                    kind = st.get("prompt_kind")
                    if kind == "attack":
                        app.net.send({"type": "action", "action": "attack"})
                    elif kind == "roll":
                        app.net.send({"type": "action", "action": "roll"})
                    elif kind == "choose":
                        opts = (st.get("scene") or {}).get("options") or []
                        if opts:
                            app.net.send({"type": "action", "action": "choose",
                                          "option": opts[0]["key"]})

            # 每轮都真画一帧，确保绘制路径不崩
            app.draw()
            time.sleep(0.01)

        if final_phase != "victory":
            failures.append(f"没有走到通关（最终 {final_phase}）")
        if not sent_choose or not sent_ready:
            failures.append("选职业或准备没有发出")

        print("=" * 56)
        print(f"种子        : {rng_seed}")
        print(f"步数        : {steps}")
        print(f"最终阶段    : {final_phase}")
        print(f"玩家数      : {len((app.state or {}).get('players', []))}")
        print(f"错误提示    : {app.error_msg or '（无）'}")
        print("=" * 56)
        if failures:
            for f in failures:
                print("  X " + f)
            return 1
        print("客户端端到端通过")
        return 0

    finally:
        app.net.close()
        try:
            import pygame
            pygame.quit()
        except Exception:
            pass
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        log_file.close()
        try:
            os.unlink(levels)
            os.unlink(log_path)
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
