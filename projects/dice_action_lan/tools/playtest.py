"""自动对局测试（开发用，不参与游戏）。

启动一个服务端进程，开几个假客户端把整局打完，并断言验收标准。

    python tools/playtest.py                    # 用真实数值打一局
    python tools/playtest.py --seed 7 --players 3
    python tools/playtest.py --fast             # Boss 1 血，快速跑通全流程

--fast 会把 levels.json 的 Boss 血量临时改成 1（写到临时文件，不动原件），
这样一局能在几十秒内走完 5 层，用来验证"流程"而不是"平衡"。
"""
from __future__ import annotations

import argparse
import json
import os
import select
import socket
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Fake:
    def __init__(self, name: str, class_id: str) -> None:
        self.name = name
        self.class_id = class_id
        self.sock: socket.socket | None = None
        self.buf = b""
        self.state: dict | None = None
        self.errors: list[str] = []
        self.hello: dict | None = None

    def connect(self, host: str, port: int) -> None:
        self.sock = socket.create_connection((host, port), timeout=5)
        self.sock.setblocking(False)
        self.send({"type": "join", "name": self.name})

    def send(self, msg: dict) -> None:
        assert self.sock is not None
        try:
            self.sock.sendall((json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8"))
        except OSError:
            pass

    def pump(self, timeout: float = 0.02) -> bool:
        """收一轮数据，返回是否收到新的 state。"""
        assert self.sock is not None
        got = False
        try:
            ready, _, _ = select.select([self.sock], [], [], timeout)
        except OSError:
            return False
        if not ready:
            return False
        try:
            chunk = self.sock.recv(65536)
        except (BlockingIOError, OSError):
            return False
        if not chunk:
            return False
        self.buf += chunk
        while b"\n" in self.buf:
            line, self.buf = self.buf.split(b"\n", 1)
            if not line.strip():
                continue
            try:
                msg = json.loads(line.decode("utf-8"))
            except json.JSONDecodeError:
                continue
            if msg.get("type") == "state":
                self.state = msg
                got = True
            elif msg.get("type") == "hello":
                self.hello = msg
            elif msg.get("type") == "error":
                self.errors.append(str(msg.get("message", "")))
        return got


def find_free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def make_fast_levels() -> str:
    src = os.path.join(ROOT, "levels.json")
    with open(src, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    for spec in data.get("battles", {}).values():
        spec["hp"] = 1
        spec["attack"] = 0
        spec["hit_dc"] = 1
        spec["dodge_dc"] = 1
    for spec in data.get("bosses", {}).values():
        spec["hp"] = 1
        spec["attack"] = 0
        spec["hit_dc"] = 1
        spec["dodge_dc"] = 1
    for phase in data.get("final_boss", {}).get("phases", []):
        phase["hp"] = 1
        phase["attack"] = 0
        phase["hit_dc"] = 1
        phase["dodge_dc"] = 1

    fd, path = tempfile.mkstemp(prefix="levels_fast_", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--players", type=int, default=2)
    ap.add_argument("--fast", action="store_true", help="Boss 血量设为 1，快速跑通流程")
    ap.add_argument("--max-seconds", type=float, default=120.0)
    args = ap.parse_args()

    levels_path = make_fast_levels() if args.fast else os.path.join(ROOT, "levels.json")

    port = find_free_port()
    cmd = [sys.executable, os.path.join(ROOT, "server.py"), "--port", str(port),
           "--host", "127.0.0.1", "--levels", levels_path]
    if args.seed is not None:
        cmd += ["--seed", str(args.seed)]

    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    log_fd, log_path = tempfile.mkstemp(prefix="server_log_", suffix=".txt")
    log_file = os.fdopen(log_fd, "w", encoding="utf-8")
    proc = subprocess.Popen(cmd, stdout=log_file, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", env=env)
    time.sleep(1.1)
    if proc.poll() is not None:
        log_file.flush()
        print(open(log_path, encoding="utf-8", errors="replace").read() or "服务端没有起来")
        return 1

    classes = ["astrologer", "samurai", "prophet", "samurai"]
    names = ["阿尔法", "贝塔", "伽马", "德尔塔"]
    clients = [Fake(names[i], classes[i % len(classes)]) for i in range(args.players)]
    failures: list[str] = []

    def settle(seconds: float = 0.35) -> None:
        end = time.time() + seconds
        while time.time() < end:
            for c in clients:
                c.pump(0.01)

    try:
        for c in clients:
            c.connect("127.0.0.1", port)
        settle(0.6)

        for c in clients:
            if not c.hello:
                failures.append(f"{c.name} 没收到 hello")
            elif not c.hello.get("classes"):
                failures.append("hello 里没有职业列表")

        for c in clients:
            c.send({"type": "choose", "class": c.class_id})
        settle(0.5)

        for c in clients:
            st = c.state or {}
            me = next((p for p in st.get("players", []) if p["name"] == c.name), None)
            if not me or not me["class_name"]:
                failures.append(f"{c.name} 选了职业却没生效")

        if (clients[0].state or {}).get("phase") != "lobby":
            failures.append("还没准备就开局了")

        for c in clients:
            c.send({"type": "ready"})
        settle(0.8)

        st0 = clients[0].state or {}
        if st0.get("phase") != "playing":
            failures.append(f"准备后没有进入 playing（{st0.get('phase')}）")
        elite_a = st0.get("elite_boss_id")

        turn_pid = st0.get("turn_pid")
        victim = next((c for c in clients if (c.state or {}).get("you") != turn_pid), None)
        if victim is not None:
            before = len(victim.errors)
            victim.send({"type": "action", "action": "attack"})
            time.sleep(0.25)
            settle(0.15)
            if len(victim.errors) == before:
                failures.append("非当前玩家的行动没有被拒绝")

        saw_floor3 = None
        elite_per_client: dict[str, list[str]] = {c.name: [] for c in clients}
        saw_phase2 = False
        turn_changes = 0
        last_turn: object = object()
        steps = 0
        deadline = time.time() + args.max_seconds
        floors_seen: set[int] = set()
        dice_seq_max = 0
        dice_rolls = 0
        bad_dice: list[str] = []

        while time.time() < deadline:
            steps += 1
            changed = False
            for c in clients:
                if c.pump(0.005):
                    changed = True
            if not changed:
                time.sleep(0.01)

            st = clients[0].state
            if not st:
                continue
            if st.get("phase") in ("victory", "defeat"):
                break

            floors_seen.add(st.get("floor"))

            dice = st.get("dice") or {}
            seq = int(dice.get("seq") or 0)
            if seq > dice_seq_max:
                dice_seq_max = seq
                for rr in dice.get("rolls") or []:
                    dice_rolls += 1
                    v = rr.get("roll")
                    if not isinstance(v, int) or not (1 <= v <= 20):
                        bad_dice.append(str(rr))

            if st.get("floor") == 3 and st.get("elite_boss_name"):
                saw_floor3 = st["elite_boss_name"]
                for c in clients:
                    nm = (c.state or {}).get("elite_boss_name")
                    if nm:
                        elite_per_client[c.name].append(nm)

            boss = st.get("boss") or {}
            if st.get("floor") == 5 and boss.get("phase_index") == 1:
                saw_phase2 = True

            tp = st.get("turn_pid")
            if tp != last_turn:
                if tp is not None:
                    turn_changes += 1
                last_turn = tp

            actor = next((c for c in clients if (c.state or {}).get("you") == tp), None)
            if actor is None:
                continue

            kind = st.get("prompt_kind")
            if kind == "attack":
                actor.send({"type": "action", "action": "attack"})
            elif kind == "roll":
                actor.send({"type": "action", "action": "roll"})
            elif kind == "choose":
                opts = (st.get("scene") or {}).get("options") or []
                if opts:
                    key = opts[len(opts) - 1]["key"] if steps % 3 == 0 else opts[0]["key"]
                    actor.send({"type": "action", "action": "choose", "option": key})
            time.sleep(0.01)

        settle(0.3)
        final = clients[0].state or {}
        phase = final.get("phase")
        if phase not in ("victory", "defeat"):
            failures.append(f"对局没有结束（{phase}，{steps} 步）")
        if not saw_floor3:
            failures.append("没走到第 3 层，拿不到精英 Boss 名称")
        if final.get("elite_boss_id") and elite_a and final["elite_boss_id"] != elite_a:
            failures.append("精英 Boss 中途变了（应整局固定）")

        for name, seq in elite_per_client.items():
            if len(set(seq)) > 1:
                failures.append(f"{name} 看到的精英 Boss 前后不一致：{set(seq)}")

        if args.fast and not saw_phase2:
            failures.append("第 5 层没有出现第二阶段")
        if args.fast and phase != "victory":
            failures.append(f"--fast 应当能通关，实际 {phase}")

        if dice_seq_max < 5:
            failures.append(f"骰值批次太少（seq={dice_seq_max}），客户端无法播放动画")
        if dice_rolls < 5:
            failures.append(f"骰值条目太少（{dice_rolls} 条）")
        if bad_dice:
            failures.append(f"有骰值越界或类型错误：{bad_dice[:3]}")

        phases = {(c.state or {}).get("phase") for c in clients}
        if len(phases) > 1:
            failures.append(f"各客户端最终状态不一致：{phases}")

        print("=" * 66)
        print(f"模式          : {'fast（Boss 1 血）' if args.fast else '真实数值'}")
        print(f"种子          : {args.seed}    玩家数：{args.players}")
        print(f"步数          : {steps}    轮转次数：{turn_changes}")
        print(f"到过楼层      : {sorted(x for x in floors_seen if x)}")
        print(f"第 3 层精英   : {saw_floor3}")
        print(f"第 5 层二阶段 : {saw_phase2}")
        print(f"最终结果      : {phase}")
        print(f"骰值批次/条目 : {dice_seq_max} / {dice_rolls}")
        print("-" * 66)
        for line in (final.get("log") or [])[-16:]:
            print("  " + line)
        print("=" * 66)

        if failures:
            print("\n未通过：")
            for f in failures:
                print("  X " + f)
            return 1
        print("\n全部断言通过")
        return 0

    finally:
        for c in clients:
            if c.sock:
                try:
                    c.sock.close()
                except OSError:
                    pass
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        log_file.close()
        out = ""
        try:
            with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
                out = fh.read()
        except OSError:
            pass
        try:
            os.unlink(log_path)
        except OSError:
            pass
        if failures and out:
            print("\n--- 服务端输出尾部 ---")
            print("\n".join(out.splitlines()[-40:]))
        if args.fast:
            try:
                os.unlink(levels_path)
            except OSError:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
