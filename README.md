# MedShift AI

Can a pleural-effusion classifier trained on NIH chest radiographs identify the cases it is likely to get wrong at Stanford? This retrospective study measures discrimination, calibration and the error rate among images the model chooses to answer. The operating cutoff is fixed at approximately 90% coverage on NIH calibration patients.

Use the [master execution brief](docs/master-brief.md) for the frozen referral policies, milestone checklist, AI tutoring rules and portfolio deliverables. The primary and secondary operating points live in `evaluation.toml`, separate from the training signature. The revised report includes referral drift, missed positives per 1,000, AURC, subgroup outcomes, patient-bootstrap comparisons and inference cost.

[Technical report](docs/technical-report.md) · [Completion audit](docs/final-audit.md) · [30-day learning curriculum](docs/learning/README.md)

**Workflow** — Frontal image → grayscale resize and padding → ImageNet-pretrained DenseNet-121 → one logit → frozen binary and referral decisions → patient-clustered evaluation. The study compares ordinary confidence and head dropout at both frozen thresholds and matched workload.

```powershell
uv sync --locked
uv run --locked python -m pytest -q
uv run --locked python -m medshift smoke
uv run --locked python -m scripts.audit_nih
uv run --locked python -m scripts.replay_nih
```

The last two commands require local NIH run artifacts. The mock external interface uses synthetic data. A mirror’s presence does not establish research-use authorization. Study limitations include exact-image overlap across source partitions, report-derived source labels, and an external validation comparison pending authorized access.

## Faculty review and exploratory results

The duplicate-cleaned sensitivity analysis, ensemble comparison, model-only inference profiles and synthetic-shift results are documented in the technical report. Use the faculty-review package to reproduce the extensions and the advanced learning lab to defend them. [Faculty review](docs/faculty-review.md) · [Protocol](docs/exploratory-protocol.md) · [Advanced lab](docs/learning/exploratory-lab.md)

## Held-out NIH results

All three NIH seeds completed training, calibration and held-out evaluation. For the predeclared seed 17, the confidence rule targeting 10% referral on calibration patients referred 5,667 of 25,596 test images (22.14%). Among 19,929 accepted images, 2,175 predictions were incorrect. Of the 4,658 labeled positives, 2,091 were deferred and 1,500 were retained false negatives. An exploratory Kaggle-mirror evaluation is available below.

[NIH report and figures](docs/nih-results/report.md) · [All seeds and both operating points](docs/nih-results/referral-policy.csv) · [Patient-bootstrap intervals](docs/nih-results/referral-intervals.csv)

## Exploratory external evaluation

The existing three NIH checkpoints were evaluated unchanged on 200 frontal validation studies from a local Kaggle mirror labeled CheXpert-v1.0-small. Stanford authorization and official-release equivalence remain unverified. For seed 17, the frozen confidence rule referred **19.50%**, versus **22.14%** on held-out NIH. Its retained error at equal 90% coverage was **22.22%**, versus **14.88%** on NIH. The mirror run is exploratory, and the official-release comparison remains open. [External results, figures and reproduction commands](docs/chexpert-mirror-results/README.md)

## Run the offline demonstration

Use Python 3.12 and uv from the project directory. The lockfile selects CUDA 12.8 PyTorch on Windows x64 and CPU PyTorch on Linux x64. Initial dependency installation needs internet. After installation, the demonstration runs offline.

```powershell
uv sync --locked
uv run --locked python -m pytest -q
uv run --locked python -m medshift smoke
```

Read the [verified synthetic example](docs/synthetic-example/report.md) or open the regenerated `runs/smoke/report-nih-chexpert/report.md`. The demo generates rectangles with a predictable position, changes that relationship for a subset of the simulated external population, and trains a small CNN on CPU. The three seeds run through the same split, inference, calibration, deferral and reporting code used by the real study. The synthetic settings use five dropout draws and 50 bootstrap samples for speed. Rebuild the demo report from predictions with `uv run --locked python -m medshift --config runs/smoke/study.toml report`.

## Run the real study

