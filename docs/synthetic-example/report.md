# Synthetic pipeline demonstration

All observations below come from generated geometric images.

At the frozen NIH confidence cutoff, the chexpert cohort had 22 of 24 cases accepted, 5 accepted errors and 2 positive cases deferred.

The dropout rule accepted 21 cases with 4 errors. Source-fitted temperature scaling changed the Brier score by -0.0129 on this cohort (lower is better).

## Cohorts and evaluation design

NIH patients → training / checkpoint selection / calibration / held-out test. CheXpert validation studies → external evaluation with frozen NIH cutoffs. One frontal image per external study.

| cohort | split | images | patients | studies | positives | prevalence |
|---|---|---|---|---|---|---|
| nih | calibration | 16 | 8 | undefined | 8 | 0.5 |
| nih | test | 40 | 20 | undefined | 20 | 0.5 |
| nih | train | 128 | 64 | undefined | 64 | 0.5 |
| nih | validation | 16 | 8 | undefined | 8 | 0.5 |
| chexpert | external | 24 | 24 | 24 | 12 | 0.5 |

## Probability estimates

| cohort | method | prevalence | auroc | average_precision | brier | nll | ece |
|---|---|---|---|---|---|---|---|
| nih | prevalence | 0.5 | 0.5 | 0.5 | 0.25 | 0.6931 | 0 |
| nih | raw | 0.5 | 1 | 1 | 0.1993 | 0.5913 | 0.4463 |
| nih | scaled | 0.5 | 1 | 1 | 3.698e-85 | 2.134e-29 | 1.214e-43 |
| chexpert | prevalence | 0.5 | 0.5 | 0.5 | 0.25 | 0.6931 | 0 |
| chexpert | raw | 0.5 | 0.8194 | 0.8152 | 0.2212 | 0.6354 | 0.2385 |
| chexpert | scaled | 0.5 | 0.8194 | 0.8152 | 0.2083 | 17.41 | 0.2083 |

## Frozen decisions

| cohort | method | total | accepted | coverage | errors | risk | accuracy | tp | fp | tn | fn | deferred_positives | precision | f1 | sensitivity | specificity |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nih | full | 40 | 40 | 1 | 0 | 0 | 1 | 20 | 0 | 20 | 0 | 0 | 1 | 1 | 1 | 1 |
| nih | confidence | 40 | 37 | 0.925 | 0 | 0 | 1 | 17 | 0 | 20 | 0 | 3 | 1 | 1 | 1 | 1 |
| nih | dropout | 40 | 34 | 0.85 | 0 | 0 | 1 | 17 | 0 | 17 | 0 | 3 | 1 | 1 | 1 | 1 |
| chexpert | full | 24 | 24 | 1 | 5 | 0.2083 | 0.7917 | 10 | 3 | 9 | 2 | 0 | 0.7692 | 0.8 | 0.8333 | 0.75 |
| chexpert | confidence | 24 | 22 | 0.9167 | 5 | 0.2273 | 0.7727 | 8 | 3 | 9 | 2 | 2 | 0.7273 | 0.7619 | 0.8 | 0.75 |
| chexpert | dropout | 24 | 21 | 0.875 | 4 | 0.1905 | 0.8095 | 8 | 3 | 9 | 1 | 3 | 0.7273 | 0.8 | 0.8889 | 0.75 |

![Calibration and deferral curves](reliability-risk.png)

## Sampling uncertainty

