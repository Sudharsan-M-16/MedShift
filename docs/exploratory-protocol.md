# Exploratory NIH protocol

Use the saved NIH manifest, duplicate inventory and checkpoints. Keep the original study intact. Remove calibration and test images with exact matches to training from the sensitivity analysis. Refit temperature and referral cutoffs on cleaned calibration predictions only. Compare original and refitted policies on the same cleaned test set.

Compare seed-17 confidence and head dropout, random referral in expectation, and three-checkpoint probability averaging. Evaluate ensemble disagreement both with the ensemble decision and with the seed-17 decision held fixed. Fit the ensemble temperature and cutoffs on cleaned calibration predictions. Retain 80% and 90% matched workloads. Estimate intervals by resampling patients, conditional on model and policy. Use 2,000 draws for headline methods and 1,000 for descriptive subgroups.

For synthetic robustness, choose 256 distinct eligible NIH test patients uniformly with seed 20261204, then select one image per sampled patient with the same generator. Use seed 17, the original temperature and original referral rules. Compare all corruptions with fresh clean predictions on exactly these images. Apply transformations to cached 224×224 grayscale pixels before channel normalization.

| Corruption | Levels |
| --- | --- |
| Brightness gain | 0.75 and 0.50 |
| Contrast around midpoint 127.5 | 0.75 and 0.50 |
| Gaussian noise SD on 8-bit scale | 10 and 25 |
| Gaussian blur radius in pixels | 1 and 3 |
| Effective resolution before bilinear upsampling | 112 and 56 |

Gaussian noise uses one reproducible per-image noise field at both severities. Evaluate 5, 10, 20 and 50 head passes on the same clean subset using nested draws and original decisions. For workload matching compare these rankings at fixed coverage. The original threshold is also applied descriptively to measure finite-pass score drift. Document resident-batch model-only latency median and p95, aggregate throughput and peak allocated GPU memory after warm-up. Keep the ensemble resident and execute its three encoders sequentially. These analyses are post hoc or exploratory. They do not assess real cross-site transfer.

Describe AP/PA, reported age bands (<40, 40–64, 65–120), recorded sex and finding groups (effusion alone, effusion with other findings, other findings, No Finding). Put invalid or missing ages in a separate group. Finding groups condition on the target label and primarily describe error and referral allocation. Store example IDs and image paths locally.
