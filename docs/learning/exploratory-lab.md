# Advanced defense lab

Start with the [exploratory protocol](../exploratory-protocol.md). Trace `scripts/explore_nih.py` from verification of the original hashes to the new aggregate outputs. Keep your answers in a scratch document.

1. **Duplicate sensitivity.** Given calibration confidences [.01,.10,.30,.35,.46] and 80% target, find the cutoff. Remove the first observation, refit, and trace how the new rule affects [.05,.15,.40]. Explain why deleting test duplicates and refitting on cleaned calibration answer different questions.
2. **Ensemble classification and ranking.** For probabilities [.1,.7,.8], compute mean and population SD. Compare decisions against the first model, then hold that decision fixed and use the SD only for ranking. Explain what a comparison of full ensemble performance can and cannot attribute to uncertainty estimation.
3. **Random referral.** Derive the expected retained errors, deferred positives and retained false negatives for uniform retention. Try 16 retained images from a cohort of 20 with five errors, three false negatives and six positives.
4. **Profiling.** Calculate images per second from 30 synchronized latencies and batch size. Explain why the reciprocal of median latency is a different estimand. Compare the head-pass cost with three sequential encoder passes.
5. **Corruption experiment.** Implement shared noise at two severities before normalization. Verify reproducibility and predict a change in either probability or referral. Explain why the resulting comparison does not establish transport to Stanford.
6. **Subgroups.** Recalculate one AP/PA or age row with its denominator. Identify a subgroup result that is unstable, mechanically affected by conditioning on label, or compatible with multiple explanations.
7. **Defense.** Explain which inputs are hashed, what was frozen, what was refitted, and which conclusions the data support. Then give the strongest objection to your own interpretation.

Interview prompts: Why can head-pass ranking change if the classifier stays fixed? What uncertainty do the subgroup intervals capture? What metadata can distort age or sex comparisons? How would one test the effect of fitting cutoffs under a different corruption?

Mastery check: independently regenerate one table, make a defensible claim from it, name a rival explanation, and describe the data required to distinguish them.
