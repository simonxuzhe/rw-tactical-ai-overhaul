"""Isolated headless Rusted Warfare v1.15 match runner via TCP ScriptEngine RPC."""

from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .render_mod import render_mod

DEFAULT_RW_INSTALL = Path(r"D:\steam\steamapps\common\Rusted Warfare")
DEFAULT_MOD_SRC = Path(__file__).resolve().parent.parent / "mod"

_LINK_DIRS = ("assets", "font", "libs", "res")
_TAC_EVENT_RE = re.compile(r"\[(TAC-[A-Z0-9-]+)\]")
_SAVE_UNIT_RE = re.compile(r"^#writeIfDebugOnly:\s*Saving unit:(\S+)\s*\(id\d+\)")
_SCENERY_UNITS = frozenset({"l", "tree"})


@dataclass
class MatchResult:
    map_name: str
    tactical_team_id: int
    vanilla_team_id: int
    ai_difficulty: int
    vanilla_eco_mult: float
    speed: float
    worker_id: int
    winner_team: int | None
    tactical_won: bool | None
    outcome: str  # "win", "loss", "draw", "error"
    wall_seconds: float
    mod_loaded_ok: bool
    ab_banner_seen: bool
    tactical_units: int = 0
    vanilla_units: int = 0
    tactical_credits: int = 0
    vanilla_credits: int = 0
    tactical_extractors: int = 0
    vanilla_extractors: int = 0
    tactical_factories: int = 0
    vanilla_factories: int = 0
    tac_event_counts: dict[str, int] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "map_name": self.map_name,
            "tactical_team_id": self.tactical_team_id,
            "vanilla_team_id": self.vanilla_team_id,
            "ai_difficulty": self.ai_difficulty,
            "vanilla_eco_mult": self.vanilla_eco_mult,
            "speed": self.speed,
            "worker_id": self.worker_id,
            "winner_team": self.winner_team,
            "tactical_won": self.tactical_won,
            "outcome": self.outcome,
            "wall_seconds": round(self.wall_seconds, 2),
            "mod_loaded_ok": self.mod_loaded_ok,
            "ab_banner_seen": self.ab_banner_seen,
            "tactical_units": self.tactical_units,
            "vanilla_units": self.vanilla_units,
            "tactical_credits": self.tactical_credits,
            "vanilla_credits": self.vanilla_credits,
            "tactical_extractors": self.tactical_extractors,
            "vanilla_extractors": self.vanilla_extractors,
            "tactical_factories": self.tactical_factories,
            "vanilla_factories": self.vanilla_factories,
            "tac_event_counts": self.tac_event_counts,
            "error": self.error,
        }


def _parse_debug_save(save_path: Path, tactical_team_id: int, vanilla_team_id: int) -> dict[str, Any]:
    """Extract flag-29 banner status and per-team unit/eco telemetry from a plainTextDebugSave."""
    stats: dict[str, Any] = {
        "flag29_seen": False,
        "credits": {tactical_team_id: 0, vanilla_team_id: 0},
        "units": {tactical_team_id: 0, vanilla_team_id: 0},
        "extractors": {tactical_team_id: 0, vanilla_team_id: 0},
        "factories": {tactical_team_id: 0, vanilla_team_id: 0},
    }
    if not save_path.exists():
        return stats
    text = save_path.read_text(encoding="utf-8", errors="replace")
    stats["flag29_seen"] = "536870912" in text
    lines = text.splitlines()
    n = len(lines)

    for i, ln in enumerate(lines):
        if ln.startswith("#writeIfDebugOnly: Writing team:") and i + 3 < n:
            try:
                tid = int(lines[i + 1].strip())
                credits = int(lines[i + 3].strip())
            except ValueError:
                continue
            if tid in stats["credits"]:
                stats["credits"][tid] = credits
            continue

        m = _SAVE_UNIT_RE.match(ln)
        if not m:
            continue
        uname = m.group(1)
        if uname in _SCENERY_UNITS:
            continue
        team_id: int | None = None
        for j in range(i + 1, min(n, i + 260)):
            sj = lines[j]
            if sj == "#team:" and j + 1 < n:
                try:
                    team_id = int(lines[j + 1].strip())
                except ValueError:
                    pass
                break
            if sj.startswith("#writeIfDebugOnly: Saving unit:"):
                break
        if team_id in stats["units"]:
            stats["units"][team_id] += 1
            low = uname.lower()
            if "extractor" in low:
                stats["extractors"][team_id] += 1
            if "factory" in low:
                stats["factories"][team_id] += 1

    return stats


