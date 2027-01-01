"""Apply optimized parameters from a JSON file directly back into production mod/."""

from __future__ import annotations

import argparse
import shutil
import tempfile
from pathlib import Path

from .params import default_params, diff_params, load_params
from .render_mod import render_mod, validate_mod_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply tuned parameters JSON into mod/ (production mode).")
    parser.add_argument("params_json", type=Path, help="Path to tuned parameters JSON (e.g. bench/best_params.json)")
    parser.add_argument("--mod-dir", type=Path, default=Path("mod"), help="Target production mod directory")
    args = parser.parse_args()

    mod_dir = args.mod_dir.resolve()
    params = load_params(args.params_json)

    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / "mod_staged"
        render_mod(mod_dir, staged, params, tactical_team_id=None)
        errors = validate_mod_dir(staged)
        if errors:
            raise SystemExit("Validation failed:\n  " + "\n  ".join(errors))
        # Overwrite mod_dir files atomically per file
        for src_file in staged.rglob("*"):
            if not src_file.is_file():
                continue
            rel = src_file.relative_to(staged)
            dst_file = mod_dir / rel
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dst_file)

    changes = diff_params(default_params(), params)
    print(f"Applied parameters from {args.params_json} to {mod_dir} (0 validation errors).")
    if changes:
        print("Diff vs v0.5 baseline:")
        for k, (old_v, new_v) in changes.items():
            print(f"  {k}: {old_v} -> {new_v}")


if __name__ == "__main__":
    main()
