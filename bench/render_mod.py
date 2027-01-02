"""Deterministic renderer for parameterized Tactical AI Overhaul mod directories."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from .params import clamp_params

_WITHIN_RANGE_RE = re.compile(r"withinRange\s*=\s*(\d+)")
_AI_FLAG_RE = re.compile(r"^((?:action_\d+_)?(?:ai_isHighPriority|ai_isDisabled)):\s*if\s+(.+)$")
_SECTION_RE = re.compile(r"^\[([^\]]+)\]$")


def _replace_once(text: str, pattern: str, repl: str, label: str) -> str:
    new_text, count = re.subn(pattern, repl, text, count=1, flags=re.MULTILINE)
    if count != 1:
        raise ValueError(f"Expected 1 match for {label} (pattern={pattern!r}), got {count}")
    return new_text


def _replace_exact_count(text: str, pattern: str, repl: str, expected: int, label: str) -> str:
    new_text, count = re.subn(pattern, repl, text, flags=re.MULTILINE)
    if count != expected:
        raise ValueError(f"Expected {expected} matches for {label} (pattern={pattern!r}), got {count}")
    return new_text


def _apply_params(dst_dir: Path, params: dict[str, int | float]) -> None:
    p = clamp_params(params)

    # 1. Economy extractor upgrades
    ext1 = dst_dir / "units" / "economy" / "extractor_t1.ini"
    t = ext1.read_text(encoding="utf-8")
    t = _replace_once(
        t,
        r"(^ai_isHighPriority:\s*if\s+self\.resource\.credits\s*>=\s*)\d+",
        rf"\g<1>{p['ext_t2_credits']}",
        "extractor_t1.ext_t2_credits",
    )
    ext1.write_text(t, encoding="utf-8")

    ext2 = dst_dir / "units" / "economy" / "extractor_t2.ini"
    t = ext2.read_text(encoding="utf-8")
    t = _replace_once(
        t,
        r"(^ai_isHighPriority:\s*if\s+self\.resource\.credits\s*>=\s*)\d+",
        rf"\g<1>{p['ext_t3_credits']}",
        "extractor_t2.ext_t3_credits",
    )
    ext2.write_text(t, encoding="utf-8")

    ext3 = dst_dir / "units" / "economy" / "extractor_t3.ini"
    oc_disable = max(4000, int(p["ext_oc_credits"]) - 500)
    t = ext3.read_text(encoding="utf-8")
    t = _replace_once(
        t,
        r"(^ai_isHighPriority:\s*if\s+numberOfUnitsInEnemyTeam\(withinRange=850,\s*lessThan=1\)\s+and\s+self\.resource\.credits\s*>=\s*)\d+",
        rf"\g<1>{p['ext_oc_credits']}",
        "extractor_t3.ext_oc_credits_high",
    )
    t = _replace_once(
        t,
        r"(^ai_isDisabled:\s*if\s+numberOfUnitsInEnemyTeam\(withinRange=850,\s*greaterThan=0\)\s+or\s+self\.resource\.credits\s*<\s*)\d+",
        rf"\g<1>{oc_disable}",
        "extractor_t3.ext_oc_credits_disable",
    )
    ext3.write_text(t, encoding="utf-8")

    # 2. Density expansion template
    expand = dst_dir / "templates" / "tac_ai_expand_density.template"
    t = expand.read_text(encoding="utf-8")
    expand_map = [
        ("tacQueueAirFactory", "expand_airfac_credits"),
        ("tacQueueMechFactoryT2", "expand_mechfac_credits"),
        ("tacQueueRepairBay", "expand_repbay_credits"),
        ("tacQueueLaserDef", "expand_laserdef_credits"),
        ("tacQueueExpFactory", "expand_expfac_credits"),
    ]
    for section, key in expand_map:
        t = _replace_once(
            t,
            rf"(\[hiddenAction_{section}\][\s\S]*?self\.resource\.credits\s*>=\s*)\d+",
            rf"\g<1>{p[key]}",
            f"expand.{key}",
        )
    t = _replace_once(
        t,
        r"(numberOfUnitsInTeam\(withTag='tac_prod_factory',\s*lessThan=)\d+(\))",
        rf"\g<1>{p['expand_max_prod_factories']}\g<2>",
        "expand.expand_max_prod_factories",
    )
    expand.write_text(t, encoding="utf-8")

    # 3. Retreat templates
    ret_land = dst_dir / "templates" / "tac_ai_retreat_land.template"
    t = ret_land.read_text(encoding="utf-8")
    t = _replace_once(
        t,
        r"(self\.hp\s*<\s*self\.maxHp\s*\*\s*)[0-9.]+",
        rf"\g<1>{p['retreat_land_hp']:.2f}",
        "retreat_land.hp",
    )
    t = _replace_once(
        t,
        r"(self\.hp\s*>=\s*self\.maxHp\s*\*\s*)[0-9.]+",
        rf"\g<1>{p['retreat_recover_hp']:.2f}",
        "retreat_land.recover",
    )
    ret_land.write_text(t, encoding="utf-8")

    ret_air = dst_dir / "templates" / "tac_ai_retreat_air.template"
    t = ret_air.read_text(encoding="utf-8")
    t = _replace_once(
        t,
        r"(self\.hp\s*<\s*self\.maxHp\s*\*\s*)[0-9.]+",
        rf"\g<1>{p['retreat_air_hp']:.2f}",
        "retreat_air.hp",
    )
    t = _replace_once(
        t,
        r"(self\.hp\s*>=\s*self\.maxHp\s*\*\s*)[0-9.]+",
        rf"\g<1>{p['retreat_recover_hp']:.2f}",
        "retreat_air.recover",
    )
    ret_air.write_text(t, encoding="utf-8")

    # 4. Focus-fire templates (all clamped <= 1000 by PARAM_SPECS)
    fh = dst_dir / "templates" / "tac_ai_focus_heavy.template"
    t = fh.read_text(encoding="utf-8")
    t = _replace_exact_count(
        t,
        r"(withTag='tac_hv_experimental',\s*withinRange=)\d+",
        rf"\g<1>{p['focus_range_heavy']}",
        3,
        "focus_heavy.withinRange",
    )
    t = _replace_once(
        t,
        r"(\[hiddenAction_tacFocusExperimental\][\s\S]*?addWaypoint_target_nearestUnit_maxRange:\s*)\d+",
        rf"\g<1>{p['focus_range_heavy']}",
        "focus_heavy.maxRange",
    )
    t = _replace_exact_count(
        t,
        r"(withTag='tac_hv_eco',\s*withinRange=)\d+",
        rf"\g<1>{p['focus_range_eco']}",
        1,
        "focus_eco.withinRange",
    )
    t = _replace_once(
        t,
        r"(\[hiddenAction_tacFocusEcoPush\][\s\S]*?addWaypoint_target_nearestUnit_maxRange:\s*)\d+",
        rf"\g<1>{p['focus_range_eco']}",
        "focus_eco.maxRange",
    )
    fh.write_text(t, encoding="utf-8")

    fa = dst_dir / "templates" / "tac_ai_focus_antiair.template"
    t = fa.read_text(encoding="utf-8")
    t = _replace_exact_count(
        t,
        r"(withTag='tac_hv_air',\s*withinRange=)\d+",
        rf"\g<1>{p['focus_range_antiair']}",
        1,
        "focus_antiair.withinRange",
    )
    t = _replace_once(
        t,
        r"(addWaypoint_target_nearestUnit_maxRange:\s*)\d+",
        rf"\g<1>{p['focus_range_antiair']}",
        "focus_antiair.maxRange",
    )
    fa.write_text(t, encoding="utf-8")

    fs = dst_dir / "templates" / "tac_ai_focus_antishield.template"
    t = fs.read_text(encoding="utf-8")
    t = _replace_exact_count(
        t,
        r"(withTag='tac_shielded',\s*withinRange=)\d+",
        rf"\g<1>{p['focus_range_antishield']}",
        2,
        "focus_antishield.shielded_withinRange",
    )
    t = _replace_once(
        t,
        r"(\[hiddenAction_tacFocusShielded\][\s\S]*?addWaypoint_target_nearestUnit_maxRange:\s*)\d+",
        rf"\g<1>{p['focus_range_antishield']}",
        "focus_antishield.shielded_maxRange",
    )
    t = _replace_once(
        t,
        r"(withTag='tac_hv_experimental',\s*withinRange=)\d+",
        rf"\g<1>{p['focus_range_antishield']}",
        "focus_antishield.exp_withinRange",
    )
    t = _replace_once(
        t,
        r"(\[hiddenAction_tacFocusExperimentalFallback\][\s\S]*?addWaypoint_target_nearestUnit_maxRange:\s*)\d+",
        rf"\g<1>{p['focus_range_antishield']}",
        "focus_antishield.exp_maxRange",
    )
    fs.write_text(t, encoding="utf-8")

    # 5. Late-game sweep & finish template
    sw = dst_dir / "templates" / "tac_ai_finish_sweep.template"
    t = sw.read_text(encoding="utf-8")
    t = _replace_once(
        t,
        r"(numberOfUnitsInEnemyTeam\(lessThan=)\d+(\))",
        rf"\g<1>{p['sweep_enemy_low']}\g<2>",
        "sweep.sweep_enemy_low",
    )
    t = _replace_once(
        t,
        r"(numberOfUnitsInTeam\(withTag='tac_combat',\s*greaterThan=)\d+(\))",
        rf"\g<1>{p['sweep_min_army']}\g<2>",
        "sweep.sweep_min_army",
    )
    sw.write_text(t, encoding="utf-8")

    # 6. Wave-rally deathball template
    wr = dst_dir / "templates" / "tac_ai_wave_rally.template"
    t = wr.read_text(encoding="utf-8")
    t = _replace_once(
        t,
        r"(numberOfUnitsInTeam\(withTag='tac_combat',\s*withinRange=420,\s*lessThan=)\d+(\))",
        rf"\g<1>{p['rally_cluster_min']}\g<2>",
        "rally.rally_cluster_min",
    )
    wr.write_text(t, encoding="utf-8")

    # 7. Mech macro reserve floor (T1 & T2)
    gun_reserve = int(p["mech_macro_reserve"])
    msl_reserve = gun_reserve + 200
    for tpl_name in ("tac_ai_mech_macro_t1.template", "tac_ai_mech_macro_t2.template"):
        mp = dst_dir / "templates" / tpl_name
        t = mp.read_text(encoding="utf-8")
        t = _replace_once(
            t,
            r"(\[hiddenAction_tacAutoQueueMechMissile\][\s\S]*?\(\(self\.resource\.credits\s*>=\s*)\d+",
            rf"\g<1>{msl_reserve}",
            f"{tpl_name}.mechMissile_reserve",
        )
        t = _replace_once(
            t,
            r"(\[hiddenAction_tacAutoQueueMechGun\][\s\S]*?\(\(self\.resource\.credits\s*>=\s*)\d+",
            rf"\g<1>{gun_reserve}",
            f"{tpl_name}.mechGun_reserve",
        )
        mp.write_text(t, encoding="utf-8")


def _apply_ab_isolation(dst_dir: Path, tactical_team_id: int) -> None:
    mod_info = (
        "[mod]\n"
        f"title: Tactical AI Overhaul [A/B Bench - Team{tactical_team_id} vs Vanilla]\n"
        f"description: Fair A/B benchmark build: only AI with teamId={tactical_team_id} uses Tactical AI logic; all other AI teams run pure vanilla behavior.\n"
        "minVersion: v1.15\n"
        "tags: ai, benchmark, testing\n"
    )
    (dst_dir / "mod-info.txt").write_text(mod_info, encoding="utf-8")

    for f in sorted(dst_dir.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in (".template", ".ini"):
            continue
        lines = f.read_text(encoding="utf-8").splitlines()
        out: list[str] = []
        in_ai_section = False

        for raw in lines:
            trimmed = raw.strip()
            m_sec = _SECTION_RE.match(trimmed)
            if m_sec:
                sec = m_sec.group(1).strip()
                if f.suffix.lower() == ".ini" and sec == "ai":
                    in_ai_section = True
                    continue
                in_ai_section = False

            if in_ai_section:
                continue

            line = raw
            if "self.isControlledByAI()" in line and "self.teamId()" not in line:
                line = line.replace(
                    "self.isControlledByAI()",
                    f"(self.isControlledByAI() and self.teamId() == {tactical_team_id})",
                )

            m_flag = _AI_FLAG_RE.match(line)
            if m_flag and "self.teamId()" not in line:
                k, expr = m_flag.group(1), m_flag.group(2).strip()
                line = f"{k}: if self.teamId() == {tactical_team_id} and ({expr})"

            out.append(line)

        f.write_text("\n".join(out) + "\n", encoding="utf-8")

    ext1 = dst_dir / "units" / "economy" / "extractor_t1.ini"
    banner = (
        "\n[hiddenAction_tacAbBanner]\n"
        f"autoTrigger: if self.isControlledByAI() and self.teamId() == {tactical_team_id} and not self.hasFlag(id=29)\n"
        "addResources: setFlag=29\n"
        "showMessageToAllPlayers: [A/B Bench] Tactical AI ACTIVE on TeamId=%{self.teamId()} (Other AI = Pure Vanilla)\n"
    )
    with ext1.open("a", encoding="utf-8") as fh:
        fh.write(banner)


def validate_mod_dir(mod_dir: Path) -> list[str]:
    """Fast static validation: withinRange <= 1000 and balanced parens on logic lines."""
    errors: list[str] = []
    for f in sorted(mod_dir.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in (".template", ".ini"):
            continue
        rel = f.relative_to(mod_dir)
        for lineno, line in enumerate(f.read_text(encoding="utf-8").splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            for m in _WITHIN_RANGE_RE.finditer(line):
                val = int(m.group(1))
                if val > 1000:
                    errors.append(f"{rel}:{lineno}: withinRange={val} exceeds engine cap 1000")
            if ":" in stripped and (
                "self." in stripped
                or "numberOfUnitsIn" in stripped
                or stripped.startswith(("autoTrigger:", "ai_isHighPriority:", "ai_isDisabled:"))
            ):
                if line.count("(") != line.count(")"):
                    errors.append(f"{rel}:{lineno}: unbalanced parentheses: {stripped}")
    return errors


def _apply_bench_vanilla_eco_mult(dst_dir: Path, tactical_team_id: int, vanilla_eco_mult: float) -> None:
    """Benchmark-only: grant enemy AI extractors extra income to simulate Impossible's 3.75x multiplier."""
    extra = vanilla_eco_mult - 1.0
    if extra <= 0.001:
        return
    # Exact vanilla generation_resources per 0.667s (40-frame default): T1=8, T2=12, T3=20.
    # Over a 2.0s cooldown (3 ticks), base incomes are exact integers: T1=24, T2=36, T3=60.
    # For 3.75x (extra=2.75), bonuses are exact whole numbers: T1=66, T2=99, T3=165 per 2s!
    extractor_rates_per_2s = {
        "extractor_t1.ini": 24.0,
        "extractor_t2.ini": 36.0,
        "extractor_t3.ini": 60.0,
        "extractor_t3_reinforced.ini": 60.0,
    }
    econ_dir = dst_dir / "units" / "economy"
    for fname, base_2s in extractor_rates_per_2s.items():
        path = econ_dir / fname
        if not path.exists():
            continue
        bonus = int(round(base_2s * extra))
        if bonus <= 0:
            continue
        block = (
            "\n[hiddenAction_benchVanillaEcoMult]\n"
            f"autoTrigger: if self.isControlledByAI() and self.completed and self.teamId() != {tactical_team_id}\n"
            "addActionCooldownTime: 2s\n"
            f"addResources: credits={bonus}\n"
        )
        with path.open("a", encoding="utf-8") as fh:
            fh.write(block)


def render_mod(
    mod_src_dir: str | Path,
    dst_dir: str | Path,
    params: dict[str, Any],
    tactical_team_id: int | None = None,
    vanilla_eco_mult: float = 1.0,
) -> Path:
    src = Path(mod_src_dir).resolve()
    dst = Path(dst_dir).resolve()
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

    _apply_params(dst, params)
    if tactical_team_id is not None:
        _apply_ab_isolation(dst, tactical_team_id)
        if vanilla_eco_mult > 1.001:
            _apply_bench_vanilla_eco_mult(dst, tactical_team_id, vanilla_eco_mult)

    errors = validate_mod_dir(dst)
    if errors:
        raise ValueError("Static validation failed:\n  " + "\n  ".join(errors))
    return dst