def _ensure_junction(link: Path, target: Path) -> None:
    if link.exists():
        return
    if not target.exists():
        raise FileNotFoundError(f"Missing required game directory: {target}")
    subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )


def _ensure_file_link(dst: Path, src: Path) -> None:
    if dst.exists():
        return
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _write_clean_preferences(worker_dir: Path, rw_install_dir: Path) -> None:
    src_pref = rw_install_dir / "preferences.ini"
    overrides = {
        "numIncompleteLoadAttempts": "0",
        "numLoadsSinceRunningGameOrNormalExit": "0",
        "autosaving": "false",
        "saveMultiplayerReplays": "false",
        "enableSounds": "false",
        "musicVolume": "0.0",
        "gameVolume": "0.0",
        "masterVolume": "0.0",
        "modSettings": "",
        "sendReports": "false",
    }
    lines: list[str] = []
    seen: set[str] = set()
    if src_pref.exists():
        for raw in src_pref.read_text(encoding="utf-8", errors="replace").splitlines():
            if ":" in raw and not raw.strip().startswith("["):
                k = raw.split(":", 1)[0].strip()
                if k in overrides:
                    lines.append(f"{k}:{overrides[k]}")
                    seen.add(k)
                    continue
            lines.append(raw)
    else:
        lines.append("[settings]")
    for k, v in overrides.items():
        if k not in seen:
            lines.append(f"{k}:{v}")
    (worker_dir / "preferences.ini").write_text("\n".join(lines) + "\n", encoding="utf-8")


def prepare_worker_dir(worker_dir: Path, rw_install_dir: Path = DEFAULT_RW_INSTALL) -> Path:
    """Create an isolated Rusted Warfare working directory that never touches user preferences.ini."""
    worker_dir = worker_dir.resolve()
    rw_install_dir = rw_install_dir.resolve()
    worker_dir.mkdir(parents=True, exist_ok=True)

    for dname in _LINK_DIRS:
        _ensure_junction(worker_dir / dname, rw_install_dir / dname)

    _ensure_file_link(worker_dir / "game-lib.jar", rw_install_dir / "game-lib.jar")
    for dll in rw_install_dir.glob("*.dll"):
        _ensure_file_link(worker_dir / dll.name, dll)

    # Clean stale caches, mods/units/, and saves/ on every run so saveGame('final') never collides
    for sub in ("cache", "mods/units", "saves"):
        p = worker_dir / sub
        if p.exists():
            shutil.rmtree(p)
        p.mkdir(parents=True, exist_ok=True)

    _write_clean_preferences(worker_dir, rw_install_dir)
    return worker_dir


def _rpc(port: int, cmd: str, timeout: float = 5.0) -> str:
    with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
        s.settimeout(timeout)
        s.sendall((cmd + "\n").encode("utf-8"))
        data = s.recv(4096)
        return data.decode("utf-8", errors="replace").strip()


def _rpc_bool(port: int, expr: str, timeout: float = 5.0) -> bool:
    resp = _rpc(port, f"function {expr}", timeout=timeout)
    lines = [ln.strip().lower() for ln in resp.splitlines() if ln.strip()]
    if not lines or lines[0] != "ok":
        raise RuntimeError(f"Unexpected RPC bool response for {expr}: {resp!r}")
    return lines[-1] == "true"


def _safe_exit(proc: subprocess.Popen[str], rpc_port: int, timeout: float = 5.0) -> None:
    if proc.poll() is not None:
        return
    try:
        _rpc(rpc_port, "script root.exit();", timeout=2.0)
    except Exception:
        pass
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.wait(timeout=3.0)
        except Exception:
            pass


