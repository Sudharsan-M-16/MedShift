# CheXpert access and local-copy determination

The local validation files came from a Kaggle mirror labeled CheXpert-v1.0-small. The structural audit verified 234 readable image references, 200 eligible frontal studies and 64 positive studies. The validation CSV SHA-256 is `aa43403f7bb183a35ae3bb9152896c1fe9a5b297635e0b541e363b776830ec4a`. Those checks establish local dataset structure and file identity for reproducibility.

## Applicable release terms

- **Original v1.0.** The Stanford ML Group's archived v1.0 download page contains the original Stanford School of Medicine Research Use Agreement. Its opening paragraph links individual download registration to acceptance of the agreement. Clause 1 permits personal noncommercial research. Clause 3 allows the authorized user's own verbatim research copy and requires individual registration for another user. Clause 4 requires specific prior written permission to distribute a copy to others. Clause 5 bars sharing the original download link. The grant is expressly given in consideration for agreement to the terms. [Original Stanford v1.0 download-page source](https://github.com/stanfordmlgroup/stanfordmlgroup.github.io/blob/da3b9431bb63e6428c44158a1e9836e99ae8d3ad/competitions/chexpert/index.html#L26)
- **Later AIMI listing.** The official catalog API describes a **v2.0** record with a different label bundle and links the **Open Use of Data Agreement v1.0**. That agreement's version is separate from the dataset version. Its section 1 applies to data made available under that agreement, section 2 permits use and modification, and section 3 conditions redistribution on attribution and specified warranty and liability terms. The v2.0 listing alone does not establish that this named v1.0-small Kaggle mirror is covered. [Official catalog record](https://aimistanford-web-api.azurewebsites.net/datasets/8cbd9ed4-2eb9-4565-affc-111cf4f7ebe2) · [Linked O-UDA PDF](https://aimistanford-web-api.azurewebsites.net/licenses/f1f352a6-243f-4905-8e00-389edbca9e83/view)

## Decision for MedShift

The undergraduate project fits the original agreement's research purpose. The unresolved condition is the research-use grant for this recipient and release. Prior written permission in clause 4 concerns the distributor. I found no express clause that separately forbids you from using a mirror after obtaining a grant that covers those files. The mirror's provenance does not establish that grant. Hugging Face access is unnecessary for this experiment.

To reuse the existing files, obtain Stanford's confirmation that your research-use permission covers this v1.0-small validation copy. Alternatively, obtain the validation CSV and images through the Stanford route under the applicable terms. Only the validation material is needed. [Stanford AIMI dataset access](https://aimi.stanford.edu/datasets/chexpert-chest-x-rays)

No target inference was run during the original terms review. The user later elected to run an exploratory local evaluation of the existing Kaggle mirror. See the [results and provenance](chexpert-mirror-results/README.md). Stanford authorization and official-release equivalence remain unverified.
