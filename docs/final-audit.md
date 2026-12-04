# MedShift completion and release audit

| Requirement | Evidence and disposition |
|---|---|
| Reproducible source cohort and label mapping | Official NIH test list, AP/PA images, exact Effusion token, split seed 2026. All 112,120 manifest rows matched source labels and views. |
| Patient separation and content leakage | Patient IDs disjoint. Four exact-content groups cross partitions (three test images and one calibration image match training). Excluding those three test images left headline error counts and method ordering intact. Calibration overlap remains in the original fit. Near-duplicates and cross-site identity overlap are unresolved. |
| Preprocessing | Both adapters share aspect-preserving grayscale resize and padding to 224. Dataset loader replicates grayscale and normalizes channels. Acquisition, JPEG compression and padding can leave domain cues. |
| Model and optimization | ImageNet DenseNet-121, one logit, head dropout 0.2, AdamW, binary cross-entropy, effective batch 16. Selected epochs 2, 4, 2 for seeds 17, 29, 43. Three seeds share one split. |
| Calibration and frozen thresholds | Separate NIH calibration rows, hashed artifacts and checkpoints, temperature fitted by NLL. Independently checked stationary condition, cutoff ranks and ties. Class threshold is logit zero. |
| Uncertainty and referral | Deterministic confidence and 20 stochastic head passes with fixed encoder features and frozen batch normalization. 90% and 80% calibration targets, frozen transfer and retrospective matched workload. Entropy follows the same binary confidence ordering. |
| Baselines, discrimination and calibration | Source prevalence baseline, AUROC, AP, confusion counts, Brier, NLL, ten-bin ECE and reliability plots. |
| Statistics | 2,000 clustered patient resamples for headline seed, method pairing within sites, independent draws across sites in the evaluator. Frozen-fit conditional intervals omit threshold-fitting uncertainty. Seeds are not independent cohorts. |
| Workload, ranking and compute | Both operating points, AURC, random expected retained risk, false negatives per 1,000, AP/PA summaries and model-only timing. Timing is hardware-dependent. |
| External cohort | Local Kaggle-mirror validation CSV describes 234 images from 200 patients. All referenced images passed image verification. 32 lateral images and two extra frontal images were excluded. Nominal eligible set has 200 studies, 64 positives, 169 AP and 31 PA. No uncertain or missing effusion labels in the frontal rows. These checks establish local structural consistency. Provenance equivalence and research-use authorization remain unresolved. CSV SHA-256: aa43403f7bb183a35ae3bb9152896c1fe9a5b297635e0b541e363b776830ec4a. |
| External performance and sensitivity | Exploratory evaluation completed on the existing Kaggle mirror with the original three checkpoints and thresholds. No uncertain labels were found in the evaluated frontal cohort. Official equivalence and Stanford authorization are unverified. No dated forecast was recorded. |
| Future extensions | The exploratory three-checkpoint ensemble, corruption study, profiles and subgroup sensitivity are complete. Multi-finding prediction and additional datasets remain outside the primary comparison. |
| Release | Track only code, text and aggregate plots/tables. The mirror folder is ignored along with raw data, run directories and checkpoints. GitHub remains private. |

The NIH study supports workload drift within the source release, plus better matched-workload ranking for confidence than for this implementation of head dropout on the observed splits. Attribution to a hospital effect and the external-transfer hypothesis require external outcomes. See the [detailed NIH audit](nih-audit.md) and [technical report](technical-report.md).

## Completion checklist

- [x] Verify NIH source labels, prediction alignment, checkpoints, temperatures and frozen referral rules.
- [x] Recalculate NIH workload drift and compare all three seeds at both workloads.
- [x] Inspect local mirror cohort structure and exclude its files from version control.
- [x] Document study methods, limitations, and current evidence.
- [x] Provide a repository-specific learning and defense curriculum.
- [ ] Establish authorized CheXpert data access and record the student forecast.
- [x] Generate exploratory mirror results and add the two-cohort comparison to the report.


## Verification record

- Eleven automated tests passed. The fresh synthetic run generated 33 report files.
- The current NIH replay regenerated 24 report files byte-for-byte and checked all 15 published aggregate artifacts. Earlier snapshot differences are documented in the [NIH audit](nih-audit.md).
- The mock external CLI passed using the three real frozen checkpoints and synthetic images, including an uncertain-only study. This verifies integration and threshold provenance.
- The final trained artifacts and numerical results remain the existing NIH study. The completed technical report is an undergraduate portfolio document. External scientific conclusions and peer review remain pending.

## Extension checklist

- [x] Refit NIH-only temperatures and thresholds after excluding training-matching calibration and test images.
- [x] Compare head dropout, deterministic confidence, random referral in expectation and a three-checkpoint ensemble.
- [x] Profile synchronized batch latency and run the predetermined perturbation and pass-count experiments.
- [x] Publish aggregate results, figures, conditional patient intervals and faculty-review materials.
- [ ] Resolve official-release equivalence and research-use authorization for any formal external analysis. The mirror outcomes have already been inspected.
- [ ] Evaluate cross-institutional transfer under the existing protocol.

The source models were preserved. Thirteen automated tests and the synthetic demonstration passed. The original 24-file NIH report still reproduces byte-for-byte. [Exploratory evidence](exploratory-results/README.md) · [Faculty review](faculty-review.md)
