# MedShift study workbook

Keep your answers in your own local copy. For each exercise, record your prediction, the result you observed, and one sentence explaining the difference. Ask for a hint whenever you need one. Use the reference implementation after your first attempt.

| Milestone | Your experiment | Check your work |
| --- | --- | --- |
| Labels and leakage | Inspect the first ten rows of the NIH metadata. Label two examples, trace a patient with repeat images, and count positives in one split. | Compare against the prepared manifest and cohort audit. Explain what the label means for a single image. |
| Training | Follow one batch from pixels to loss. Try a training step with and without an optimizer update. Pick a checkpoint from the real seed-17 history. | Compare a weight before and after each trial. Identify the column you used to choose the checkpoint. |
| Evaluation | For labels [0, 1, 1, 0] and probabilities [0.1, 0.8, 0.4, 0.6], compute the confusion counts, precision, recall, F1, and one Brier contribution at a threshold of 0.5. | Compare against the metrics module and explain each denominator. Repeat at 0.7. |
| Calibration | Rescale logits [-2, -0.5, 1, 2] at temperatures 0.5 and 2. Predict what happens to rank and probability. Try repeated dropout inference on one batch. | Check rank and probability numerically, then inspect which layers vary across passes. |
| Transfer | Pick ten NIH predictions, rank them by uncertainty and defer two. Record your Stanford prediction below before inspecting external results. | Reproduce accepted cases, accepted errors and deferred positives. Compare a fixed cutoff with matched coverage. |
| Defense | Draft the report and poster around one comparison. Trace every résumé number to a table. Practice a three-minute defense. | Rebuild the headline result from saved predictions. Name one alternate explanation and one observation that would change your conclusion. |

## First attempt

Open the NIH metadata CSV in the project data folder. Two finding strings in its first ten rows are `Cardiomegaly|Effusion` and `Cardiomegaly|Emphysema`. Assign each a binary label for this study. What does a negative label establish? Write your reasoning before looking at the implementation. Then test it on a third row.

## Before viewing Stanford results

Date and author:

At the fixed NIH confidence cutoff, I expect Stanford coverage to be ___ because ___.

I expect accepted error and deferred positives to change as follows: ___.

An observation that would surprise me is ___.

## Portfolio evidence

For your paper-style PDF, draft the question, cohort counts, frozen protocol, headline comparison, uncertainty intervals and limitations. Cite NIH, Stanford and the methods papers linked in the README. Record what you wrote, what Codex assisted with, and what you verified.

For the one-slide poster, use one risk–coverage figure and the three headline counts, each labeled by cohort and denominator. For each of two or three résumé bullets, record the underlying result file and row. For the interview, practice explaining why the splits are by patient, why temperature is fitted separately, and what happened to positive cases when the model deferred.

## Research defense session · try these before reading the manuscript

Use a scratchpad. Spend about 45 minutes on the first attempt; ask the AI for one hint at a time. Keep your prediction beside the check so you can see what changed.

1. **Trace the model (7 min).** Draw one path from a grayscale PNG to a logit, probability, binary prediction and referral decision. Mark the tensor dimensions at the input and classifier head. Point to the only stochastic layer during MC inference. Check your sketch against `Classifier` and `batch_outputs`.
2. **Calculate the policy (8 min).** Use probabilities [0.10, 0.38, 0.49, 0.60, 0.92] and labels [1, 0, 1, 0, 1]. Keep predictions with distance from 0.5 at least 0.12. Calculate retained errors, deferred positives and retained false negatives per 1,000 eligible cases. State how you handle the boundary using exact decimal arithmetic. Repeat at 0.14. Which denominators changed?
3. **Explain calibration (5 min).** Divide logits [-2, -0.4, 0.6, 3] by a temperature of 2. Predict what happens to probability, classification and uncertainty ordering before using a calculator. Give an example of a calibration improvement that leaves ranking unchanged.
4. **Investigate workload (8 min).** Use the four label/view groups in the NIH audit. Reconstruct the 13.87% standardized rate from the calibration rates and test counts. Write one sentence supported by the arithmetic and one possible cause that the arithmetic cannot identify.
5. **Compare methods (5 min).** Pick seed 29 and a workload. Explain why comparing the two frozen-cutoff risks answers a different question from comparing matched risks. Propose one possible reason for the confidence advantage and a measurement that could disprove it.
6. **Defend the statistics (6 min).** Imagine patient A has two images and patient B has one. Draw two patients with replacement. List the images in each possible resample and compare this with resampling individual images. Explain separately what varying the training seed tests.
7. **Defend a limitation (4 min).** Explain why a missing effusion token cannot establish absence of disease. Then explain how two files can cross splits even when the sets of patient identifiers are disjoint. Name the check needed for each claim.
8. **Make your prediction (2 min).** Complete the dated Stanford prediction above in your own words. Give an expected direction or range, a reason and a result that would change your mind.

Self-check: reproduce one table row unaided, trace it to code, and name an alternative explanation. For your first reply to the tutor, send your answers to exercise 2, including the total number of eligible cases.
