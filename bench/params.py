"""Parameter specification and evolutionary mutation helpers for Tactical AI Overhaul."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ParamSpec:
    name: str
    kind: str  # "int" or "float"
    default: int | float
    low: int | float
    high: int | float
    sigma: float


# Defaults match current v0.5 mod/ values exactly.
PARAM_SPECS: list[ParamSpec] = [
    # Economy extractor upgrade thresholds (extractor_t1/t2/t3.ini)
    ParamSpec("ext_t2_credits", "int", 2292, 800, 3200, 350),
    ParamSpec("ext_t3_credits", "int", 3542, 2800, 7500, 650),
    ParamSpec("ext_oc_credits", "int", 7277, 5500, 14000, 1200),
    # Base density expansion thresholds (tac_ai_expand_density.template)
    ParamSpec("expand_airfac_credits", "int", 1881, 1200, 5000, 500),
    ParamSpec("expand_mechfac_credits", "int", 7477, 4000, 11000, 1000),
    ParamSpec("expand_repbay_credits", "int", 2443, 1800, 6000, 600),
    ParamSpec("expand_laserdef_credits", "int", 2353, 1500, 5500, 550),
    ParamSpec("expand_expfac_credits", "int", 11512, 9000, 20000, 1500),
    ParamSpec("expand_max_prod_factories", "int", 4, 2, 8, 1.0),
    # VIP retreat HP ratios (tac_ai_retreat_land/air.template)
    ParamSpec("retreat_land_hp", "float", 0.42, 0.15, 0.55, 0.06),
    ParamSpec("retreat_air_hp", "float", 0.49, 0.18, 0.58, 0.06),
    ParamSpec("retreat_recover_hp", "float", 0.83, 0.65, 0.95, 0.05),
    # Focus-fire detection/engagement ranges (hard engine cap: withinRange <= 1000)
    ParamSpec("focus_range_heavy", "int", 691, 420, 900, 70),
    ParamSpec("focus_range_eco", "int", 639, 400, 900, 70),
    ParamSpec("focus_range_antiair", "int", 702, 420, 900, 70),
    ParamSpec("focus_range_antishield", "int", 605, 400, 900, 70),
    # Late-game sweep & finish triggers (tac_ai_finish_sweep.template)
    ParamSpec("sweep_min_army", "int", 10, 4, 24, 3.0),
    ParamSpec("sweep_enemy_low", "int", 27, 10, 45, 5.0),
    # Wave-rally deathball regrouping (tac_ai_wave_rally.template)
    ParamSpec("rally_cluster_min", "int", 6, 3, 12, 2.0),
    # Mech macro reserve floor (tac_ai_mech_macro_t1/t2.template)
    ParamSpec("mech_macro_reserve", "int", 2600, 1600, 4800, 500),
]

SPEC_BY_NAME: dict[str, ParamSpec] = {s.name: s for s in PARAM_SPECS}


def default_params() -> dict[str, int | float]:
    return {s.name: s.default for s in PARAM_SPECS}


def clamp_params(params: dict[str, Any]) -> dict[str, int | float]:
    out: dict[str, int | float] = {}
    for spec in PARAM_SPECS:
        raw = params.get(spec.name, spec.default)
        val = max(float(spec.low), min(float(spec.high), float(raw)))
        if spec.kind == "int":
            out[spec.name] = int(round(val))
        else:
            out[spec.name] = round(val, 2)
    # Keep recovery threshold comfortably above retreat triggers
    min_recover = round(max(out["retreat_land_hp"], out["retreat_air_hp"]) + 0.15, 2)
    if out["retreat_recover_hp"] < min_recover:
        out["retreat_recover_hp"] = min(0.95, min_recover)
    return out


def mutate_params(
    params: dict[str, Any],
    rng: random.Random,
    scale: float = 1.0,
    mutation_prob: float = 0.45,
) -> dict[str, int | float]:
    base = clamp_params(params)
    candidate = dict(base)
    mutated_any = False

    for spec in PARAM_SPECS:
        if rng.random() > mutation_prob:
            continue
        mutated_any = True
        delta = rng.gauss(0.0, spec.sigma * scale)
        if spec.kind == "int":
            new_val = int(round(base[spec.name] + delta))
            if new_val == base[spec.name]:
                step = max(1, int(round(spec.sigma * 0.5 * scale)))
                new_val += rng.choice([-step, step])
            candidate[spec.name] = new_val
        else:
            candidate[spec.name] = round(float(base[spec.name]) + delta, 2)

    if not mutated_any:
        spec = rng.choice(PARAM_SPECS)
        delta = rng.choice([-1.0, 1.0]) * spec.sigma * scale
        candidate[spec.name] = float(base[spec.name]) + delta

    return clamp_params(candidate)


def load_params(path: str | Path) -> dict[str, int | float]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "params" in data and isinstance(data["params"], dict):
        data = data["params"]
    return clamp_params(data)


def save_params(params: dict[str, Any], path: str | Path, metadata: dict[str, Any] | None = None) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = dict(clamp_params(params))
    if metadata is not None:
        payload = {"params": payload, "metadata": metadata}
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def diff_params(base: dict[str, Any], other: dict[str, Any]) -> dict[str, tuple[Any, Any]]:
    b = clamp_params(base)
    o = clamp_params(other)
    return {s.name: (b[s.name], o[s.name]) for s in PARAM_SPECS if b[s.name] != o[s.name]}
