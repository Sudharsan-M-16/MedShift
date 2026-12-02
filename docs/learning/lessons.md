# Lessons

## 1. Python CLI

- **Prerequisites** — Functions and paths.
- **Intuition** — A command dispatches one pipeline stage.
- **Math** — A stage maps configuration and artifacts to new artifacts.
- **Worked example** — report reads predictions and writes aggregate outputs.
- **Code to read** — `__main__.py::main`, `io.py::configure`. Package files are under `medshift/`.
- **Implementation** — Resolve paths relative to the TOML file and dispatch the parsed subcommand.
- **Your exercise** — Trace --seed from argparse to report.
- **Interview** — Why does argument order matter?
- **Mastery check** — Draw the CLI data flow unaided.

## 2. Image loading

- **Prerequisites** — Pixels and files.
- **Intuition** — Read an intensity grid and put it into a consistent frame.
- **Math** — s=min(224/w,224/h).
- **Worked example** — 400×200 becomes 224×112 with 56 pixels of padding top and bottom.
- **Code to read** — `data.py::fit_image`, `model.py::Radiographs.__getitem__`. Package files are under `medshift/`.
- **Implementation** — PIL decodes grayscale, pads the resized image and the loader normalizes three channels.
- **Your exercise** — Implement padding for a 3×2 toy grid.
- **Interview** — How can padding become a domain cue?
- **Mastery check** — Verify shape and aspect ratio.

## 3. Datasets and splits

- **Prerequisites** — Tables and sets.
- **Intuition** — Keep each patient in exactly one partition.
- **Math** — For distinct splits A and B, patient sets must have empty intersection.
- **Worked example** — Two images from patient 8 follow the same split.
- **Code to read** — `data.py::nih_rows`, `chexpert_rows`, `prepare`. Package files are under `medshift/`.
- **Implementation** — Preserve NIH official test, stratify development by ever-positive patient, select one eligible Stanford frontal image per study.
- **Your exercise** — Implement exact-token parsing and a set intersection check.
- **Interview** — Why can disjoint IDs still leak content?
- **Mastery check** — Explain the duplicate audit.

## 4. Tensors and matrices

- **Prerequisites** — Arrays and multiplication.
- **Intuition** — Axes describe which dimension varies.
- **Math** — z=w·x+b.
- **Worked example** — [2,3] dot [4,5] plus 1 gives 24.
- **Code to read** — `model.py::Radiographs`, `Classifier.forward`. Package files are under `medshift/`.
- **Implementation** — Batch image tensors are N×3×224×224 and logits flatten to length N.
- **Your exercise** — Trace a singleton batch without squeeze.
- **Interview** — What fails with an unrestricted squeeze?
- **Mastery check** — Predict every boundary shape.

## 5. Convolution

- **Prerequisites** — Arrays and dot products.
- **Intuition** — Reuse one kernel over spatial locations.
- **Math** — Output width floor((W+2P-K)/S)+1.
- **Worked example** — A 2×2 all-ones kernel over [[1,2],[3,4]] gives 10.
- **Code to read** — `model.py::Classifier.__init__`. Package files are under `medshift/`.
- **Implementation** — Toy encoder uses Conv2d. DenseNet delegates convolution to torchvision.
- **Your exercise** — Implement valid convolution on a 3×3 matrix.
- **Interview** — What does parameter sharing buy?
- **Mastery check** — Calculate output shape for stride 2.

## 6. CNNs and DenseNet

- **Prerequisites** — Convolution and channels.
- **Intuition** — Dense blocks reuse earlier feature maps.
- **Math** — x_l=H_l(concat(x_0,…,x_(l-1))).
- **Worked example** — 64 channels followed by 32 new channels gives 96.
- **Code to read** — `model.py::Classifier`. Package files are under `medshift/`.
- **Implementation** — Replace torchvision classifier with Identity and attach a single-logit head.
- **Your exercise** — Sketch feature reuse across two layers.
- **Interview** — How does concatenation differ from residual addition?
- **Mastery check** — Trace a feature vector to the head.

## 7. Transfer learning

- **Prerequisites** — Parameters and CNNs.
- **Intuition** — Start with learned features and adapt them.
- **Math** — θ_0=θ_ImageNet before fine-tuning.
- **Worked example** — Existing kernels initialize the encoder while the new head learns effusion.
- **Code to read** — `model.py::Classifier`, `fit_attempt`. Package files are under `medshift/`.
- **Implementation** — Weights initialize a fresh run and AdamW receives all model parameters.
- **Your exercise** — List which tensors would freeze in a head-only variant.
- **Interview** — What task mismatch remains?
- **Mastery check** — Explain why resume avoids initializing pretrained weights again.

## 8. Forward and backward

