# MedShift retrospective study

Task: classify report-labeled pleural effusion on frontal chest radiographs.

At the frozen NIH confidence cutoff, the nih cohort had 19929 of 25596 cases accepted, 2175 accepted errors and 2091 positive cases deferred.

The dropout rule accepted 20372 cases with 2462 errors. Source-fitted temperature scaling changed the Brier score by -0.0003 on this cohort (lower is better).

## Cohorts and evaluation design

NIH patients → training / checkpoint selection / calibration / held-out test. CheXpert validation studies → external evaluation with frozen NIH cutoffs. One frontal image per external study.

| cohort | split | images | patients | studies | positives | prevalence |
|---|---|---|---|---|---|---|
| nih | calibration | 8973 | 2801 | undefined | 932 | 0.1039 |
| nih | test | 25596 | 2797 | undefined | 4658 | 0.182 |
| nih | train | 68744 | 22406 | undefined | 6837 | 0.09946 |
| nih | validation | 8807 | 2801 | undefined | 890 | 0.1011 |

## Probability estimates

| cohort | method | prevalence | auroc | average_precision | brier | nll | ece |
|---|---|---|---|---|---|---|---|
| nih | prevalence | 0.182 | 0.5 | 0.182 | 0.1557 | 0.5057 | 0.08253 |
| nih | raw | 0.182 | 0.8181 | 0.4918 | 0.1228 | 0.3855 | 0.0555 |
| nih | scaled | 0.182 | 0.8181 | 0.4918 | 0.1225 | 0.385 | 0.05128 |

## Frozen decisions

| cohort | method | total | accepted | coverage | errors | risk | accuracy | tp | fp | tn | fn | deferred_positives | precision | f1 | sensitivity | specificity |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nih | full | 25596 | 25596 | 1 | 4636 | 0.1811 | 0.8189 | 2145 | 2123 | 18815 | 2513 | 0 | 0.5026 | 0.4806 | 0.4605 | 0.8986 |
| nih | confidence | 25596 | 19929 | 0.7786 | 2175 | 0.1091 | 0.8909 | 1067 | 675 | 16687 | 1500 | 2091 | 0.6125 | 0.4952 | 0.4157 | 0.9611 |
| nih | dropout | 25596 | 20372 | 0.7959 | 2462 | 0.1209 | 0.8791 | 548 | 552 | 17362 | 1910 | 2200 | 0.4982 | 0.308 | 0.2229 | 0.9692 |

![Calibration and deferral curves](reliability-risk.png)

## Sampling uncertainty

| metric | lower | upper | valid_draws | draws | cohort | seed |
|---|---|---|---|---|---|---|
| auroc | 0.8079 | 0.8285 | 2000 | 2000 | nih | 17 |
| raw_brier | 0.1161 | 0.1291 | 2000 | 2000 | nih | 17 |
| scaled_brier | 0.1157 | 0.129 | 2000 | 2000 | nih | 17 |
| scaled_minus_raw_brier | -0.0004912 | -0.0001387 | 2000 | 2000 | nih | 17 |
| confidence_coverage | 0.7598 | 0.7969 | 2000 | 2000 | nih | 17 |
| confidence_risk | 0.1007 | 0.1173 | 2000 | 2000 | nih | 17 |
| dropout_coverage | 0.7809 | 0.8123 | 2000 | 2000 | nih | 17 |
| dropout_risk | 0.1114 | 0.1307 | 2000 | 2000 | nih | 17 |
| dropout_minus_confidence_risk | 0.006694 | 0.01714 | 2000 | 2000 | nih | 17 |

## Training and interpretation

![Training histories](training.png)

Bootstrap intervals resample patients and preserve paired predictions. Seed variation is summarized in seed-summary.csv. Bin counts, matched-coverage comparisons and AP/PA counts accompany this report. Threshold ties are retained together. A fixed cutoff can yield different coverage at each site.

Differences in case mix, prevalence, projection and how labels were assigned can all affect the comparison. The validation cohort limits precision. These retrospective estimates do not establish clinical utility.

## Referral policy transfer

![Frozen and matched referral workload](referral-transfer.png)

NIH counts images. CheXpert counts studies represented by one frontal image. The missed-positive rate counts retained false negatives per 1,000 eligible cases. Drift uses percentage points relative to the achieved NIH calibration workload.

| cohort | method | target | total | deferred | accepted | errors | deferred_positives | referral_rate | calibration_drift_pp | missed_per_1000 | retained_risk | matched_risk | aurc | random_expected_risk |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nih | confidence | 0.9 | 25596 | 5667 | 19929 | 2175 | 2091 | 0.2214 | 12.14 | 58.6 | 0.1091 | 0.1488 | 0.06477 | 0.1811 |
| nih | dropout | 0.9 | 25596 | 5224 | 20372 | 2462 | 2200 | 0.2041 | 10.41 | 74.62 | 0.1209 | 0.1531 | 0.06756 | 0.1811 |
| nih | confidence | 0.8 | 25596 | 10614 | 14982 | 911 | 3588 | 0.4147 | 21.47 | 31.49 | 0.06081 | 0.1156 | 0.06477 | 0.1811 |
| nih | dropout | 0.8 | 25596 | 10295 | 15301 | 1035 | 3598 | 0.4022 | 20.23 | 38.76 | 0.06764 | 0.1219 | 0.06756 | 0.1811 |

The companion referral-policy.csv includes both cutoffs. Referral intervals, projection summaries, and inference cost are available in the corresponding CSV files.

External evaluation is pending.
