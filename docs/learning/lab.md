# Repository lab and presentation guide

## Walkthrough

Follow `python -m medshift` through `medshift/__main__.py`. `study.toml` sets model and run parameters. `evaluation.toml` sets the operating points. `archive.py` reads packaged NIH data. `data.py` builds manifests and caches. `io.py` manages relative paths, atomic writes and hashes. `model.py` defines datasets, training and inference. `study.py` saves calibration, benchmark and prediction artifacts. `metrics.py` computes probability and classification metrics. `referral.py` freezes policies and computes ranked and bootstrapped outcomes. `report.py` renders figures and tables. Review `tests/` for edge cases and `scripts/` for data fetching, NIH audits and replay. `docs/` holds evidence and interpretation. Use `runs/` to verify provenance locally.

## One chest X-ray

Take the first held-out row in `runs/study/17/nih.predictions.csv`. Join its image key to `runs/study/nih.csv` locally. The preparation path decodes the file, converts to grayscale, resizes and pads. The loader scales to [0,1] and normalizes each replicated channel. A batch of one has shape [1,3,224,224]. The pooled encoder produces a feature vector and the linear head produces a scalar z. Read z, p, temperature-scaled p, probability SD and the binary decision from the saved artifact. Compare |p−.5| with 0.13689090999390796 and compare negative SD with −0.022502897307276726. Either policy may defer. Check the evaluation JSON and explain how an independently selected positive label enters the error count. Keep the image and row identifier local.

## Formula sheet

| Quantity | Computation |
|---|---|
| Sigmoid and temperature | σ(z)=1/(1+exp(−z)); p_T=σ(z/T), T>0 |
| BCE and derivative | softplus(z)−yz; derivative σ(z)−y |
| Chain rule | ∂L/∂w=(∂L/∂z)(∂z/∂w) |
| Accuracy and specificity | (TP+TN)/N; TN/(TN+FP) |
| Precision, recall, F1 | TP/(TP+FP); TP/(TP+FN); 2TP/(2TP+FP+FN) |
| AUROC and AP | Positive outranks negative probability with half credit for ties; sum precision weighted by recall increments |
| Brier and ECE | mean((p−y)²); sum of bin fraction × absolute difference of mean p and positive fraction |
| NLL | mean of −y log p − (1−y) log(1−p) |
| Referral and retained risk | 1−accepted/N; retained errors/accepted |
| Missed positives | 1,000 × retained FN/N |
| AURC | Mean cumulative retained risk across every nonempty prefix, averaged within ties |
| Patient bootstrap | Sample patient IDs with replacement, carry all their rows, take 2.5% and 97.5% quantiles |
| Workload standardization | Sum of calibration referral in each stratum × test stratum share |

## Independent debugging and implementation tasks

1. Build an exact pipe-token parser and test an empty string, a substring, and a compound label.
2. Corrupt a **copy** of a synthetic manifest by placing one patient in two partitions. Add an assertion that fails before training.
3. Shuffle a synthetic predictions CSV without updating provenance. Verify rejection, then explain why recomputing a hash cannot prove correct label alignment.
4. Implement BCE and one gradient update using scalar arithmetic. Check extreme logits and compare the gradient with a finite difference.
5. Implement tie-aware risk–coverage. Test that full-coverage risk equals ordinary classification error.
6. Implement a clustered bootstrap with two patients of unequal sizes. Check multiplicity and method pairing.
7. Switch a scratch model to training mode during dropout inference. Inspect which batch-normalization buffers change. Fix the mode control and rerun.
8. Replay the NIH report, compare hashes, then perturb a **copy** of the referral threshold by one representable float. Explain the effect at a tie.
9. Write a short claim for the NIH result, a separate prospective Stanford hypothesis, and a third sentence naming the evidence required to evaluate it.

Use tests as specifications. Save solutions separately and revisit after a fresh attempt.

## Résumé entries

- Built a reproducible PyTorch pipeline for pleural-effusion referral research using DenseNet-121, temperature scaling and MC dropout, evaluated across three NIH training seeds.
- Measured referral workload drift from 10.00% on calibration to 22.14% across 25,596 held-out NIH images and compared methods at matched coverage using clustered bootstrap intervals.
- Audited exact image overlap across patient-separated partitions and independently reproduced all 24 files in the NIH report from saved artifacts.

- Extended the study with duplicate-cleaned calibration, a three-checkpoint ensemble, controlled corruption tests across 256 NIH patients, and synchronized GPU inference profiling.

## Two-minute explanation

**0:00–0:30.** Our question is whether a threshold that sends 10% of cases for review on calibration patients produces the same workload on a different cohort. I trained one-logit DenseNet classifiers on NIH and kept separate patient groups for model selection, calibration and testing.

**0:30–1:15.** On NIH test the frozen confidence rule referred 5,667 of 25,596 images. Confidence retained fewer errors than dropout disagreement at 80% and 90% matched coverage in all three seeds. The matched comparison holds workload fixed and isolates the ranking comparison. At the primary frozen cutoff, 1,500 positive labels were retained as negatives.

**1:15–2:00.** Case-mix reweighting partly accounted for workload drift. The audit also identified three training-matching test images and one training-matching calibration image. Test exclusion preserved the method ordering. Stanford transfer is the remaining study question. The report describes a retrospective technical experiment with a reproducible evidence trail.

## Ten-minute technical presentation

| Time | Content |
|---|---|
| 0–1 | Research question and intended versus observed workload |
| 1–2 | Data units, labels and patient groups |
| 2–3 | Input tensor and pretrained DenseNet head |
| 3–4 | Logits, loss and checkpoint selection |
| 4–5 | Temperature, confidence and MC dropout |
| 5–6 | Frozen versus matched coverage and AURC |
| 6–7 | Three-seed results and patient-bootstrap interval |
| 7–8 | Case-mix reweighting and duplicate sensitivity |
| 8–9 | External provenance, sample size and interpretation limits |
| 9–10 | Reproducibility and one falsifiable next hypothesis |
