"""Command-line interface for the frozen source-to-target experiment."""

import argparse
from pathlib import Path

from .io import configure


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m medshift")
    parser.add_argument("--config", default="study.toml")
    sub = parser.add_subparsers(dest="stage", required=True)
    smoke = sub.add_parser("smoke", help="Run the complete synthetic CPU study")
    smoke.add_argument("--output", type=Path, default=Path("runs/smoke"))
    for stage in ("prepare", "train", "calibrate", "evaluate", "report"):
        cmd = sub.add_parser(stage)
        if stage in ("prepare", "evaluate", "report"):
            cmd.add_argument(
                "--cohort", choices=["nih", "chexpert", "both"], default="both"
            )
        if stage in ("train", "calibrate", "evaluate", "report"):
            cmd.add_argument("--seed", type=int)
        if stage == "train":
            cmd.add_argument("--pilot", action="store_true")
            cmd.add_argument(
                "--through-epoch",
                type=int,
                help="Stop after this epoch and retain a resumable checkpoint",
            )
    args = parser.parse_args(argv)
    cfg = configure(args.config)
    from .data import prepare, synthetic
    from .model import fit
    from .report import report
    from .study import calibrate, evaluate

    if args.stage == "smoke":
        import torch

        torch.set_num_threads(2)
        out = args.output.resolve()
        if (
            out == cfg["output"].resolve()
            or (out / "nih.csv").exists()
            and not (out / ".synthetic").exists()
        ):
            parser.error("Choose a separate synthetic output directory")
        out.mkdir(parents=True, exist_ok=True)
        (out / ".synthetic").touch()
        cfg.update(
            output=out,
            nih=out / "inputs" / "nih",
            chexpert=out / "inputs" / "chexpert",
            synthetic=True,
            size=32,
            batch=16,
            epochs=4,
            patience=3,
            lr=0.01,
            passes=5,
            bootstrap=50,
        )
        import json

        profile = dict(cfg, output=".", nih="inputs/nih", chexpert="inputs/chexpert")
        text = "[study]\n" + "\n".join(
            f"{key} = {json.dumps(value)}" for key, value in profile.items()
        )
        (out / "study.toml").write_text(text + "\n", encoding="utf8")
        synthetic(cfg)
        for name in ("nih", "chexpert"):
            prepare(cfg, name)
        for seed in cfg["seeds"]:
            fit(cfg, seed)
            calibrate(cfg, seed)
            for name in ("nih", "chexpert"):
                evaluate(cfg, seed, name)
        report(cfg, ["nih", "chexpert"])
        return
    selected = getattr(args, "cohort", "both")
    cohorts = ["nih", "chexpert"] if selected == "both" else [selected]
    seed = getattr(args, "seed", None)
    if seed is not None and seed not in cfg["seeds"]:
        parser.error("Seed must be listed in the study configuration")
    seeds = cfg["seeds"] if seed is None else [seed]
    if args.stage == "prepare":
        for name in cohorts:
            prepare(cfg, name)
    elif args.stage == "report":
        report(cfg, cohorts, only_seed=seed)
    elif args.stage == "train" and args.pilot:
        fit(cfg, seeds[0], pilot=True)
    else:
        for seed in seeds:
            if args.stage == "train":
                fit(cfg, seed, epoch_limit=args.through_epoch)
            elif args.stage == "calibrate":
                calibrate(cfg, seed)
            else:
                for name in cohorts:
                    evaluate(cfg, seed, name)


if __name__ == "__main__":
    main()
