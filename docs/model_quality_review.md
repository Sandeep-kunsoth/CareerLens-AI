# CareerLens AI Model Quality Review

**Review date:** 2026-12-01
**Scope:** Read-only investigation using the supplied evaluation archive. The trained model and metadata were not modified, and no retraining was performed.

## Summary

The exported classifier is a complete scikit-learn pipeline, and its 24 classifier labels match the labels recorded in the model metadata. The supplied archive contains train, validation, and test splits plus evaluation reports. The test report metrics match the metadata, and the saved predictions match the loaded model on all 373 test examples.

The test set has an accuracy of **75.34%** and macro F1 of **70.78%**. The weakest category is `BPO` (F1 0.000, support 3). The most frequent confusion is `FINANCE` → `ACCOUNTANT` (6 examples). A reproducible follow-up near-duplicate screen found three very high-similarity train/test pairs, making evaluation leakage a credible concern, although source-level duplication cannot be proven from the artifacts alone.

## Verified model and compatibility

- Metadata: [`backend/trained_models/model_metadata.json`](../backend/trained_models/model_metadata.json)
- Model: `backend/trained_models/resume_classifier.joblib` (27,298,421 bytes)
- Serialized steps: `TfidfVectorizer` followed by `RandomForestClassifier`; the complete vectorization and classification pipeline is loaded.
- All 24 classifier labels exactly match the metadata categories:
  `ACCOUNTANT`, `ADVOCATE`, `AGRICULTURE`, `APPAREL`, `ARTS`, `AUTOMOBILE`,
  `AVIATION`, `BANKING`, `BPO`, `BUSINESS-DEVELOPMENT`, `CHEF`,
  `CONSTRUCTION`, `CONSULTANT`, `DESIGNER`, `DIGITAL-MEDIA`, `ENGINEERING`,
  `FINANCE`, `FITNESS`, `HEALTHCARE`, `HR`, `INFORMATION-TECHNOLOGY`,
  `PUBLIC-RELATIONS`, `SALES`, `TEACHER`.
- Recorded scikit-learn version: **1.6.1**. The project venv also uses **1.6.1**.
- Metadata records Python **3.13.18**; the current venv is Python **3.12.10**. Loading and prediction were verified in the current venv, but this Python-version difference remains a compatibility consideration.
- Verified TF-IDF settings: lowercase enabled, no accent stripping, token pattern `(?u)\b\w\w+\b`, and unigram/bigram features. The token pattern excludes single-character tokens.

The API cleaner applies conservative Unicode, whitespace, and control-character normalization. The saved pipeline performs its own lowercase and TF-IDF processing. The original Colab preprocessing code is not available locally, so equivalence of all training-time cleaning steps cannot be verified.

## Reproduced predictions

Predictions below were produced by the existing model from synthetic text. The `predict_proba` values are Random Forest class vote proportions; they are **not calibrated confidence estimates**.

| Input | Characters | Nonzero TF-IDF features | Predicted category | Top class score |
|---|---:|---:|---|---:|
| Short Python/ML resume | 139 | 15 | `CONSTRUCTION` | 0.11 |
| Longer software/ML resume | 469 | 44 | `ENGINEERING` | 0.15 |
| Accounting resume | 285 | 49 | `ACCOUNTANT` | 0.40 |
| Teaching resume | 294 | 38 | `TEACHER` | 0.51 |
| Construction resume | 246 | 36 | `CONSTRUCTION` | 0.62 |

For the longer technical resume, `AVIATION` scored 0.11 and
`INFORMATION-TECHNOLOGY` scored 0.09 behind `ENGINEERING` at 0.15. This is
consistent with weak separation among plausible categories for that sample,
but one synthetic example cannot establish category overlap in the test set.
The short sample has fewer active TF-IDF features than the longer example,
which supports sparse input as one possible factor; it does not prove that
shortness caused the `CONSTRUCTION` prediction.

The evaluation set adds context: there is one `ENGINEERING` →
`CONSTRUCTION` error and no `INFORMATION-TECHNOLOGY` → `CONSTRUCTION`
errors. The engineering error is a long resume (5,451 characters, 476 active
features), with `CONSTRUCTION` receiving a 0.37 vote proportion versus 0.25
for `ENGINEERING`. Shortness therefore cannot explain every such error, and
the exact cause for that example is unproven.

