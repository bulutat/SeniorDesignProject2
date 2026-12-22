# 6. RESULTS: EVALUATION (DRAFT, 19 DECEMBER 2026)

This section reports what has been measured so far on the current data set of 400 listings, 200 refrigerators and 200 washing machines. Parts marked **[NOT MEASURED YET]** depend on human labels or participants and contain no estimates.

Table E1. Status of each evaluation

| Evaluation | Measure | Status |
|---|---|---|
| Data coverage | Share of products with a known value | Measured |
| Stability of the ranking | Kendall's τ, top-10 overlap, changed labels | Measured |
| Shopping assistant | Right products, right counts, answer time | Measured |
| Review analysis (rules, TF-IDF, BERTurk) | Cohen's κ; precision, recall, F1 | Not measured: the reviews are not labelled yet |
| Agreement of the score with people | Accuracy, macro F1, Spearman | Not measured: the products are not labelled yet |
| SHAP for a trained model | SHAP values per criterion | Not measured: no trained scoring model yet |
| User study | Comprehension, trust, Wilcoxon test | Not carried out yet |

## 6.1. Data Coverage

Table E2. Products with a known value

| Value | Refrigerators (of 200) | Washing machines (of 200) |
|---|---|---|
| Price | 200 | 200 |
| Energy class | 181 | 180 |
| Capacity | 140 | 199 |
| Annual electricity use, and therefore lifetime cost | 36 | 36 |
| Noise level | 20 | 28 |
| Average user rating | 196 | 200 |
| Median number of cleaned reviews per product | 13.5 | 21 |

Lifetime cost is the weakest input. It can be calculated for 72 of the 400 products, or 18%. For the other 82% the criterion is filled with the category median, so it does not separate those products from each other although it carries a weight of 0.25 or 0.20. Of the 361 known energy classes, 72 come from EPREL or the manufacturer's label. The other 289 were stated by the seller, 270 in the product data and 19 in the product title. One seller-provided class was checked against the manufacturer's page and proved wrong: class A was stated, while the manufacturer gives class E. After the correction that product fell from first to eleventh place.

## 6.2. Scores and Labels

Labels are relative to the category. The top quarter is labelled Recommended, the bottom quarter Not recommended and the rest Neutral. Products with fewer than five reviews receive no verdict and are shown as Low data.

Table E3. Scores and labels

| | Refrigerators | Washing machines |
|---|---|---|
| Mean score ± standard deviation | 64.0 ± 4.5 | 77.7 ± 5.0 |
| Lowest and highest score | 51.7 and 79.5 | 53.5 and 92.4 |
| Recommended | 46 | 47 |
| Neutral | 79 | 73 |
| Not recommended | 26 | 36 |
| Low data | 49 | 44 |

The service criterion hardly separates products: its mean is 0.99 in both categories, with standard deviations of 0.03 and 0.05. Either few buyers report service problems or the rule-based extractor misses them. The labelled test set is needed to tell these two explanations apart.

## 6.3. Stability of the Ranking

Each scenario changes one assumption and recalculates the ranking within the category. A Kendall's τ of 1 means that the order did not change.

Table E4. Sensitivity of the ranking (R: refrigerators, W: washing machines)

| Scenario | τ (R / W) | Top 10 kept (R / W) | Labels changed of 200 (R / W) |
|---|---|---|---|
| Electricity price −50% | 0.994 / 0.997 | 10 / 10 | 0 / 1 |
| Electricity price +50% | 0.995 / 0.997 | 10 / 10 | 0 / 1 |
| Lifetime 8 years | 0.995 / 0.998 | 10 / 10 | 1 / 1 |
| Lifetime 15 years | 0.998 / 0.998 | 10 / 10 | 0 / 1 |
| Service weight −50% | 0.985 / 0.976 | 10 / 10 | 2 / 1 |
| Lifetime cost weight −50% | 0.932 / 0.971 | 9 / 9 | 13 / 3 |
| Price weight −50% | 0.912 / 0.925 | 9 / 9 | 8 / 10 |
| Durability weight −50% | 0.889 / 0.885 | 9 / 7 | 14 / 19 |
| Energy weight −50% | 0.851 / 0.919 | 9 / 10 | 16 / 15 |
| Equal weights | 0.843 / 0.868 | 9 / 7 | 14 / 19 |

