"""Batch symmetric A/B evaluation runner for Tactical AI Overhaul."""

from __future__ import annotations

import argparse
import json
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from .params import default_params, load_params
from .rw_headless import DEFAULT_MOD_SRC, DEFAULT_RW_INSTALL, MatchResult, run_match

DEFAULT_MAPS = ["[p4]Desert (4p).tmx", "[p4]Lava Vortex (4p).tmx"]


def match_fitness(result: MatchResult, max_wall_seconds: float) -> float:
    if result.outcome == "win":
        speed_bonus = 0.15 * max(0.0, 1.0 - result.wall_seconds / max(1.0, max_wall_seconds))
        return 1.0 + speed_bonus
    if result.outcome == "draw":
        total_units = result.tactical_units + result.vanilla_units
        unit_share = result.tactical_units / total_units if total_units > 0 else 0.5
        tac_eco = result.tactical_extractors * 2.0 + result.tactical_factories + result.tactical_credits / 2000.0
        van_eco = result.vanilla_extractors * 2.0 + result.vanilla_factories + result.vanilla_credits / 2000.0
        total_eco = tac_eco + van_eco
        eco_share = tac_eco / total_eco if total_eco > 0 else 0.5
        material_share = 0.65 * unit_share + 0.35 * eco_share
        return 0.20 + 0.60 * material_share
    return 0.0


def summarize_results(results: list[MatchResult], max_wall_seconds: float) -> dict[str, Any]:
    total = len(results)
    wins = sum(1 for r in results if r.outcome == "win")
    losses = sum(1 for r in results if r.outcome == "loss")
    draws = sum(1 for r in results if r.outcome == "draw")
    errors = sum(1 for r in results if r.outcome == "error")
    win_times = [r.wall_seconds for r in results if r.outcome == "win"]
    valid = [r for r in results if r.outcome != "error"]
    avg_score = (
        sum(match_fitness(r, max_wall_seconds) for r in valid) / len(valid) if valid else 0.0
    )
    win_rate = wins / len(valid) if valid else 0.0
    return {
        "total": total,
        "valid": len(valid),
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "errors": errors,
        "win_rate": round(win_rate, 4),
        "avg_win_seconds": round(sum(win_times) / len(win_times), 2) if win_times else None,
        "score": round(avg_score, 4),
    }