For the 139-character synthetic technical sample, none of the 1,736 training
resumes or 373 test resumes is as short, and none has 15 or fewer active
features. Median training resume length is 5,549 characters with 491 active
features; the sample has 15. Its top model vote is only 0.11, followed by
`TEACHER` and `AVIATION` at 0.10 and `INFORMATION-TECHNOLOGY` at 0.09.
This is strong evidence that the short prompt is far outside the training
length/feature distribution and receives a diffuse prediction. It makes
out-of-distribution sparsity a plausible contributor, but does not explain
why `CONSTRUCTION` narrowly ranks first.

## Supplied evaluation artifacts and results

The supplied ZIP was extracted to the ignored private folder
`private/evaluation/career_lens_evaluation/`. It contains `train.csv`,
`validation.csv`, `test.csv`, `test_predictions.csv`,
`category_distribution.csv`, `classification_report.json`, and
`confusion_matrix.png`. No resume text or identifying row data is included in
this report.

| Split | Rows | Categories | Per-category count range |
|---|---:|---:|---:|
| Train | 1,736 | 24 | 15–84 (5.60×) |
| Validation | 372 | 24 | 4–18 (4.50×) |
| Test | 373 | 24 | 3–18 (6.00×) |
| Combined | 2,481 | 24 | 22–120 (5.45×) |

The test metrics independently read from `classification_report.json` are:

| Metric | Test result |
|---|---:|
| Accuracy | 75.335% |
| Macro precision | 76.131% |
| Macro recall | 70.801% |
| Macro F1 | 70.784% |
| Weighted precision | 77.484% |
| Weighted F1 | 74.235% |

The model's predictions were recomputed from the supplied test resumes; all
373 match `test_predictions.csv`, and the recomputed accuracy matches the
report. The weakest test categories by F1 are:

| Category | F1 | Support |
|---|---:|---:|
| BPO | 0.000 | 3 |
| ARTS | 0.476 | 15 |
| AUTOMOBILE | 0.571 | 5 |
| FINANCE | 0.606 | 18 |
| HEALTHCARE | 0.611 | 18 |
| AGRICULTURE | 0.615 | 9 |

`BPO` has zero recall; `ARTS` recall is 0.333. The most frequent confusion
pairs are `FINANCE` → `ACCOUNTANT` (6), `CONSULTANT` → `ACCOUNTANT` (3), and
`FITNESS` → `SALES` (3). These show adjacent or overlapping role labels as a
likely evaluation challenge; the counts alone do not prove that label
definitions are defective.

### Duplicate and leakage screen

The prior review recorded five near-duplicate candidates, but its exact
vectorizer settings and row identifiers were not preserved. Re-running the
screen with explicit settings—word-boundary character TF-IDF (`char_wb`),
3–5 character n-grams, `min_df=2`, `max_features=200000`, cosine threshold
0.90—found seven candidates. The changed count and scores show that candidate
selection is sensitive to screening configuration; the results below are the
reproducible follow-up, not a claim that the earlier values can be mapped
exactly to rows.

| Split pair | Category | Cosine similarity | Normalized sequence ratio | Text lengths |
|---|---|---:|---:|---:|
| Train–test | SALES | 0.9983 | 0.9983 | 6,300 / 6,269 |
| Train–test | AGRICULTURE | 0.9846 | 0.9682 | 4,954 / 4,818 |
| Train–test | CHEF | 0.9747 | 0.9511 | 1,319 / 1,308 |
| Validation–test | INFORMATION-TECHNOLOGY | 0.9820 | 0.9364 | 8,220 / 8,955 |
| Validation–test | HR | 0.9808 | 0.9392 | 6,346 / 6,054 |
| Train–test | ACCOUNTANT | 0.9435 | 0.8158 | 5,065 / 5,607 |
| Train–test | AGRICULTURE | 0.9263 | 0.5766 | 4,860 / 5,698 |

The sequence ratio is a secondary `SequenceMatcher` comparison after Unicode
NFKC normalization, case folding, and punctuation/whitespace normalization;
resume contents are not reproduced here. A normalized exact-text comparison
found no exact cross-split duplicates. All seven candidate pairs share their
category. The SALES, AGRICULTURE, and CHEF train/test pairs also have very
high sequence ratios, consistent with near-identical resume text crossing
the evaluation boundary. These three pairs provide meaningful evidence for a
possible leakage concern and possible optimistic test metrics. They do not
prove that the examples are the same source resume: repeated templates or
synthetic variants remain possible. The additional ACCOUNTANT and
AGRICULTURE pairs have notably lower sequence ratios, so their high n-gram
scores alone are weaker evidence of duplicate resumes.

