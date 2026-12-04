# Transfer of uncertainty-based referral policies for pleural effusion classification

**Technical research report · December 3, 2026.** Undergraduate portfolio report. Includes a separately labeled exploratory external evaluation on a Kaggle mirror. Peer review and evaluation on a verified, authorized Stanford release are pending.

## Abstract

We evaluated frozen referral policies for pleural-effusion classification using ImageNet-pretrained DenseNet-121 across three NIH training seeds. At the predeclared seed-17 confidence threshold, referral rose from 10.00% on calibration to 22.14% on 25,596 held-out NIH images. Confidence retained fewer errors than dropout disagreement in all six seed-by-workload comparisons. At 90% matched coverage, seed-17 retained error was 14.88% for confidence and 15.31% for dropout. A post hoc image-overlap analysis preserved the method ordering. The study establishes within-NIH workload drift. An exploratory Kaggle-mirror run measured 19.50% referral and 22.22% matched retained error at the seed-17 confidence rule and 90% target. Official-release equivalence and Stanford authorization remain unverified.

## Research question

How much workload and retained error change when a referral cutoff fitted on NIH is applied without adjustment? The primary transfer experiment requires an authorized Stanford validation release. Within NIH we test whether the nominal 10% workload survives on official held-out patients and compare rankings at equivalent workload.

## Introduction

A model that can defer a chest radiograph introduces two quantities a hospital would need to understand: the fraction of images sent for review and the number of errors among images the model accepts. A cutoff chosen to meet a workload on calibration patients can lead to a different workload on held-out patients. MedShift asks how much that workload changes, whether ordinary confidence or dropout disagreement better identifies errors at the same workload, and how many positive cases receive a retained negative prediction.