1. Obtain NIH ChestX-ray14. The PowerShell command below fetches the NIH Clinical Center release from its public Kaggle mirror, resumes interrupted transfers and stores the approximately 45 GB ZIP under `data/nih`. Allow space for the download, resized images and checkpoints. Alternatively place the original metadata CSV, official `test_list.txt`, and extracted PNGs or original image tarballs under `data/nih`. The preparer caches grayscale 224 × 224 PNGs directly from these inputs. [NIH release](https://nihcc.box.com/v/ChestXray-NIHCC) · [NIH Kaggle release](https://www.kaggle.com/datasets/nih-chest-xrays/data)
2. Obtain the original CheXpert small release through Stanford's research access process. Place `valid.csv` and its `valid/` image tree in `data/CheXpert-v1.0-small`. Roots, output path and all study parameters live in `study.toml`. For a different experiment, use a separate config and output root. [Stanford AIMI dataset](https://aimi.stanford.edu/datasets/chexpert-chest-x-rays)
3. Run the source arm. It validates input, checks that DenseNet can overfit 16 training images, times one full epoch, then runs three seeds, calibration, held-out NIH inference and reporting. The pretrained weights are downloaded on first use. Omit `-Fetch` when using an existing local release.

```powershell
.\scripts\run-source.ps1 -Fetch
```

4. Once Stanford access is ready, add the external cohort and rebuild the combined report.

```powershell
uv run --locked python -m medshift prepare --cohort chexpert
uv run --locked python -m medshift evaluate --cohort chexpert
uv run --locked python -m medshift report
```

### Individual commands

| Command following `python -m medshift` | Result |
| --- | --- |
| `prepare --cohort nih` | Integrity-checked image cache, disjoint patient manifest, exclusions, prevalence and view counts |
| `train --pilot` | Tiny-cohort overfit check in a separate checkpoint directory |
| `train --seed 17 --through-epoch 1` | One full epoch with validation, memory and timing measurements |
| `train` | Complete all configured seeds, resuming at the last saved epoch |
| `calibrate` | Temperature, confidence and dropout cutoffs, calibration predictions and environment record for each seed |
| `evaluate --cohort nih` | Held-out predictions, checkpoint and manifest provenance |
| `report --cohort nih` | Source-only analysis while external access is pending |
| `report` | Combined analysis generated entirely from saved predictions, rules, histories and cohort audits |

For an interim report from a completed seed, run `report --cohort nih --seed 17`. It writes a separate seed-specific directory.

Pass `--config PATH` before the command. `train`, `calibrate` and `evaluate` accept `--seed`. Run one writer per output directory. A checkpoint is saved after each complete epoch. Training checks the study settings and NIH manifest before resuming. Re-running completed training reuses the completed run. The report verifies prediction and rules-file hashes for each selected cohort.

## Verified on this machine

The source metadata contains 112,120 eligible frontal images from 30,805 patients. The official test patients are disjoint from development. The split seed is 2026.

| NIH partition | Patients | Images | Labeled positive |
| --- | ---: | ---: | ---: |
| Training | 22,406 | 68,744 | 6,837 |
| Validation | 2,801 | 8,807 | 890 |
| Calibration | 2,801 | 8,973 | 932 |
| Held-out test | 2,797 | 25,596 | 4,658 |

A preliminary CUDA pilot used eight positive and eight negative images from the training partition. DenseNet reached training loss 0.122 in five updates on the RTX 4070 Laptop GPU. This checks the data and gradient path. Held-out evaluation supplies the performance estimates.

## How to read the study

```mermaid
flowchart LR
  NIH[NIH frontal images] --> T[Training patients]
  NIH --> V[Validation patients]
  NIH --> C[Calibration patients]
  NIH --> H[Official test patients]
  T --> M[DenseNet]
  V --> M
  M --> F[Frozen classifier and deferral rules]
  C --> F
  F --> E[Held-out evaluation]
  H --> E
  S[Stanford validation studies] --> E
```

**Data.** Each NIH image containing the exact finding token `Effusion` is positive. Other documented findings remain eligible as negatives. The official test list stays held out. The remaining patients are stratified by ever-positive status across training, validation and calibration. The external cohort uses the lexically first eligible frontal image per study with an explicit binary pleural-effusion label. Cohort audits count uncertain, missing, and additional views. Images in the same patient can be correlated.

**Training.** DenseNet-121 starts with ImageNet weights. Each image retains its aspect ratio, is padded, repeated over three channels, then ImageNet-normalized. A dropout layer precedes the binary classifier. Training uses AdamW, unweighted binary cross-entropy, a 16-image effective batch, and mixed precision on CUDA. Validation average precision chooses the checkpoint, with up to 12 epochs and patience three. CUDA memory failures retry from the last completed epoch at a smaller physical batch.

**Inference.** A temperature fitted by minimizing calibration negative log-likelihood rescales the deterministic logit. The estimated temperature is constrained to exp(−6) through exp(6) for numerical stability. Compare its probabilities with the raw probabilities and the training prevalence. The model always uses the deterministic logit sign for its binary decision. Ordinary confidence ranks by distance of raw probability from 0.5. MC dropout ranks by increasing probability standard deviation over 20 head passes with fixed features and frozen batch normalization. Each rule accepts all observations tied at its cutoff. Matched 90% coverage in the report interpolates error counts within ties.

**Evidence.** Start with the headline counts and `decisions.csv`. They expose how much coverage changed, how many accepted answers were wrong and how many positives were deferred. Read `scores.csv` for AUROC, average precision, Brier, NLL and ten-bin ECE. Inspect the bin counts alongside the reliability diagram. `intervals.csv` gives 95% patient-bootstrap intervals for seed 17 and includes paired method differences and valid-draw counts. `seed-summary.csv` reports variation across training runs. `error-review.csv` lists reproducibly sampled examples for local review. Treat differences in site, projection, prevalence and labeling as possible explanations, and interpret them within the precision of this retrospective sample.

## Learning plan for working together

Use the [milestone study workbook](docs/study-workbook.md) to record your own predictions and test them against the pipeline.

Use the existing implementation as a reference you can run whenever you want feedback. For each milestone, pick one small part to build in a scratch file or notebook. Start with a prediction, write your version, test it on an example you understand, then compare it with the reference. You own the experiment choices and the interpretation of the results. Codex can handle setup, long runs and repetitive plumbing.

| Milestone | Your hands-on work | How to tell you understand it |
| --- | --- | --- |
| 1. Define the cohort | Inspect ten NIH metadata rows. Write a function that recognizes the exact effusion label. Use two images from one patient to illustrate a bad split. | Explain in your own words what a negative label means and how an image-level split can inflate a test result. |
| 2. Trace one training step | Follow one image through resize, tensor, logit, probability and loss. Write the forward pass, loss, backward pass and optimizer update for one batch. | Predict what happens when you skip the optimizer update, then check a model weight before and after. |
| 3. Evaluate a classifier | Choose four labeled predictions. Calculate the confusion matrix, sensitivity and specificity by hand. Change the threshold and predict which counts move. | Match your numbers in code and explain why training prevalence is a meaningful baseline. |
| 4. Calibrate confidence | Apply two positive temperatures to the same logits. Calculate one Brier score by hand and draw the expected change in probabilities. | Explain why the ranking stays fixed and why fitting the temperature on test patients would compromise the study. |
| 5. Decide when to defer | Sort ten cases by uncertainty, defer two, and count accepted errors and deferred positives. Choose a cutoff on source data and write down your prediction for Stanford before viewing external results. | Explain the difference between carrying a fixed cutoff across hospitals and comparing methods at equal coverage. |
| 6. Defend the finding | Draft the headline result and one limitation yourself. Trace both to a table or figure. Explain why resampling whole patients matters. | Give a three-minute walkthrough and answer what evidence would change your conclusion. If external access is pending, identify exactly which claim remains open. |

**How each session works.** Start with one question and a 20–30 minute task. Codex asks for your prediction and gives you the input, expected output format and a small test. You make the first attempt on the learning task. If you get stuck, ask for a hint, a smaller example, or a worked solution. After a worked example, try a fresh case independently. End by writing three short lines in your own words about what you expected, what happened and what explains the difference.

**First session.** Open the NIH metadata CSV and inspect the finding strings for ten images. Pick one with multiple findings and one without effusion. Before looking at the loader, write down the rule you would use to label both. Bring those two strings and your proposed rule to the chat. We will test your rule together before moving on to patient splits.

## Research artifacts and attribution

The code, configuration, lockfile and tests form the reproducible repository. `data/` and `runs/` hold local datasets, patient-level artifacts and checkpoints outside version control. Review dataset terms before sharing case examples. The scientific result requires measurements on the real held-out cohorts. The synthetic report demonstrates software behavior.

NIH Clinical Center supplied the source images. Cite Wang et al., *ChestX-ray8: Hospital-scale Chest X-ray Database and Benchmarks*, CVPR 2017. Cite Irvin et al., *CheXpert: A Large Chest Radiograph Dataset with Uncertainty Labels and Expert Comparison*, AAAI 2019. Calibration follows Guo et al., and the dropout comparison follows Gal and Ghahramani. [NIH data and attribution](https://docs.cloud.google.com/healthcare-api/docs/resources/public-datasets/nih-chest) · [CheXpert](https://doi.org/10.71718/y7pj-4v93) · [Temperature scaling](https://proceedings.mlr.press/v70/guo17a.html) · [MC dropout](https://proceedings.mlr.press/v48/gal16.html)


## NIH research audit

Exact source-image matches connected training to three NIH test images and one calibration image despite disjoint patient IDs. Excluding those three test images preserved the method ordering at both workloads across all three seeds. The [audit](docs/nih-audit.md) traces the source workload drift and reproducibility checks. The [working manuscript](docs/manuscript-draft.md) contains the evidence-backed draft and the open external question. The [defense session](docs/study-workbook.md) leaves the student's calculations and external prediction open.
