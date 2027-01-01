"""Evolutionary parameter optimizer backed by real headless Rusted Warfare matches."""

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path
from typing import Any

from .eval_runner import DEFAULT_MAPS, evaluate_params
from .params import default_params, diff_params, load_params, mutate_params, save_params


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False) + "\n")


def _load_history(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        rows.append(json.loads(ln))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Optimize Tactical AI Overhaul parameters via headless A/B search.")
    parser.add_argument("--generations", type=int, default=5, help="Number of evolutionary generations after gen 0")
    parser.add_argument("--pop-size", type=int, default=4, help="Candidates evaluated per generation")
    parser.add_argument("--workers", type=int, default=2, help="Parallel headless JVM workers")
    parser.add_argument("--maps", nargs="+", default=DEFAULT_MAPS, help="List of skirmish .tmx map names")
    parser.add_argument("--speed", type=float, default=20.0, help="overrideDeltaSpeed multiplier")
    parser.add_argument("--max-wall", type=float, default=180.0, help="Max real-world seconds per match")
    parser.add_argument("--difficulty", type=int, default=1, help="AI difficulty (0=Med, 1=Hard, 2=VeryHard, 3=Impossible)")
    parser.add_argument("--vanilla-eco-mult", type=float, default=1.0, help="Benchmark-only enemy extractor income multiplier (e.g. 3.75)")
    parser.add_argument("--repeats", type=int, default=1, help="Paired repeats per map")
    parser.add_argument("--seed", type=int, default=42, help="RNG seed")
    parser.add_argument("--history", type=Path, default=Path("bench/opt_history.jsonl"), help="Optimization log JSONL")
    parser.add_argument("--results", type=Path, default=Path("bench/results.jsonl"), help="Per-match log JSONL")
    parser.add_argument("--best-out", type=Path, default=Path("bench/best_params.json"), help="Best params output JSON")
    parser.add_argument("--resume", action="store_true", help="Resume from existing history/best_params.json")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    baseline_params = default_params()
    baseline_summary: dict[str, Any] | None = None
    best_params = dict(baseline_params)
    best_summary: dict[str, Any] | None = None
    start_gen = 1

    if args.resume and args.history.exists():
        hist = _load_history(args.history)
        if hist:
            baseline_row = next((r for r in hist if r.get("generation") == 0), hist[0])
            baseline_summary = baseline_row["summary"]
            best_row = max(hist, key=lambda r: (r["summary"]["score"], r["summary"]["win_rate"]))
            best_params = load_params(args.best_out) if args.best_out.exists() else best_row["params"]
            best_summary = best_row["summary"]
            start_gen = max(int(r.get("generation", 0)) for r in hist) + 1
            print(
                f"Resuming from generation {start_gen} | best score={best_summary['score']:.4f} "
                f"win_rate={best_summary['win_rate'] * 100:.1f}%"
            )

    if baseline_summary is None:
        print("=== Generation 0: Baseline (v0.5 defaults) ===")
        baseline_summary, _ = evaluate_params(
            baseline_params,
            maps=args.maps,
            workers=args.workers,
            speed=args.speed,
            max_wall_seconds=args.max_wall,
            ai_difficulty=args.difficulty,
            vanilla_eco_mult=args.vanilla_eco_mult,
            repeats=args.repeats,
            out_jsonl=args.results,
            label="gen0_baseline",
        )
        best_params = dict(baseline_params)
        best_summary = dict(baseline_summary)
        rec = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "generation": 0,
            "candidate": 0,
            "label": "gen0_baseline",
            "params": baseline_params,
            "summary": baseline_summary,
        }
        _append_jsonl(args.history, rec)
        save_params(best_params, args.best_out, metadata={"generation": 0, "summary": best_summary})
        print(
            f"Baseline score={baseline_summary['score']:.4f} "
            f"win_rate={baseline_summary['win_rate'] * 100:.1f}% "
            f"W/L/D/E={baseline_summary['wins']}/{baseline_summary['losses']}/"
            f"{baseline_summary['draws']}/{baseline_summary['errors']}\n"
        )

    assert best_summary is not None
    elite_pool: list[tuple[dict[str, Any], dict[str, Any]]] = [(best_params, best_summary)]

    for gen in range(start_gen, start_gen + args.generations):
        # Decay mutation scale smoothly from 1.0 -> 0.45
        progress = (gen - start_gen) / max(1, args.generations - 1) if args.generations > 1 else 0.0
        scale = 1.0 - 0.55 * progress
        print(f"=== Generation {gen} (mutation scale={scale:.2f}, pop={args.pop_size}) ===")
        gen_candidates: list[tuple[dict[str, Any], dict[str, Any]]] = []

        for cid in range(args.pop_size):
            parent_params, _ = elite_pool[cid % len(elite_pool)]
            cand_params = mutate_params(parent_params, rng, scale=scale)
            label = f"gen{gen}_c{cid}"
            summary, _ = evaluate_params(
                cand_params,
                maps=args.maps,
                workers=args.workers,
                speed=args.speed,
                max_wall_seconds=args.max_wall,
                ai_difficulty=args.difficulty,
                vanilla_eco_mult=args.vanilla_eco_mult,
                repeats=args.repeats,
                out_jsonl=args.results,
                label=label,
            )
            _append_jsonl(
                args.history,
                {
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "generation": gen,
                    "candidate": cid,
                    "label": label,
                    "params": cand_params,
                    "summary": summary,
                },
            )
            print(
                f"  -> {label}: score={summary['score']:.4f} "
                f"win_rate={summary['win_rate'] * 100:.1f}% "
                f"W/L/D/E={summary['wins']}/{summary['losses']}/{summary['draws']}/{summary['errors']}",
                flush=True,
            )
            gen_candidates.append((cand_params, summary))
            if (summary["score"], summary["win_rate"]) > (best_summary["score"], best_summary["win_rate"]):
                best_params = dict(cand_params)
                best_summary = dict(summary)
                save_params(
                    best_params,
                    args.best_out,
                    metadata={"generation": gen, "candidate": cid, "summary": best_summary},
                )
                print(f"  *** NEW BEST saved to {args.best_out} (score={best_summary['score']:.4f}) ***", flush=True)

        combined = elite_pool + gen_candidates
        combined.sort(key=lambda item: (item[1]["score"], item[1]["win_rate"]), reverse=True)
        elite_pool = combined[:2]
        print()

    print("=== Optimization Complete: Baseline vs Best ===")
    print(
        f"Baseline : score={baseline_summary['score']:.4f} | win_rate={baseline_summary['win_rate'] * 100:.1f}% | "
        f"W/L/D/E={baseline_summary['wins']}/{baseline_summary['losses']}/{baseline_summary['draws']}/{baseline_summary['errors']}"
    )
    print(
        f"Best     : score={best_summary['score']:.4f} | win_rate={best_summary['win_rate'] * 100:.1f}% | "
        f"W/L/D/E={best_summary['wins']}/{best_summary['losses']}/{best_summary['draws']}/{best_summary['errors']}"
    )
    changes = diff_params(baseline_params, best_params)
    if changes:
        print("\nChanged parameters:")
        for k, (old_v, new_v) in changes.items():
            print(f"  {k}: {old_v} -> {new_v}")
    else:
        print("\nNo parameter beat baseline.")
    print(f"\nBest params file: {args.best_out}")


if __name__ == "__main__":
    main()