Work on predictive uncertainty under dataset shift motivates evaluating probabilities and decision rules beyond the data used to fit them. This study uses an internal NIH test as a reference before applying the fully frozen policy to a Stanford cohort. It is a retrospective experiment. Referral is simulated, and downstream reader performance is unobserved. [Ovadia et al.](https://papers.neurips.cc/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html)

## Related work

Guo et al. studied temperature scaling as a low-dimensional post-training calibration method. With one binary logit and positive temperature, the transformation preserves the sign of the logit and its order. A change in Brier score can therefore occur without a change in AUROC. Gal and Ghahramani motivate repeated dropout inference for estimating predictive uncertainty. Here only the dropout head is sampled. A small spread across those samples measures agreement under that particular perturbation and can coexist with an incorrect deterministic prediction. [Guo et al.](https://proceedings.mlr.press/v70/guo17a.html) · [Gal and Ghahramani](https://proceedings.mlr.press/v48/gal16.html)

Prior referral work includes chest radiographs, CheXpert and NIH, and evaluation across coverage levels. Our contribution is the specific evidence produced by freezing the NIH policy and separating change in its numerical cutoff's workload from change in its error ranking. Publication novelty has not been established. [Related experiments and scope](master-brief.md)

## Methodology and experimental setup

**Cohorts and units.** We used 112,120 frontal NIH images from 30,805 patients. An image was positive when its pipe-delimited finding list included the exact token `Effusion`. The four disjoint patient sets comprised 68,744 training images, 8,807 checkpoint-selection images, 8,973 calibration images, and 25,596 images in the official test list. Positive counts were 6,837, 890, 932 and 4,658, respectively. The reference label is derived from documented findings. Planned Stanford evaluation uses one frontal image per eligible validation study and explicit binary radiologist labels. Uncertain-only studies are examined separately if present. [NIH dataset and attribution](https://docs.cloud.google.com/healthcare-api/docs/resources/public-datasets/nih-chest) · [Irvin et al., CheXpert](https://stanfordmlgroup.github.io/competitions/chexpert/)

**Classifier.** Images were converted to grayscale, resized with preserved aspect ratio, padded to 224 × 224, replicated over three channels, and ImageNet-normalized. We fine-tuned an ImageNet-initialized DenseNet-121 with a dropout probability of 0.2 before its single output logit. Training used unweighted binary cross-entropy, AdamW at a learning rate of 0.0001, and an effective batch of 16. The checkpoint with maximum validation average precision was selected within each run. Training stopped after three epochs without improvement or a maximum of 12 epochs. Seeds were 17, 29 and 43; seed 17 was designated for the headline analysis.

**Policies.** For each selected checkpoint we fitted one temperature on NIH calibration patients by minimizing negative log-likelihood. The class prediction used the sign of the deterministic logit. Confidence acceptance used the absolute distance of raw predicted probability from 0.5. Dropout acceptance used lower probability standard deviation across 20 stochastic head passes with frozen batch normalization. For each method we selected source cutoffs targeting 90% and 80% coverage. Ties at the cutoff were accepted together. The primary endpoint uses the 90% target. A separate retrospective comparison holds coverage equal across methods, using expected errors within tied score groups.

**Analysis.** We report referral rate, accepted errors divided by accepted cases, retained false negatives per 1,000 eligible images, deferred positives, and the mean risk over nonempty coverage prefixes. Secondary metrics include AUROC, average precision, Brier score, ten-bin ECE and negative log-likelihood. The headline intervals use 2,000 patient-clustered bootstrap samples, with identical resamples for comparisons of methods on the same cohort. The frozen rules and fitted model are held fixed during resampling. The case-mix standardization below was added after observing NIH workload drift and is exploratory.

## Results on held-out NIH

At the primary frozen confidence cutoff, seed 17 referred **5,667 of 25,596 images (22.14%)** and accepted 19,929. Among accepted images there were 2,175 classification errors, including 1,500 retained false negatives (**58.60 per 1,000 total images**). A further 2,091 labeled-positive images were deferred. The dropout rule referred 5,224 images, retained 2,462 errors and 1,910 false negatives, and deferred 2,200 labeled-positive images. The raw classifier had AUROC 0.8181 and average precision 0.4918 at a test prevalence of 18.20%. Temperature scaling changed Brier score from 0.12284 to 0.12253. [Full held-out NIH results](nih-results/report.md)

| Seed | Confidence / dropout error at 90% matched coverage | Confidence / dropout error at 80% matched coverage |
|---|---:|---:|
| 17 | 14.88% / 15.31% | 11.56% / 12.19% |
| 29 | 13.42% / 14.52% | 10.65% / 11.89% |
| 43 | 14.11% / 14.66% | 10.95% / 11.91% |

Confidence retained fewer errors at both matched workloads for every seed. The paired seed-17 difference in error, dropout minus confidence, was **0.43 percentage points** at 90% coverage (95% patient-bootstrap interval 0.12–0.74) and **0.63 points** at 80% coverage (0.28–1.08). All seeds used the same patients, so the six comparisons do not constitute six independent validation cohorts. [Operating points](nih-results/referral-policy.csv) · [Intervals](nih-results/referral-intervals.csv)

**Exploratory workload analysis.** The frozen seed-17 confidence cutoff was 0.136891. Median confidence fell from 0.4669 on calibration to 0.3496 on test. Applying the calibration referral probabilities within each label-by-projection stratum to the test proportions would yield 13.87% referral. The observed test value of 22.14% leaves an 8.27-percentage-point residual under that descriptive calculation. It identifies a change in the conditional score distributions; its causes remain open. [NIH audit and stratum results](nih-audit.md)

**Image-overlap sensitivity.** Although patient identifiers were disjoint, four groups of identical source images crossed partitions. Three held-out test images matched training images and one calibration image matched a training image. Excluding those three test images with the original policies frozen changed the headline referral rate from 22.1402% to 22.1428%. Confidence retained fewer errors than dropout at both matched workloads for all three seeds after exclusion. The calibration overlap and the possibility of near-duplicates limit interpretation. [Duplicate audit and sensitivity](nih-audit.md)


## Exploratory external transfer on the Kaggle mirror

The extracted CheXpert-v1.0-small Kaggle copy supplied 200 eligible validation studies with 64 positive labels. The three original NIH checkpoints and all thresholds were copied by hash into an isolated run directory. The original eligibility rules selected one frontal image per study. The workbook contained no dated external forecast. The panel below reports an exploratory analysis of this particular mirror. Stanford authorization and exact equivalence to the official release remain unverified.

For seed 17, the frozen confidence rule referred 39/200 studies, retained 28 errors among 161 accepted studies, and deferred 32 labeled positives. The 28 accepted errors were all false negatives. Dropout referred 26/200, retained 39 errors among 174 accepted studies, and deferred 20 positives. At matched 90% coverage the error difference, dropout minus confidence, was +2.78 points with a paired 95% patient-bootstrap interval of −0.56 to +5.00. The confidence rule's matched risk rose 7.35 points versus NIH (independent-cohort interval +0.85 to +14.19), while its frozen workload fell 2.64 points (interval −8.39 to +3.23). Confidence matched or beat dropout in every seed-by-workload comparison on the mirror. No model was retrained and no target fitting occurred.

External AUROC was 0.8830, 0.8319 and 0.8894 for seeds 17, 29 and 43, respectively. Seed 17 nevertheless detected just 15 of 64 positives at full coverage with the fixed binary threshold. The NIH temperature worsened its Brier from 0.1586 to 0.1610, while Brier improved for the other two seeds. These outcomes show evidence of operating-point drift and worse matched risk on this cohort. The study unit, label sources, prevalence, sample size and mirror provenance constrain any institutional interpretation. [All-seed comparisons, calibration and bootstrap intervals](chexpert-mirror-results/README.md)

![External mirror reliability and risk–coverage curves](chexpert-mirror-results/reliability-risk.png)

## Exploratory sensitivity, robustness and inference cost

After the original analysis, we removed three held-out images and one calibration image with exact training matches. We fitted new temperatures and cutoffs on the 8,972 remaining calibration images and applied them to 25,593 test images. The operating counts at both targets were unchanged by the refit on this cleaned test set. The results support robustness of the observed method ordering to this specific exclusion.

An ensemble averaging probabilities from the existing three checkpoints reached AUROC 0.8271. At 90% matched coverage its confidence rule retained 13.43% errors with ensemble decisions and 14.50% with seed-17 decisions. Between-model disagreement had higher matched error in both comparisons. Uniform retention with seed-17 decisions yields 18.11% expected retained error. The ensemble experiment compares probability averaging and ranking by disagreement using the existing same-architecture seeds. [Ensemble reference](https://papers.neurips.cc/paper_files/paper/2017/hash/9ef2ed4b7fd2c810847ffa5fa85bce38-Abstract.html) · [Results and intervals](exploratory-results/README.md)

In the 256-patient pixel perturbation study, Gaussian noise at SD 25 lowered frozen confidence referral from 10.16% to zero and increased retained false negatives from 5 to 26. Blur at radius 3 raised referral to 34.38% and matched retained error from 5.21% to 14.76%. The clean subset uses one image per patient and has different performance from the full image-weighted cohort. Changes under these transformations support sensitivity to the specified inputs. The effects do not identify causes of the original NIH workload drift.

On the RTX 4070 Laptop GPU, median resident-batch latency was 43.55 ms for confidence, 46.08 ms for 20-pass head dropout and 124.94 ms for the three-checkpoint ensemble. The full table gives p95, throughput, peak allocated memory and the 5/10/20/50 draw ablation. AP/PA, recorded age and recorded sex results are descriptive. AP referral exceeded PA referral, while high-confidence errors selected for review were concentrated in PA within the selected lists. Projection, case mix and label differences can all affect these contrasts. [Exploratory protocol](exploratory-protocol.md) · [Figures, timing and subgroup results](exploratory-results/README.md)

## Discussion and limitations

Within NIH the observed results support the workload-drift hypothesis. Confidence also had lower matched-workload error for the three tested checkpoints against this head-only dropout implementation. Possible explanations include the restricted source of stochastic variation and sampling noise across twenty passes. The experiment does not isolate either mechanism. The stratum analysis is descriptive and leaves an 8.27-point residual. Different populations, reference standards, acquisition, compression and aspect-preserving padding may affect comparisons. NIH weights images while the planned external evaluation weights studies. External validation is small, and its patient-level intervals would reflect finite sampling on a single cohort. Differences could reflect prevalence, case mix or label semantics as well as the institution.

## Ethics and reproducibility

NIH labels encode report-derived findings. The planned Stanford endpoint uses the binary expert validation labels. Referral is a simulated research action with no observed downstream clinical outcome. Keep dataset files, patient-level predictions, checkpoints and local case inventories out of Git. The local Kaggle copy passed structural checks, but authorization was unavailable. External mirror predictions were generated locally for the exploratory comparison after the user elected to proceed. Only aggregate results and plots are included in the report. Execute the locked tests, source audit and replay instructions in the README. The replay independently rebuilt all 24 NIH report outputs. [Completion audit](final-audit.md)

## Conclusion

A source-calibrated referral target can drift substantially even within a dataset release. Equal-workload evaluation complemented the frozen-cutoff results by comparing error ranking directly. The exploratory mirror comparison shows higher retained risk at matched coverage and lower frozen-threshold sensitivity. A formal cross-institutional claim requires confirmed release provenance, applicable use permissions, and transparent disclosure of the exploratory analysis.

## References

1. NIH Clinical Center dataset and Wang et al. attribution. [Official dataset documentation](https://docs.cloud.google.com/healthcare-api/docs/resources/public-datasets/nih-chest)
2. Irvin et al. CheXpert. AAAI 2019. [Proceedings paper](https://cdn.aaai.org/ojs/3834/3834-13-6892-1-10-20190701.pdf)
3. Guo et al. On Calibration of Modern Neural Networks. ICML 2017. [Proceedings paper](https://proceedings.mlr.press/v70/guo17a.html)
4. Gal and Ghahramani. Dropout as a Bayesian Approximation. ICML 2016. [Proceedings paper](https://proceedings.mlr.press/v48/gal16.html)
5. Ovadia et al. Can You Trust Your Model’s Uncertainty? NeurIPS 2019. [Proceedings paper](https://papers.neurips.cc/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html)

6. Lakshminarayanan, Pritzel and Blundell. Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles. NeurIPS 2017. [Proceedings paper](https://papers.neurips.cc/paper_files/paper/2017/hash/9ef2ed4b7fd2c810847ffa5fa85bce38-Abstract.html)

## Figures

![Frozen and fixed-workload comparison](nih-results/referral-transfer.png)

![Reliability and risk–coverage for NIH](nih-results/reliability-risk.png)
