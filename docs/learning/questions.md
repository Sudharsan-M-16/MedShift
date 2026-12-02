# Interview and defense questions

## Technical interview

1. Why does argument order matter?
2. How can padding become a domain cue?
3. Why can disjoint IDs still leak content?
4. What fails with an unrestricted squeeze?
5. What does parameter sharing buy?
6. How does concatenation differ from residual addition?
7. What task mismatch remains?
8. Why zero gradients?
9. Why avoid sigmoid before fused BCE?
10. Why save optimizer state?
11. Why keep a separate calibration split?
12. Why can AP shift with prevalence?
13. Why can ECE improve while Brier worsens?
14. Can a confident prediction still be wrong?
15. Why can observed referral exceed the target?
16. Why hold the binary decision fixed?
17. What is random referral’s expected risk?
18. What does the residual identify?
19. Which uncertainty does a frozen-fit interval omit?
20. Why make seed 17 primary?
21. What can you conclude about Stanford?
22. Why does a hash check differ from authorization?
23. Which CLI stages write to the model directory?
24. How is the project environment pinned?
25. What does a manifest hash bind?
26. Why does the constant prevalence model have AUROC .5?
27. What does the study use as the baseline for AP?
28. How are ambiguous Stanford labels selected for sensitivity?
29. Why is selection of the first frontal image deterministic?
30. How are paths rooted for the external adapter?
31. Why save logits as well as probabilities?
32. Why is TP plus FN plus deferred positives a useful check?
33. What denominator defines missed positives per 1,000?
34. What happens in a one-class bootstrap draw?
35. How does coverage differ from referral?
36. How does the repository handle a target inside a tie group?
37. How does the report validate prediction provenance?
38. What breaks if rule and checkpoint hashes diverge?
39. Why is the calibration threshold chosen using a ceiling?
40. When are mixed-precision gradients scaled?
41. What happens to the last short batch?
42. What does the early-stop patience counter measure?
43. What is a deterministic comparison under dropout ranking?
44. How would you catch a read-time float precision issue at the threshold boundary?
45. What does pooled DenseNet output feed to the head?
46. How are the source and target comparison units different?
47. How does the replay isolate its inputs?
48. What does benchmark timing include?
49. Why is an archive cache ignored?
50. How would you verify a final report row without importing the evaluator?

## Research defense

1. What evidence would falsify the frozen-transfer hypothesis?
2. How would you report stable risk with sharply increased workload?
3. Could absolute referral drift disappear after reweighting without ranking improving?
4. Why is 13.87% neither a causal adjustment nor the observed referral rate?
5. What explanations could generate the unexplained within-stratum drift?
6. How would you design a prospective duplicate-safe source split?
7. What does calibration overlap still threaten after test exclusion?
8. What could near-duplicate imaging add to the leakage audit?
9. How can report-derived labels and expert labels alter the apparent transfer gap?
10. How would you interpret a 200-study external confidence interval?
11. Which population does the patient bootstrap approximate?
12. When would threshold refitting need to be included in bootstrap resampling?
13. How would you avoid overstating evidence from six correlated comparisons?
14. Why does one hospital per dataset limit attribution?
15. How could portable acquisition confound AP/PA subgroup comparisons?
16. What comparison would isolate the cost of review from reviewer accuracy?
17. If dropout improves AURC but worsens missed positives, which claim survives?
18. When would a label-policy sensitivity result be uninformative?
19. What would a genuinely independent replication require?
20. What is the strongest sentence this report can defend today?
