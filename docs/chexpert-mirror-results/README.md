# Exploratory external evaluation using the CheXpert Kaggle mirror

The user elected to evaluate their local non-commercial copy labeled CheXpert-v1.0-small. Stanford authorization and exact equivalence to Stanford's official release remain unverified. The analyses are exploratory. The prior workbook had no dated Stanford forecast. The original NIH protocol supplied the models, thresholds and analysis choices, and no external outcomes were used for tuning. Formal academic use should resolve dataset provenance and authorization and transparently disclose this prior exploratory analysis.

## Cohort

Only the audited validation CSV and its corresponding images entered the workflow. The CSV has 234 image rows. The fixed eligibility rules removed 32 lateral images and two extra frontal images, leaving 200 studies from 200 patients, including 64 positives (32%), 169 AP and 31 PA. The cohort had zero uncertain or missing frontal effusion labels, so the uncertain-label contrast is uninformative. NIH test prevalence was 18.20% and the NIH analysis unit is an image. [Cohort audit](cohort-audit.json)

## Frozen policy and equal-workload comparisons

| Seed | Target coverage | Method | Referred | Retained errors | Retained FN | Deferred positives | Matched error | AURC |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 17 | 90% | confidence | 39/200 | 28/161 (17.39%) | 28 | 32 | 22.22% | 0.0919 |
| 17 | 90% | dropout | 26/200 | 39/174 (22.41%) | 39 | 20 | 25.00% | 0.0978 |
| 17 | 80% | confidence | 67/200 | 19/133 (14.29%) | 19 | 45 | 17.50% | 0.0919 |
| 17 | 80% | dropout | 65/200 | 21/135 (15.56%) | 21 | 43 | 18.75% | 0.0978 |
| 29 | 90% | confidence | 19/200 | 48/181 (26.52%) | 48 | 16 | 26.11% | 0.1230 |
| 29 | 90% | dropout | 23/200 | 46/177 (25.99%) | 46 | 17 | 26.11% | 0.1294 |
| 29 | 80% | confidence | 59/200 | 28/141 (19.86%) | 28 | 36 | 21.25% | 0.1230 |
| 29 | 80% | dropout | 47/200 | 33/153 (21.57%) | 33 | 31 | 23.75% | 0.1294 |
| 43 | 90% | confidence | 33/200 | 34/167 (20.36%) | 34 | 30 | 23.89% | 0.0965 |
| 43 | 90% | dropout | 29/200 | 40/171 (23.39%) | 40 | 22 | 25.00% | 0.1053 |
| 43 | 80% | confidence | 64/200 | 19/136 (13.97%) | 19 | 45 | 18.12% | 0.0965 |
| 43 | 80% | dropout | 61/200 | 21/139 (15.11%) | 21 | 43 | 20.00% | 0.1053 |

At the primary seed-17 cutoff, confidence referred 39 studies (19.50%) versus 22.14% on NIH test and 10.00% on NIH calibration. Dropout referred 26 (13.00%). Confidence retained 28 false negatives per 200 eligible studies (140 per 1,000) and dropout retained 39 (195 per 1,000). At full coverage, seed 17 had 15 TP, 3 FP, 133 TN and 49 FN. At the 90% target, confidence retained zero true positives. A high AUROC can coexist with low sensitivity at the frozen classification cutoff.

At equal 90% coverage, seed-17 confidence and dropout retained 22.22% and 25.00% errors. The difference of 2.78 percentage points had a paired patient-bootstrap 95% interval of **−0.56 to +5.00 points**. Confidence had lower point estimates in five of six comparisons and tied at seed 29 and 90% coverage. The seed-17 confidence referral-rate difference versus NIH test was −2.64 points (independent-site bootstrap interval −8.39 to +3.23). Its matched risk rose from 14.88% to 22.22%, a +7.35-point difference (interval +0.85 to +14.19). These are conditional 2,000-draw percentile intervals. The small external cohort and shared checkpoints limit inference. [Referral results](referral-policy.csv) · [Intervals](referral-intervals.csv) · [Full decisions](decisions.csv)

## Calibration

| Seed | AUROC | AP | Raw → scaled Brier | Raw → scaled ECE |
| --- | ---: | ---: | ---: | ---: |
| 17 | 0.8830 | 0.7747 | 0.1586 → 0.1610 | 0.1291 → 0.1386 |
| 29 | 0.8319 | 0.7126 | 0.2124 → 0.2081 | 0.2068 → 0.1983 |
| 43 | 0.8894 | 0.8116 | 0.1757 → 0.1701 | 0.1757 → 0.1598 |

NIH-fitted temperature scaling worsened seed-17 external Brier, ECE and NLL and improved all three for seeds 29 and 43. Seed-17 AUROC interval was 0.8312–0.9266. Its scaled-minus-raw Brier interval was +0.00096 to +0.00390. The data support different calibration and operating behavior on the mirror cohort. Prevalence, report-derived versus expert label protocols, imaging and selection differences remain plausible explanations without causal attribution. [Scores](scores.csv) · [Probability intervals](intervals.csv)

![Reliability and risk–coverage on NIH and the local Kaggle mirror](reliability-risk.png)

![Frozen and equal-workload comparisons on NIH and the local Kaggle mirror](referral-transfer.png)

## Reproduction

The local configuration at `runs/chexpert-mirror/study.toml` points at the audited mirror and a separate output directory. The temporary study contains byte-identical copies of the NIH manifest, frozen rules, checkpoints, calibration files, predictions and provenance. From the project root:

```powershell
uv run --locked python -m medshift --config runs/chexpert-mirror/study.toml prepare --cohort chexpert
uv run --locked python -m medshift --config runs/chexpert-mirror/study.toml evaluate --cohort chexpert
uv run --locked python -m medshift --config runs/chexpert-mirror/study.toml report
```

Use the last command alone to rebuild tables and figures from the saved predictions. Patient-level inputs and outputs remain under ignored directories. [Hashes and source](provenance.json)

The independent audit verified frozen rule and checkpoint hashes, prediction-to-manifest alignment, AUROC/AP, and all twelve frozen acceptance and error counts. A second report build reproduced all 33 generated files byte-for-byte, including the private error review.
