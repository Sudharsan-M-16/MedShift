# MedShift faculty review package

## Research question and reading order

Can a source-defined uncertainty referral policy preserve its workload and retained-error profile on held-out imaging data? Begin with the [technical report](technical-report.md), then read the [evidence ledger](final-audit.md), [exploratory protocol](exploratory-protocol.md) and [NIH audit](nih-audit.md). The original result showed referral rising from 10.00% to 22.14% at the frozen seed-17 confidence cutoff. The original three-seed matched-workload comparison favored confidence over head-only dropout.

## Review questions

1. Does reporting both a frozen cutoff and a matched workload isolate the operational and ranking questions clearly?
2. Are the duplicate exclusions and residual near-duplicate risk represented accurately?
3. Is the distinction between the original analysis, duplicate-cleaned sensitivity, ensemble analysis and synthetic perturbation clear?
4. Are the patient-bootstrap estimates framed as conditional on the fitted model and rule?
5. What additional validation would justify a generalization claim?

## Reproduction

From a checkout with local source artifacts, run:

```powershell
uv sync --locked
uv run --locked python -m pytest -q
uv run --locked python -m medshift smoke
uv run --locked python -m scripts.audit_nih
uv run --locked python -m scripts.replay_nih
uv run --locked python -m scripts.explore_nih
uv run --locked python -m scripts.plot_exploratory
```

The extension reads three trained checkpoints. The local provenance record tracks input and output hashes, run revision, software, GPU and elapsed time. Measurements can vary with GPU scheduling. The public-facing report contains aggregate results. Keep archived inputs, checkpoints, manifests and case-level artifacts local. This is an undergraduate technical research package awaiting faculty and peer review.