- **Prerequisites** — Derivatives and tensors.
- **Intuition** — Predict then distribute loss gradients backward.
- **Math** — dL/dw=(dL/dz)x.
- **Worked example** — x=2 and dL/dz=.3 gives gradient .6.
- **Code to read** — `model.py::train_epoch`, `Classifier.forward`. Package files are under `medshift/`.
- **Implementation** — Autocast computes forward values and scaled backward accumulates gradients.
- **Your exercise** — Inspect a weight before and after one update.
- **Interview** — Why zero gradients?
- **Mastery check** — Derive a scalar update by hand.

## 9. BCE with logits

- **Prerequisites** — Logs and probabilities.
- **Intuition** — Penalize wrong confident binary predictions.
- **Math** — L=softplus(z)-yz; ∂L/∂z=σ(z)-y.
- **Worked example** — At z=0,y=1 loss=log 2 and gradient=-.5.
- **Code to read** — `model.py::train_epoch`. Package files are under `medshift/`.
- **Implementation** — Use summed logits loss and normalize over each effective batch window.
- **Your exercise** — Implement numerically stable scalar BCE.
- **Interview** — Why avoid sigmoid before fused BCE?
- **Mastery check** — Handle z=1000 with finite output.

## 10. AdamW

- **Prerequisites** — Gradients and averages.
- **Intuition** — Adapt step size per weight and apply separate decay.
- **Math** — θ←(1−ηλ)θ−ηm̂/(√v̂+ε).
- **Worked example** — With zero update and ηλ=.01, weight 2 becomes 1.98.
- **Code to read** — `model.py::fit_attempt`, `train_epoch`. Package files are under `medshift/`.
- **Implementation** — Restore optimizer and scaler state from the last completed epoch.
- **Your exercise** — Compare one update with and without decay.
- **Interview** — Why save optimizer state?
- **Mastery check** — Explain effective versus physical batch.

## 11. Validation and early stopping

- **Prerequisites** — Training loops.
- **Intuition** — Choose weights on patients separate from final evaluation.
- **Math** — epoch*=argmax validation AP.
- **Worked example** — AP .40,.45,.44 selects epoch 2.
- **Code to read** — `model.py::fit_attempt`, `load_best`. Package files are under `medshift/`.
- **Implementation** — Save best on strict improvement and stop after three misses.
- **Your exercise** — Locate the selected epochs for all three seeds.
- **Interview** — Why keep a separate calibration split?
- **Mastery check** — Explain best versus last checkpoint.

## 12. Classification metrics

- **Prerequisites** — Fractions.
- **Intuition** — Summarize mistakes and how scores rank labels.
- **Math** — Precision=TP/(TP+FP); recall=TP/(TP+FN).
- **Worked example** — TP=2, FP=1, FN=2 gives precision 2/3 and recall 1/2.
- **Code to read** — `metrics.py::retained`, `probability_metrics`. Package files are under `medshift/`.
- **Implementation** — Compute metrics from labels, deterministic class decisions and logits. Report undefined rates when denominators vanish.
- **Your exercise** — Implement confusion counts, then verify them against the tests.
- **Interview** — Why can AP shift with prevalence?
- **Mastery check** — Recreate one saved metrics row.

## 13. Calibration and temperature

- **Prerequisites** — Sigmoid and NLL.
- **Intuition** — Match predicted probability to observed frequency.
- **Math** — p_T=σ(z/T); Brier=mean((p−y)^2).
- **Worked example** — z=2 becomes p≈.73 at T=2.
- **Code to read** — `metrics.py::temperature`, `reliability`, `scored`. Package files are under `medshift/`.
- **Implementation** — Minimize calibration NLL over log T, then apply the fitted T to both cohorts.
- **Your exercise** — Calculate one ECE bin and fit T on toy logits.
- **Interview** — Why can ECE improve while Brier worsens?
- **Mastery check** — Explain ranking invariance.

## 14. Predictive uncertainty

- **Prerequisites** — Bernoulli probabilities.
- **Intuition** — Distinguish ambiguity near the decision boundary from disagreement under model perturbation.
- **Math** — H(p)=−p log p−(1−p)log(1−p).
- **Worked example** — H(.5)≈.693 exceeds H(.9)≈.325.
- **Code to read** — `metrics.py::scored`, `referral.py::assemble`. Package files are under `medshift/`.
- **Implementation** — Binary entropy serves as an ordering check for ordinary confidence.
- **Your exercise** — Plot entropy for five probabilities.
- **Interview** — Can a confident prediction still be wrong?
- **Mastery check** — Separate calibration from error ranking.

## 15. Confidence referral

- **Prerequisites** — Cutoffs and quantiles.
- **Intuition** — Send cases closest to the classification boundary for review.
- **Math** — Accept when |p−.5|≥τ.
- **Worked example** — At p=.60 and τ=.12, defer.
- **Code to read** — `metrics.py::cutoff`, `referral.py::freeze`, `endpoints`. Package files are under `medshift/`.
- **Implementation** — Fit on NIH calibration, accept all ties, carry cutoff to test.
- **Your exercise** — Implement exact percentile selection with tied inputs.
- **Interview** — Why can observed referral exceed the target?
- **Mastery check** — Reproduce 897/8973 from saved calibration.