The ranking is almost insensitive to the electricity price and the assumed lifetime. This result should be read with care, because lifetime cost is known for only 36 products per category and the median used for the others barely changes their order. The weights matter much more. In the worst scenario 19 of 200 labels change, and the choice of weights therefore needs the justification that the AHP judgements are meant to provide. The present weights are still drafts.

## 6.4. Shopping Assistant

Two designs of the assistant were compared on the same data, the same 25 questions and the same language model (gemini-3.5-flash-lite). In the first design the model received the table of products and did the filtering and ranking itself. In the second design the model only translates the question into conditions, while program code filters, ranks, counts and writes the answer. The correct answer to every question is computed from the database. Each question was asked twice.

Table E5. Comparison of the two assistant designs

| Measure | First design | Second design |
|---|---|---|
| Answers with the right products | 42 of 50 (84%) | 50 of 50 (100%) |
| Questions right in both runs | 19 of 25 | 25 of 25 |
| Same products in both runs | 12 of 25 | 25 of 25 |
| Right coverage and tie counts | 2 of 8 | 8 of 8 |
| Median answer time | 1.5 s | 1.0 s |

Typical errors of the first design were numerical. It offered a product at 20,005 TL for the request "below 20,000 TL" and named a machine at 33,500 TL as the cheapest although one at 27,499 TL met the same conditions. Such errors did not occur in the second design, because the language model no longer performs comparisons.

The 100% result describes this question set only. The questions and the prompt were written by the same person, and some examples in the prompt resemble the questions. An independent set of questions, written without access to the prompt, is needed before any claim about general accuracy. **[NOT MEASURED YET]**

## 6.5. Review Analysis

**[NOT MEASURED YET]** A pool of 400 reviews was selected from the earlier data set of 80 products. Each of the two annotators labels 250 of them, and 100 are shared to measure agreement. The test set contains 100 randomly chosen reviews. Agreement is to be reported first, followed by the three extractors on the same test set.

Table E6. Review analysis on the test set (to be filled in)

| Method | Precision | Recall | F1 |
|---|---|---|---|
| Rule-based | – | – | – |
| TF-IDF with logistic regression | – | – | – |
| BERTurk | – | – | – |

At present the scores use the rule-based extractor, whose accuracy is unknown.

## 6.6. Agreement with Human Judgement

**[NOT MEASURED YET]** The file for product labels is empty. Until it is filled in, no statement can be made about whether the score agrees with the judgement of people, and no scoring model can be trained or compared with the weighted sum.

## 6.7. Explanations

The current score is a weighted sum. The contribution of each criterion, its weight multiplied by the difference from the category mean, is therefore also its exact SHAP value when the category serves as background. An automated test checks for every sample product that the points add up to the score, and that the contributions add up to the difference from the category average. This shows that the explanations are faithful to the calculation. It does not show that people understand them.

**[NOT MEASURED YET]** SHAP values for a trained model require the product labels of Section 6.6.

**[NOT MEASURED YET]** The user study with 10 to 15 participants has been designed but not carried out. It compares a version showing only the score with a version that also shows explanations. Comprehension and ratings will be compared with the Wilcoxon signed-rank test.

## 6.8. Limitations

- All prices were collected at one point in time and may have changed.
- The electricity and water tariffs exclude taxes, while shop prices include them. Lifetime cost is therefore slightly understated.
- The 12-year lifetime of refrigerators is an assumption without a source.
- About 370 distinct models are behind the 400 listings, so some models appear more than once.
- Every review shown on the n11 product pages has five stars (306 after cleaning), which points to a selection effect in what the shop displays.
