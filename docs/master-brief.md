# MedShift AI 2.0
## Transfer of referral policies for pleural effusion classification

A policy accepts about 90% of NIH calibration images. When carried unchanged to Stanford, how many eligible studies are referred, how many retained predictions are wrong, and how many positive studies receive an incorrect retained negative prediction? A secondary operating point accepts about 80%. Both targets are declared before external evaluation.

### Work in dependency order

| Milestone | Execute | Completion evidence |
| --- | --- | --- |
| Prepare NIH | Reuse the audited frontal cohort, official test list, and disjoint training, validation, and calibration patients. | 112,120 images from 30,805 patients. Source manifest, audit, input hashes and leakage tests. |
| Complete NIH training | Check for an existing worker; resume the saved seed and finish seeds 17, 29 and 43. Use the existing single-logit DenseNet-121, deterministic 224-pixel preprocessing, effective batch 16, AdamW, and early stopping on validation average precision. | One selected checkpoint and history per seed. A constant training-prevalence baseline accompanies the model. |
| Freeze the policy | Fit temperature and both referral cutoffs on NIH calibration patients. Compare confidence with probability SD from stochastic dropout-head passes; batch normalization remains frozen. | Each rules file records checkpoint and manifest hashes, calibration prediction hash, cutoff, achieved referral, tie policy and the evaluation specification. |
| Evaluate NIH | Run held-out inference with the deterministic decision cutoff at 0.5. | Accepted, deferred, accepted errors, retained false negatives and deferred positives reconcile to their denominators. |
| Evaluate Stanford | Obtain authorized original CheXpert small validation files. Audit label and view exclusions. The student records a dated prediction before seeing external outcomes. Carry all source settings unchanged to one eligible frontal image per study. | Frozen-policy results, matched-workload comparisons, independently resampled site differences, and uncertainty-label sensitivity. |
| Interpret and package | Review sampled errors, projection mix, prevalence and label provenance. Rebuild the headline table and figures. The student writes the first interpretation and limitation. | Reproducible repository, paper-style PDF, single-slide poster, evidence-backed résumé bullets, and three-minute oral defense. |

The audited NIH partitions contain 68,744 training images, 8,807 validation images, 8,973 calibration images and 25,596 held-out images. Positive counts are 6,837, 890, 932 and 4,658 respectively. Seed 17 stopped after five epochs and selected epoch 2 by validation average precision. Seeds 29 and 43 also completed training. All three seeds have frozen calibration rules and verified held-out NIH results. [NIH results](nih-results/report.md)

Use the repository README for the commands. Training can run while student exercises progress. Complete each milestone as soon as its evidence is available. CheXpert is the only remaining external data dependency. The patient-level artifacts, images and checkpoints stay local.

### Questions to settle with evidence

1. Does retained error rise at the external site? Report retained risk and retained false negatives per 1,000 eligible cases.
2. Does workload drift? Report referral differences in percentage points relative to achieved NIH calibration and NIH test referral.
3. Does ranking still identify difficult cases? At equal workload compare expected retained risk with random referral. Show the full risk–coverage curves and empirical area under each curve.
4. Does MC dropout improve error ranking over ordinary confidence? Use paired within-cohort patient resamples and compare device time and peak memory. Binary predictive entropy gives the same ordering as distance from 0.5 within numerical precision.
5. Does the treatment of uncertain external labels change these results? Preserve primary binary studies. Among additional frontal studies with uncertain labels only, select one image and remap the same predictions to 0 and to 1. Missing labels stay separate. Report zero informative studies when appropriate.

### Measurement choices

Keep all threshold ties for the frozen comparison. For matched workload, interpolate the expected number of errors when accepting part of a tied group. For AURC, average expected prefix risk over all nonempty prefixes, averaging uniformly within ties. Under random referral, expected prefix risk equals the cohort error rate. Risks are undefined for an empty retained set. The denominator for missed positives per 1,000 is every eligible case. NIH counts images; Stanford counts studies. Referral represents a simulated review workload, and the datasets contain no downstream reviewer outcome.

Seed 17 is the headline run. Use 2,000 clustered patient resamples, paired between methods within each site and independently drawn between sites. Intervals condition on fitted rules and checkpoints. Report seed variation separately. Supporting outcomes include AUROC, average precision, ECE with bin counts, Brier, negative log-likelihood and confusion-derived metrics. Inspect AP/PA sample sizes and positive counts before interpreting subgroup patterns.

### Related experiments and claim boundary

| Source | Relevant overlap | MedShift comparison |
| --- | --- | --- |
| [Cross-dataset referral study, methods appendix](https://storage.googleapis.com/lacuna-pdfs-lunar-airport-385023/pdfs/24/de/24de70e295c0777979207a4a6efc0ec41dd4b6754c7d60f090a749e7d3ae4e60.pdf) | CheXpert source and NIH external data; pleural effusion included; entropy and referral studied. | Reverse the direction, preserve the official NIH test split, and measure frozen workload against both NIH calibration and NIH test. |
| [Uncertainty-based referral for selective chest X-ray classification](https://papers.miccai.org/miccai-2026-sat/paper/MIRASOL_017.pdf) | CheXpert frontal studies and a 20% referral operating point. | Single-finding primary 10% referral and secondary 20%, with retained false negatives per 1,000 cases. |
| [Uncertainty under dataset shift](https://papers.neurips.cc/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html) | Cross-domain reliability of uncertainty estimates. | Separate numerical cutoff transfer from risk at a matched workload. |

The contribution is an auditable retrospective case study. Differences in labels, sampling and case mix limit attribution to a hospital effect. Publication novelty remains open. After the primary analysis, the first optional extension averages predictions from the existing three seeds.

### Student and AI roles

Use the [milestone workbook](study-workbook.md). The student predicts, attempts the core calculation, tests it, and explains a fresh example. The AI owns infrastructure and reproducibility checks, provides hints, and reviews the student's reasoning. For the portfolio, trace every numerical claim to a cohort, seed, method and output row. Label synthetic examples explicitly and disclose AI assistance.