## 16. Monte Carlo dropout

- **Prerequisites** — Variance and neural layers.
- **Intuition** — Repeat the head under different masks.
- **Math** — SD=sqrt(mean((p_t−mean(p_t))²)).
- **Worked example** — .2 and .4 give population SD .1.
- **Code to read** — `model.py::batch_outputs`, `predict`. Package files are under `medshift/`.
- **Implementation** — Run encoder once, keep batch normalization frozen and sample 20 head outputs. Negate SD to rank acceptance.
- **Your exercise** — Confirm BN buffers stay unchanged on a toy batch.
- **Interview** — Why hold the binary decision fixed?
- **Mastery check** — Explain why head agreement covers limited perturbations.

## 17. Risk–coverage

- **Prerequisites** — Cumulative sums.
- **Intuition** — Read how error changes as more predictions are accepted.
- **Math** — R(k)=Σ_i≤k error_i/k; AURC=mean R(k).
- **Worked example** — Errors [0,1,0] yield risks [0,.5,1/3] and area 5/18.
- **Code to read** — `referral.py::ranking`, `endpoints`, `metrics.py::curve`. Package files are under `medshift/`.
- **Implementation** — Average ordering within ties and interpolate expected errors at requested workload.
- **Your exercise** — Compute the AURC of a tied pair.
- **Interview** — What is random referral’s expected risk?
- **Mastery check** — Explain matched versus frozen coverage.

## 18. Dataset shift

- **Prerequisites** — Conditional probabilities.
- **Intuition** — Different cohorts place different mass near the cutoff.
- **Math** — R_std=Σ_g P_test(g)R_cal(g).
- **Worked example** — A 50/50 mix of 10% and 30% rates gives 20%.
- **Code to read** — `scripts/audit_nih.py::main`. Package files are under `medshift/`.
- **Implementation** — Audit reweights by effusion label and AP/PA view.
- **Your exercise** — Rebuild 13.87% using the four audit strata.
- **Interview** — What does the residual identify?
- **Mastery check** — State one observation and one untested explanation.

## 19. Patient bootstrap

- **Prerequisites** — Sampling with replacement.
- **Intuition** — Resample people with their images intact.
- **Math** — CI=(Q_.025,Q_.975) across draw estimates.
- **Worked example** — Draw A twice and B zero times when A has two images. The draw has four images.
- **Code to read** — `referral.py::patient_draws`, `intervals`. Package files are under `medshift/`.
- **Implementation** — Pair methods on the same draws and draw sites independently.
- **Your exercise** — Implement the two-patient example.
- **Interview** — Which uncertainty does a frozen-fit interval omit?
- **Mastery check** — Explain seed spread versus patient variation.

## 20. Experimental design

- **Prerequisites** — Hypotheses and splits.
- **Intuition** — Freeze rules before viewing held-out outcomes.
- **Math** — Δrisk=R_dropout−R_confidence at matching coverage.
- **Worked example** — 0.1531−0.1488≈0.0043.
- **Code to read** — `evaluation.toml`, `study.py::calibrate`, `evaluate`. Package files are under `medshift/`.
- **Implementation** — Calibration records source and checkpoint hashes. Inference validates policy provenance.
- **Your exercise** — Write your dated external hypothesis and an outcome that would contradict it.
- **Interview** — Why make seed 17 primary?
- **Mastery check** — Separate primary and post hoc analyses.

## 21. Study findings

- **Prerequisites** — Referral and statistics.
- **Intuition** — NIH workload shifted and ranking comparisons favor confidence.
- **Math** — 5667/25596≈22.14% versus 897/8973≈10.00%.
- **Worked example** — Seed 17 confidence retained 2175 errors among 19929 accepted.
- **Code to read** — `report.py::report`, `docs/nih-results/referral-policy.csv`. Package files are under `medshift/`.
- **Implementation** — Report aggregates saved predictions for both targets. The CheXpert mirror audit establishes only local cohort structure.
- **Your exercise** — Recreate one seed comparison and explain which external result is missing.
- **Interview** — What can you conclude about Stanford?
- **Mastery check** — Give the results with denominators and limits.

## 22. Reproducibility and ethics

- **Prerequisites** — Files and hashes.
- **Intuition** — Audit input identity and control what is shared.
- **Math** — Identical bytes yield identical SHA-256 hashes.
- **Worked example** — Three test images matched training despite different patient IDs.
- **Code to read** — `io.py::digest`, `signature`, `scripts/replay_nih.py::main`, `scripts/audit_duplicates.py::main`. Package files are under `medshift/`.
- **Implementation** — Verify hashes and rebuild aggregate outputs. Keep images and patient-level files local.
- **Your exercise** — Run replay and inventory Git-tracked files.
- **Interview** — Why does a hash check differ from authorization?
- **Mastery check** — Explain exactly what a reviewer can reproduce.