| metric | lower | upper | valid_draws | draws | cohort | seed |
|---|---|---|---|---|---|---|
| auroc | 1 | 1 | 50 | 50 | nih | 17 |
| raw_brier | 0.1954 | 0.2015 | 50 | 50 | nih | 17 |
| scaled_brier | 2.957e-87 | 1.099e-84 | 50 | 50 | nih | 17 |
| scaled_minus_raw_brier | -0.2015 | -0.1954 | 50 | 50 | nih | 17 |
| confidence_coverage | 0.8556 | 1 | 50 | 50 | nih | 17 |
| confidence_risk | 0 | 0 | 50 | 50 | nih | 17 |
| dropout_coverage | 0.775 | 0.9194 | 50 | 50 | nih | 17 |
| dropout_risk | 0 | 0 | 50 | 50 | nih | 17 |
| dropout_minus_confidence_risk | 0 | 0 | 50 | 50 | nih | 17 |
| auroc | 0.5523 | 0.9577 | 50 | 50 | chexpert | 17 |
| raw_brier | 0.2055 | 0.2472 | 50 | 50 | chexpert | 17 |
| scaled_brier | 0.08333 | 0.449 | 50 | 50 | chexpert | 17 |
| scaled_minus_raw_brier | -0.1256 | 0.2019 | 50 | 50 | chexpert | 17 |
| confidence_coverage | 0.801 | 1 | 50 | 50 | chexpert | 17 |
| confidence_risk | 0.09091 | 0.4898 | 50 | 50 | chexpert | 17 |
| dropout_coverage | 0.7917 | 0.9583 | 50 | 50 | chexpert | 17 |
| dropout_risk | 0.04815 | 0.4269 | 50 | 50 | chexpert | 17 |
| dropout_minus_confidence_risk | -0.09106 | 0 | 50 | 50 | chexpert | 17 |

## Training and interpretation

![Training histories](training.png)

Bootstrap intervals resample patients and preserve paired predictions. Seed variation is summarized in seed-summary.csv. Bin counts, matched-coverage comparisons and AP/PA counts accompany this report. Threshold ties are retained together. A fixed cutoff can yield different coverage at each site.

Differences in case mix, prevalence, projection and how labels were assigned can all affect the comparison. The validation cohort limits precision. These retrospective estimates do not establish clinical utility.

## Referral policy transfer

![Frozen and matched referral workload](referral-transfer.png)

NIH counts images. CheXpert counts studies represented by one frontal image. The missed-positive rate counts retained false negatives per 1,000 eligible cases. Drift uses percentage points relative to the achieved NIH calibration workload.

| cohort | method | target | total | deferred | accepted | errors | deferred_positives | referral_rate | calibration_drift_pp | missed_per_1000 | retained_risk | matched_risk | aurc | random_expected_risk |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nih | confidence | 0.9 | 40 | 3 | 37 | 0 | 3 | 0.075 | 1.25 | 0 | 0 | 0 | 0 | 0 |
| nih | dropout | 0.9 | 40 | 6 | 34 | 0 | 3 | 0.15 | 8.75 | 0 | 0 | 0 | 0 | 0 |
| nih | confidence | 0.8 | 40 | 5 | 35 | 0 | 5 | 0.125 | -6.25 | 0 | 0 | 0 | 0 | 0 |
| nih | dropout | 0.8 | 40 | 16 | 24 | 0 | 7 | 0.4 | 21.25 | 0 | 0 | 0 | 0 | 0 |
| chexpert | confidence | 0.9 | 24 | 2 | 22 | 5 | 2 | 0.08333 | 2.083 | 83.33 | 0.2273 | 0.213 | 0.1627 | 0.2083 |
| chexpert | dropout | 0.9 | 24 | 3 | 21 | 4 | 3 | 0.125 | 6.25 | 41.67 | 0.1905 | 0.1852 | 0.1823 | 0.2083 |
| chexpert | confidence | 0.8 | 24 | 2 | 22 | 5 | 2 | 0.08333 | -10.42 | 83.33 | 0.2273 | 0.1562 | 0.1627 | 0.2083 |
| chexpert | dropout | 0.8 | 24 | 12 | 12 | 2 | 7 | 0.5 | 31.25 | 0 | 0.1667 | 0.2083 | 0.1823 | 0.2083 |

The companion referral-policy.csv includes both cutoffs. Referral intervals, projection summaries, and inference cost are available in the corresponding CSV files.
