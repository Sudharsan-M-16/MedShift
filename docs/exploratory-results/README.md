# Exploratory NIH results

These experiments extend the original NIH study using its three frozen checkpoints. The [protocol](../exploratory-protocol.md) was committed before inference. The original results and artifacts are preserved. Check [run provenance](provenance.json) for the locked dependency file, inputs, rule and checkpoint hashes, code revision, hardware, timing and output hashes.

## Duplicate-cleaned sensitivity and uncertainty

The cleaned calibration set has 8,972 images and the cleaned test set has 25,593 images. Excluding the training-overlapping calibration image changed the fitted temperatures by less than 0.00002 for every seed. All referral counts at both operating points were identical between the original and refitted cutoffs on the cleaned test set. The seed-17 confidence rule referred 5,667 images, with 2,175 retained errors, 1,500 retained false negatives and 2,091 deferred positives. The parent study used 25,596 test images. Exact-match exclusion does not address near-duplicates or estimate a retrained model.

| Policy on cleaned test | AUROC | Matched error at 90% | AURC |
| --- | ---: | ---: | ---: |
| Seed 17 confidence | 0.8181 | 14.88% | 0.0648 |
| Seed 17 head dropout | 0.8181 | 15.31% | 0.0676 |
| Uniform random retention, seed-17 decisions | 0.8181 | 18.11% expected | 0.1811 expected |
| Ensemble confidence, ensemble decisions | 0.8271 | 13.43% | 0.0575 |
| Ensemble disagreement, ensemble decisions | 0.8271 | 14.93% | 0.0803 |
| Ensemble confidence, seed-17 decisions | 0.8181 | 14.50% | 0.0601 |
| Ensemble disagreement, seed-17 decisions | 0.8181 | 15.59% | 0.0821 |

The AUROC column describes the corresponding classifier whose decisions are retained. The seed-17 paired interval for the matched error increase from head dropout versus confidence was 0.13–0.76 percentage points at 90% coverage. For the ensemble's own decisions, between-model disagreement increased matched error by 1.51 points versus confidence, with a 1.24–1.79-point interval. Holding decisions fixed to seed 17 reduces the apparent gain from averaging and preserves the advantage of confidence over disagreement. The ensemble improved discrimination on this cohort and shares the original training split. Treat all ensemble findings as exploratory. The calibrated ensemble Brier score was 0.1156. In the CSVs, ensemble rows with method `dropout` refer to between-model disagreement. Random-retention counts are expectations and can be fractional. [Policy results](sensitivity-and-ensemble.csv) · [Intervals](intervals.csv) · [Calibration](probability.csv) · [Random retention](random-referral.csv)

![Risk–coverage curves](risk-coverage.svg)

## Compute and synthetic perturbations

| Method | Median ms per batch | p95 ms per batch | Images/s | Peak allocated MiB |
| --- | ---: | ---: | ---: | ---: |
| Deterministic confidence | 43.55 | 45.79 | 376 | 198.1 |
| Temperature scaling | 43.73 | 45.94 | 376 | 198.1 |
| Head dropout, 5 passes | 43.15 | 44.65 | 377 | 198.1 |
| Head dropout, 10 passes | 43.30 | 47.35 | 371 | 198.1 |
| Head dropout, 20 passes | 46.08 | 49.82 | 362 | 198.1 |
| Head dropout, 50 passes | 53.40 | 56.42 | 316 | 198.1 |
| Ensemble | 124.94 | 130.93 | 129 | 252.0 |

Timing uses batch 16, five warm-ups, 30 synchronized measurements and resident input tensors on an RTX 4070 Laptop GPU. It excludes decoding, transfers, and downstream review. Small differences between similar single-encoder latency estimates can reflect timing noise. Dropout reuses one encoder pass, while the ensemble uses three sequential encoder passes. On the 256-image clean subset, dropout AURC fell from 0.0198 at 5 draws to 0.0131 at 50. Matched risk at 90% was 5.21%, 6.08%, 5.64%, and 4.77% across 5, 10, 20, and 50 draws. This single subset gives no general guarantee about pass counts. [Timing](profiling.csv) · [Pass ablation](pass-ablation.csv)

On 256 predetermined test patients, at the frozen seed-17 confidence cutoff, clean referral was 10.16%. Gaussian noise at SD 25 reduced referral to zero while increasing retained false negatives from 5 to 26. AUROC fell from 0.9241 to 0.4831, and calibrated Brier rose from 0.0608 to 0.1114. Blur at radius 3 increased referral to 34.38% and matched error from 5.21% to 14.76%. All ten conditions are reported. Performance on this one-image-per-patient cohort differs from the full NIH image-level result. These deliberately synthetic perturbations show sensitivity to specified pixel transformations. They do not establish performance at another institution. [Corruption policy results](corruption-referral.csv) · [Probability metrics](corruption-probability.csv)

![Corruption workload and matched error](corruption.svg)

![Latency and retained error](compute-risk.svg)

## Descriptive subgroups and failure review

The primary confidence rule referred 24.61% of 14,499 AP images and 18.92% of 11,094 PA images. Retained false negatives numbered 1,067 and 433. The oldest recorded age band referred 26.38% of 3,821 images versus 17.07% of 8,289 images in the under-40 band. The recorded-sex groups had referral rates of 23.70% and 21.02% and retained error near 11%. Four images had age outside the declared bands. No Finding and other-finding groups have zero positives by definition, which limits comparisons with the effusion-positive groups. Patient clusters can contribute to more than one descriptive group. Case-mix, report-label differences and the observational design prevent causal or fairness conclusions.

The case inventory selects the top 25 by deterministic confidence for each category. All top-25 accepted errors and top-25 retained false negatives were PA. Sixteen of the selected deferred positives were AP. These lists can share cases and repeated patients. They characterize the selected high-confidence failures, while aggregate counts show more retained false negatives on AP. Image-level interpretation requires clinical adjudication. The private inventories remain under the run directory. [Subgroup results](subgroups.csv) · [Subgroup intervals](subgroup-intervals.csv)

A second full extension run reproduced ten aggregate CSV and JSON files byte-for-byte. Timing and provenance vary with the run and are recorded separately. The published tables and figures preserve the first complete measurement. The run took 118.4 seconds locally with zero paid compute.