def run_match(
    worker_id: int,
    map_name: str,
    tactical_team_id: int,
    params: dict[str, Any],
    *,
    rw_install_dir: Path = DEFAULT_RW_INSTALL,
    mod_src_dir: Path = DEFAULT_MOD_SRC,
    workers_root: Path | None = None,
    ai_difficulty: int = 1,
    vanilla_eco_mult: float = 1.0,
    speed: float = 20.0,
    max_wall_seconds: float = 180.0,
    poll_interval: float = 1.0,
    base_rpc_port: int = 15300,
    base_net_port: int = 16300,
) -> MatchResult:
    if tactical_team_id not in (1, 2):
        raise ValueError(f"tactical_team_id must be 1 or 2, got {tactical_team_id}")
    vanilla_team_id = 2 if tactical_team_id == 1 else 1

    if workers_root is None:
        workers_root = Path(__file__).resolve().parent / ".workers"
    worker_dir = workers_root / f"w{worker_id}"
    prepare_worker_dir(worker_dir, rw_install_dir)

    mod_dst = worker_dir / "mods" / "units" / "rw-tactical-ai-ab-bench"
    render_mod(mod_src_dir, mod_dst, params, tactical_team_id=tactical_team_id, vanilla_eco_mult=vanilla_eco_mult)

    rpc_port = base_rpc_port + worker_id
    net_port = base_net_port + worker_id
    java_exe = rw_install_dir / "jvm64" / "bin" / "java.exe"

    cmd = [
        str(java_exe),
        "-Xmx1000M",
        "-Dfile.encoding=UTF-8",
        "-Djava.library.path=.",
        "-cp",
        "game-lib.jar;libs/*",
        "com.corrodinggames.rts.java.Main",
        "-nodisplay",
        "-nosound",
        "-nomusic",
        "-nologfile",
        "-debug",
        f"{rpc_port}:127.0.0.1",
    ]

    stdout_lines: list[str] = []
    proc = subprocess.Popen(
        cmd,
        cwd=str(worker_dir),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    def _drain() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            stdout_lines.append(line.rstrip("\r\n"))

    drain_thread = threading.Thread(target=_drain, daemon=True)
    drain_thread.start()

    mod_loaded_ok = False
    ab_banner_seen = False
    match_started = False
    tactical_units = 0
    vanilla_units = 0
    tactical_credits = 0
    vanilla_credits = 0
    tactical_extractors = 0
    vanilla_extractors = 0
    tactical_factories = 0
    vanilla_factories = 0
    winner_team: int | None = None
    tactical_won: bool | None = None
    outcome = "error"
    error_msg: str | None = None
    wall_seconds = 0.0

    save_path = worker_dir / "saves" / "final.rwsave"
    try:
        # 1. Wait for RPC ping
        ping_deadline = time.monotonic() + 20.0
        while time.monotonic() < ping_deadline:
            if proc.poll() is not None:
                raise RuntimeError(f"JVM exited early with code {proc.returncode}")
            try:
                if _rpc(rpc_port, "ping", timeout=1.0) == "pong":
                    break
            except Exception:
                time.sleep(0.25)
        else:
            raise TimeoutError("Timed out waiting for headless RPC ping")

        # 2. Wait until engine finishes initial background map load
        ready_deadline = time.monotonic() + 25.0
        while time.monotonic() < ready_deadline:
            if proc.poll() is not None:
                raise RuntimeError(f"JVM exited during startup with code {proc.returncode}")
            if any("Loading map data" in ln for ln in stdout_lines):
                break
            time.sleep(0.2)
        else:
            raise TimeoutError("Timed out waiting for 'Loading map data'")
        time.sleep(0.5)

        # 3. Host 2-AI spectator match (Slot 0 = Spectator, Slot 1 & 2 = AI)
        safe_map = map_name.replace("'", "\\'")
        setup_cmds = [
            "script debug.disableNetworkOwnInfo();",
            f"script debug.networkSetPortNumber({net_port});",
            "script root.hostStart(false);",
            f"function debug.setMultiplayerMap(0, '{safe_map}')",
            "function debug.setTeamAllyGroup(0, -3)",
            f"script debug.setNetworkaiDifficulty({ai_difficulty});",
            "script multiplayer.addAI();",
            "script multiplayer.addAI();",
            "function debug.setTeamAllyGroup(1, 0)",
            "function debug.setTeamAllyGroup(2, 1)",
            "script multiplayer.multiplayerStart();",
        ]
        for c in setup_cmds:
            resp = _rpc(rpc_port, c, timeout=8.0)
            if c.startswith("function ") and "true" not in resp.lower():
                raise RuntimeError(f"Setup RPC returned unexpected result: {c} -> {resp!r}")

        time.sleep(1.5)

        # 4. Verify both AI teams spawned alive
        w1 = _rpc_bool(rpc_port, "debug.isTeamWipedOut(1)")
        w2 = _rpc_bool(rpc_port, "debug.isTeamWipedOut(2)")
        if w1 or w2:
            raise RuntimeError(
                f"Expected both AI teams alive at start on {map_name}, got wipedOut(1)={w1}, wipedOut(2)={w2}"
            )

        # 5. Accelerate simulation
        match_started = True
        _rpc(rpc_port, f"script debug.overrideDeltaSpeed({float(speed)});", timeout=5.0)
        start_t = time.monotonic()

        # 6. Poll until one team is wiped out or max_wall_seconds reached
        while True:
            elapsed = time.monotonic() - start_t
            if proc.poll() is not None:
                raise RuntimeError(f"JVM exited mid-match with code {proc.returncode}")
            w1 = _rpc_bool(rpc_port, "debug.isTeamWipedOut(1)")
            w2 = _rpc_bool(rpc_port, "debug.isTeamWipedOut(2)")
            if w1 and w2:
                wall_seconds = elapsed
                outcome = "draw"
                break
            if w1 and not w2:
                wall_seconds = elapsed
                winner_team = 2
                break
            if w2 and not w1:
                wall_seconds = elapsed
                winner_team = 1
                break
            if elapsed >= max_wall_seconds:
                wall_seconds = elapsed
                outcome = "draw"
                break
            time.sleep(poll_interval)

        if winner_team is not None:
            tactical_won = winner_team == tactical_team_id
            outcome = "win" if tactical_won else "loss"

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
        outcome = "error"
    finally:
        if match_started and proc.poll() is None:
            try:
                if save_path.exists():
                    save_path.unlink()
                _rpc(rpc_port, "function debug.plainTextDebugSave(true)", timeout=5.0)
                _rpc(rpc_port, "script root.saveGame('final');", timeout=8.0)
            except Exception:
                pass
        _safe_exit(proc, rpc_port, timeout=5.0)
        drain_thread.join(timeout=2.0)

    save_stats = _parse_debug_save(save_path, tactical_team_id, vanilla_team_id)
    if save_stats["flag29_seen"]:
        ab_banner_seen = True
    tactical_units = save_stats["units"][tactical_team_id]
    vanilla_units = save_stats["units"][vanilla_team_id]
    tactical_credits = save_stats["credits"][tactical_team_id]
    vanilla_credits = save_stats["credits"][vanilla_team_id]
    tactical_extractors = save_stats["extractors"][tactical_team_id]
    vanilla_extractors = save_stats["extractors"][vanilla_team_id]
    tactical_factories = save_stats["factories"][tactical_team_id]
    vanilla_factories = save_stats["factories"][vanilla_team_id]

    tac_counts: Counter[str] = Counter()
    for ln in stdout_lines:
        if "enableAll: Tactical AI Overhaul [A/B Bench" in ln:
            mod_loaded_ok = True
        if f"[A/B Bench] Tactical AI ACTIVE on TeamId={tactical_team_id}" in ln:
            ab_banner_seen = True
        for tag in _TAC_EVENT_RE.findall(ln):
            tac_counts[tag] += 1

    if not mod_loaded_ok and error_msg is None:
        err_lines = [ln for ln in stdout_lines if "Error" in ln or "safe mode" in ln.lower()]
        tail = " | ".join(err_lines[:4]) if err_lines else "no enableAll log seen"
        error_msg = f"Mod did not load cleanly: {tail}"
        outcome = "error"

    return MatchResult(
        map_name=map_name,
        tactical_team_id=tactical_team_id,
        vanilla_team_id=vanilla_team_id,
        ai_difficulty=ai_difficulty,
        vanilla_eco_mult=vanilla_eco_mult,
        speed=speed,
        worker_id=worker_id,
        winner_team=winner_team,
        tactical_won=tactical_won,
        outcome=outcome,
        wall_seconds=wall_seconds,
        mod_loaded_ok=mod_loaded_ok,
        ab_banner_seen=ab_banner_seen,
        tactical_units=tactical_units,
        vanilla_units=vanilla_units,
        tactical_credits=tactical_credits,
        vanilla_credits=vanilla_credits,
        tactical_extractors=tactical_extractors,
        vanilla_extractors=vanilla_extractors,
        tactical_factories=tactical_factories,
        vanilla_factories=vanilla_factories,
        tac_event_counts=dict(tac_counts),
        error=error_msg,
    )