def evaluate_params(
    params: dict[str, Any],
    *,
    maps: list[str] | None = None,
    workers: int = 2,
    speed: float = 20.0,
    max_wall_seconds: float = 180.0,
    ai_difficulty: int = 1,
    vanilla_eco_mult: float = 1.0,
    repeats: int = 1,
    out_jsonl: Path | None = None,
    label: str = "eval",
    rw_install_dir: Path = DEFAULT_RW_INSTALL,
    mod_src_dir: Path = DEFAULT_MOD_SRC,
    base_rpc_port: int = 15300,
    base_net_port: int = 16300,
) -> tuple[dict[str, Any], list[MatchResult]]:
    map_pool = maps if maps else list(DEFAULT_MAPS)
    tasks: list[tuple[str, int, int]] = []
    for rep in range(repeats):
        for m in map_pool:
            # Always pair Team 1 and Team 2 to cancel spawn-side bias
            tasks.append((m, 1, rep))
            tasks.append((m, 2, rep))

    num_workers = max(1, min(workers, len(tasks)))
    slot_q: queue.Queue[int] = queue.Queue()
    for i in range(num_workers):
        slot_q.put(i)

    file_lock = threading.Lock()
    results: list[MatchResult] = []

    def _run_one(task: tuple[str, int, int]) -> MatchResult:
        map_name, tac_team, rep = task
        wid = slot_q.get()
        try:
            res = run_match(
                worker_id=wid,
                map_name=map_name,
                tactical_team_id=tac_team,
                params=params,
                rw_install_dir=rw_install_dir,
                mod_src_dir=mod_src_dir,
                ai_difficulty=ai_difficulty,
                vanilla_eco_mult=vanilla_eco_mult,
                speed=speed,
                max_wall_seconds=max_wall_seconds,
                base_rpc_port=base_rpc_port,
                base_net_port=base_net_port,
            )
            if out_jsonl is not None:
                record = {
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "label": label,
                    "repeat": rep,
                    **res.to_dict(),
                }
                with file_lock:
                    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
                    with out_jsonl.open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            return res
        finally:
            slot_q.put(wid)

    with ThreadPoolExecutor(max_workers=num_workers) as pool:
        futs = [pool.submit(_run_one, t) for t in tasks]
        for fut in as_completed(futs):
            res = fut.result()
            results.append(res)
            status = res.outcome.upper()
            extra = f" err={res.error}" if res.error else ""
            print(
                f"  [{label}] {res.map_name} T{res.tactical_team_id} vs T{res.vanilla_team_id} "
                f"-> {status} ({res.wall_seconds:.1f}s) mod={res.mod_loaded_ok} banner={res.ab_banner_seen} "
                f"units={res.tactical_units}v{res.vanilla_units} "
                f"ext={res.tactical_extractors}v{res.vanilla_extractors} "
                f"cr={res.tactical_credits}v{res.vanilla_credits} "
                f"fit={match_fitness(res, max_wall_seconds):.3f}{extra}",
                flush=True,
            )

    summary = summarize_results(results, max_wall_seconds)
    return summary, results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run symmetric headless A/B evaluation matches.")
    parser.add_argument("--params", type=Path, default=None, help="JSON parameter file (default: v0.5 defaults)")
    parser.add_argument("--maps", nargs="+", default=DEFAULT_MAPS, help="List of skirmish .tmx map names")
    parser.add_argument("--workers", type=int, default=2, help="Parallel headless JVM workers")
    parser.add_argument("--speed", type=float, default=20.0, help="overrideDeltaSpeed multiplier")
    parser.add_argument("--max-wall", type=float, default=180.0, help="Max real-world seconds per match")
    parser.add_argument("--difficulty", type=int, default=1, help="AI difficulty (0=Med, 1=Hard, 2=VeryHard, 3=Impossible)")
    parser.add_argument("--vanilla-eco-mult", type=float, default=1.0, help="Benchmark-only enemy extractor income multiplier (e.g. 3.75 for Impossible)")
    parser.add_argument("--repeats", type=int, default=1, help="Number of paired repeats per map")
    parser.add_argument("--out", type=Path, default=Path("bench/results.jsonl"), help="Output JSONL log path")
    parser.add_argument("--label", type=str, default="eval", help="Label for this evaluation batch")
    args = parser.parse_args()

    params = load_params(args.params) if args.params else default_params()
    print(
        f"Evaluating '{args.label}' on {len(args.maps)} map(s) x 2 sides x {args.repeats} repeat(s) "
        f"(workers={args.workers}, speed={args.speed}, max_wall={args.max_wall}s, diff={args.difficulty}, van_eco={args.vanilla_eco_mult}x)"
    )
    summary, _ = evaluate_params(
        params,
        maps=args.maps,
        workers=args.workers,
        speed=args.speed,
        max_wall_seconds=args.max_wall,
        ai_difficulty=args.difficulty,
        vanilla_eco_mult=args.vanilla_eco_mult,
        repeats=args.repeats,
        out_jsonl=args.out,
        label=args.label,
    )
    print("\n=== Evaluation Summary ===")
    print(
        f"Valid: {summary['valid']}/{summary['total']} | "
        f"W/L/D/E: {summary['wins']}/{summary['losses']}/{summary['draws']}/{summary['errors']} | "
        f"WinRate: {summary['win_rate'] * 100:.1f}% | "
        f"AvgWinTime: {summary['avg_win_seconds']}s | "
        f"Score: {summary['score']:.4f}"
    )
    if args.out:
        print(f"Results appended to: {args.out}")


if __name__ == "__main__":
    main()
