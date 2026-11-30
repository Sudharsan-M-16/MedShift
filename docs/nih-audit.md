# NIH audit and external-readiness review

**Scope.** This audit used the existing models, source metadata, checkpoints, saved calibration predictions and held-out predictions. The drift analysis is post hoc. The NIH image labels, trained weights, temperatures and decision cutoffs stayed frozen.

## Material finding: exact duplicate images cross official partitions

The patient-ID split check passed, but a content audit found **four groups of exact duplicate images across splits**. Across 112,120 cached PNGs there were 112,094 distinct file hashes and 25 repeated-hash groups. Three groups connected training to three held-out test images. One group connected training to one calibration image. Each cross-split group contained two distinct patient IDs. Within each group, the decoded full-resolution grayscale image from the original NIH ZIP was identical, the cached image had nonconstant pixel values, and the effusion labels agreed. This establishes limited image-content leakage. It does not establish a patient identity link. The scan detected exact cached-file matches; altered or near-duplicate images may also exist.

In a post hoc sensitivity analysis we excluded the three affected test images while keeping the trained models and original thresholds fixed. For seed 17 at the primary confidence cutoff, all three excluded images had been accepted and classified correctly. Referrals, accepted errors, retained false negatives and deferred positives remained 5,667, 2,175, 1,500 and 2,091. The test denominator changed from 25,596 to 25,593. Referral moved from 22.1402% to 22.1428%. Across all seeds, methods and workloads the largest absolute matched-risk change was 0.00335 percentage points, and confidence retained fewer errors than dropout in all six comparisons. The duplicate involving calibration remains a limitation of the frozen fit. This analysis does not estimate what would happen after retraining on a deduplicated cohort.

Reproduce with `uv run --locked python -m scripts.audit_duplicates`. The private duplicate inventory and aggregate sensitivity table are written under `runs/study/duplicate-audit/`. Eight non-training protocol and referral tests passed, including a regression test for keeping repeated images together in patient-bootstrap draws. For a future prospective cohort, group duplicate content before assigning partitions and review the effect on the official benchmark definition.

## Workload drift

For seed 17, the ascending distance-from-0.5 cutoff of 0.136891 corresponds to deferring probabilities strictly inside approximately (0.3631, 0.6369). The same cutoff referred 897/8,973 calibration images and 5,667/25,596 test images. Median distance from 0.5 fell from 0.4669 to 0.3496. Thus more test logits landed in the referral band. Temperature scaling did not set this band.

| Effusion label and projection | Calibration images | Calibration referral | Test images | Test referral |
|---|---:|---:|---:|---:|
| Negative, AP | 2,790 | 11.65% | 11,598 | 18.55% |
| Negative, PA | 5,251 | 4.57% | 9,340 | 15.26% |
| Positive, AP | 430 | 43.72% | 2,902 | 48.83% |
| Positive, PA | 502 | 28.69% | 1,756 | 38.38% |

The positive-label fraction rose from 10.39% to 18.20%; AP share rose from 35.89% to 56.65%. Reweighting calibration referral rates to test prevalence alone gives 12.23%. Reweighting by projection alone gives 11.92%. Joint standardization gives **13.87%**, or 3.87 points of the observed 12.14-point rise under this choice of reference rates. The single-factor calculations overlap and cannot be added. All four within-stratum rates rose. Giving every patient equal weight instead of every image yields 4.79% on calibration and 9.24% on test, so weighting repeated examinations also matters to the estimand. Acquisition differences, severity, correlated findings and report-label noise remain candidate explanations; the audit does not identify causal contributions.

## Independent checks

Run `uv run --locked python -m scripts.audit_nih` from the project root. This independently reconstructs original CSV labels and views, verifies official test membership and disjoint patient groups, checks metadata/manifest and checkpoint hashes, matches validation/calibration/test rows to the correct split, selects each best epoch from history, checks the stationary condition for temperature-scaled calibration NLL and recomputes confusion counts and probability metrics. All three seeds passed. The selected epochs were 2, 4 and 2; temperatures were 0.9213, 1.0685 and 1.1419. Temperature scaling slightly worsened test Brier for seed 43 (0.119946 to 0.120053), even as NLL and ECE fell.

The [manuscript table](manuscript-draft.md) compares both methods at equal workload. For the nominal 10% confidence referral policy, actual NIH test referral was 22.14%, 19.05% and 22.29% across seeds 17, 29 and 43. At nominal 20% it was 41.47%, 39.74% and 41.78%. Head-dropout AURC also exceeded confidence AURC in every seed. Possible explanations include limited uncertainty expressed by dropout confined to the head, finite-pass noise, and a strong deterministic confidence ranking. Those mechanisms were not isolated experimentally.

## Reproduction and mock external interface

Run `uv run --locked python -m scripts.replay_nih`. It copies saved evidence to a temporary directory, regenerates the entire current NIH report, checks SHA-256 hashes against the unmodified production report and published copy, then passes synthetic CheXpert-format files through the actual prepare/evaluate/report CLI using all three frozen real checkpoints. No training stage is invoked. All **24** final NIH report files were byte-identical, including all three PNG figures and the local case-review CSV. All **15** files in the public-facing NIH snapshot matched. The mock exercised lateral views, missing labels, repeated frontal images and an uncertain-only study. It produced 22 primary studies, one additional study for sensitivity analysis and unchanged policy and checkpoint hashes. These mock counts are interface checks only.

## Scope gaps and limitations

- The reported intervals condition on fitted checkpoints and thresholds. The three runs measure seed variation on a shared cohort. They do not quantify variation across hospitals or recalibration samples.
- Source label absence denotes no matching report-derived token. The NIH source unit is an image; patient bootstrap accounts for repeated observations in uncertainty estimates but the primary workload still weights images.
- Timing covers repeated inference on resident tensors. Disk reads, preprocessing, queueing and human review are outside that measurement. Saved timing tables can be reproduced; repeated hardware measurements can differ.
- Review any shareable case material and dataset terms separately. The private error-review file stays under the ignored run folder.
- The authorized Stanford validation release, actual eligibility counts, external policy outcomes, final discussion, paper PDF and poster remain pending. The three-seed ensemble is a stretch after the primary comparison. No substitute release was accessed.
- Reproduction requires the local saved run artifacts. The public aggregate tables alone are insufficient to refit or rebootstrap the study. Archive the locked environment, code revision, manifests, hashes and permitted local run outputs together before release.


## Historical replay exceptions

The final production NIH report is the canonical analysis. Replaying the earlier seed-17-only snapshot reproduced 19 of its 20 files; its timing table differed because the final calibration run replaced the original hardware timing measurement. Both the stored policy-smoke report (33 files) and its published subset (32 files) reproduced exactly. The older smoke report also reproduced (32 files). The earlier reproduction demonstration predates the amended evaluator. Replaying its 27 files with current code reproduced 19, changed eight (including scores, intervals, matched coverage and the manuscript-style summary), and produced five newly introduced outputs. Keep historical examples labeled by evaluator version. They do not establish bitwise compatibility across revisions.

At audit time Git had no HEAD commit. The locked environment and input hashes support the observed replay on this machine, but the repository does not yet identify the exact historical source revision. Before public release, associate the code, evaluator specification and a content-hash inventory with a reviewed revision. For future runs retain each benchmark measurement separately from the immutable inference outputs. Additional regression coverage worth adding includes rejection of stale image caches when switching releases under the same output directory and handling near-duplicates across releases.