The validation/test INFORMATION-TECHNOLOGY and HR pairs are also highly
similar. If the test set influenced model or threshold selection through
validation, these could weaken the independence of that evaluation as well.
The archive has no stable source IDs or split provenance, so the magnitude
of any score inflation cannot be established.

### Training preprocessing and split logic

The project does not contain the original training or split-generation
implementation. All eight notebooks under `ml-research/notebooks/` have zero
code cells, and `ml-research/scripts/train_models.py` is only a placeholder
docstring. The local `ml-research/README.md` describes these notebooks as
sections to be implemented. No project training source was found defining
`train_test_split`, stratification, data grouping, or a split seed.

Inspection of the serialized model confirms a `TfidfVectorizer` followed by
a `RandomForestClassifier`. The vectorizer lowercases, uses token pattern
`(?u)\b\w\w+\b`, unigram/bigram features, and a 10,000-feature cap. The
classifier itself has `random_state=42`. That seed makes the estimator's
randomized fitting reproducible; it is **not evidence** that train/validation/
test splits used `random_state=42`, nor that the splits were stratified or
grouped.

The API's current [text cleaner](../backend/app/resume_processing/text_cleaner.py)
applies NFKC normalization and removes invisible/control formatting before
normalizing whitespace. The saved vectorizer's settings are observable, but
the Colab-time text cleaning and exact order of preprocessing versus splitting
are unavailable. Therefore training/API preprocessing equivalence and whether
the vectorizer was fitted only on training data cannot be verified.

### Technical resumes predicted as CONSTRUCTION

In the held-out test set, `ENGINEERING` → `CONSTRUCTION` occurs once and
`INFORMATION-TECHNOLOGY` → `CONSTRUCTION` occurs zero times. `CONSTRUCTION`
has 17 actual examples: 15 correctly classified, one predicted as `DESIGNER`,
and one as `ENGINEERING`. Two non-construction examples (`ACCOUNTANT` and
`ARTS`) are also predicted as `CONSTRUCTION`. This yields 0.882 recall and
0.833 precision for `CONSTRUCTION`.

The one technical-to-construction test error is not short or sparse, so a
short-input explanation is incomplete. Possible contributors include
overlapping vocabulary and the model's learned associations in that
particular resume, but identifying the terms responsible requires reviewing
the training-time preprocessing and the source example under the project's
privacy controls. The available aggregate evidence does not establish
class-wide construction bias: the `INFORMATION-TECHNOLOGY` test errors do
not map to `CONSTRUCTION`.

## Still missing for a complete audit

- The original Colab training notebook/code, split seed/stratification
  settings, and exact preprocessing pipeline used before model fitting are
  unavailable; therefore training/API preprocessing equivalence and split
  isolation cannot be confirmed.
- Stable non-identifying source IDs, split-generation method, and duplicate
  grouping policy are not in the archive. They are needed to determine
  whether high-similarity pairs are repeated source resumes or template
  lookalikes.
- No category definition guide or original labeling instructions were
  supplied, so category-boundary quality cannot be adjudicated.
- The project-local dataset/report files remain empty scaffolds; the supplied
  archive is the evidence used for this review.

## Recommendations

1. Before relying on the test score, resolve the three very high-similarity
   train/test candidates using source IDs or privacy-controlled source
   inspection. If they are the same underlying resumes or variants, rebuild
   splits by source-resume group so they cannot cross boundaries.
2. Obtain the original training notebook and split/preprocessing code, then
   verify stratification, split-before-fit ordering, and equivalence with API
   cleaning and the saved pipeline.
3. Review label definitions and adjudicate recurring boundary errors,
   especially `FINANCE`/`ACCOUNTANT` and `CONSULTANT`/`ACCOUNTANT`.
4. For a future approved training experiment, compare class-weighted or
   carefully resampled training, a TF-IDF linear classifier baseline, and the
   current Random Forest using grouped, stratified validation. Keep the test
   set untouched until final comparison; report per-class metrics and
   technical-category error analysis.
5. Add a low-evidence/abstention path for short or ambiguous inputs only after
   validating its threshold on held-out data. The current vote proportions
   should not be presented as calibrated confidence.

**Retraining recommendation:** A controlled, leakage-resistant retraining
and evaluation experiment is warranted before treating the current test
metrics as dependable, because three high-similarity train/test pairs are
strong near-duplicate candidates and the split implementation is unavailable.
First confirm their provenance and recover the original preprocessing and
split logic; then group related resumes before creating new splits and compare
the current model with alternatives. Do not replace the current model until
that experiment is approved and shows a meaningful improvement. The current
model, metadata, and working endpoints remain unchanged; no retraining was
performed.
