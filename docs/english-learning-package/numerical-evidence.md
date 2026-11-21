# Existing experiments — complete numerical evidence

These tables come from existing experiment outputs. The models were not retrained for this appendix.

## 2014 validation

| Task | Family | Parameter | Validation metric | Training rows |
| --- | --- | --- | --- | --- |
| Regression | Linear | 10.0000 | 2.9844 | 69456 |
| Regression | Linear | 100.0000 | 2.9787 | 69456 |
| Regression | Linear | 1000.0000 | 2.9644 | 69456 |
| Regression | Tree | 15.0000 | 2.5964 | 69456 |
| Regression | Tree | 31.0000 | 2.4308 | 69456 |
| Classification | Linear | 0.0100 | 78.7754 | 69456 |
| Classification | Linear | 0.1000 | 78.7292 | 69456 |
| Classification | Linear | 1.0000 | 78.7820 | 69456 |
| Classification | Tree | 15.0000 | 81.1716 | 69456 |
| Classification | Tree | 31.0000 | 81.6052 | 69456 |

## 2014 baselines

| Lag (days) | MAPE (%) | MAE (MW) | Accuracy (%) | Balanced accuracy (%) |
| --- | --- | --- | --- | --- |
| 1 | 4.9350 | 394.4224 | 73.9041 | 73.9862 |
| 7 | 4.9339 | 401.2561 | 74.2466 | 74.2818 |

## 2015–2026 full-history summary (through October)

| Model or strategy | MAPE (%) | MAE (MW) | Accuracy (%) | Balanced accuracy (%) |
| --- | --- | --- | --- | --- |
| Frozen linear | 5.1110 | 381.5100 | 72.0741 | 69.7470 |
| Frozen tree | 4.0589 | 302.8212 | 75.7385 | 73.7653 |
| Same slot yesterday | 6.1501 | 470.6383 | 73.8104 | 73.4206 |
| Same slot last week | 7.4217 | 569.7349 | 70.8068 | 70.4167 |
| Periodic expanding window | 3.4104 | 255.6414 | 78.5863 | 77.6776 |
| Periodic sliding window | 3.4318 | 258.0953 | 77.8257 | 76.8642 |
| Triggered sliding window | 3.4086 | 256.6293 | 78.4889 | 77.5081 |
| Selected frozen pair | 4.0589 | 302.8212 | 75.7385 | 73.7653 |

## Selected model pair — development and later check

| Period | MAPE (%) | MAE (MW) | Accuracy (%) | Balanced accuracy (%) |
| --- | --- | --- | --- | --- |
| Development 2015–2024 | 3.2163 | 246.4251 | 78.0945 | 76.9235 |
| Reserved check 2025–2026 | 4.4703 | 305.9659 | 81.2718 | 81.2058 |

## 2014 feature ablation

| Task | Feature design | Feature count | Validation metric |
| --- | --- | --- | --- |
| Regression | All features | 79 | 2.4308 |
| Regression | Without weather | 58 | 2.8710 |
| Regression | Without neighbouring market features | 55 | 2.4727 |
| Regression | Without calendar | 60 | 3.3209 |
| Classification | All features | 79 | 81.6052 |
| Classification | Without weather | 58 | 80.9501 |
| Classification | Without neighbouring market features | 55 | 81.4504 |
| Classification | Without calendar | 60 | 81.1684 |

## Monthly confidence interval widths

| Model or strategy | Metric | Median independent interval width | Median whole-day interval width | Median monthly width ratio |
| --- | --- | --- | --- | --- |
| Same slot yesterday | MAPE (%) | 0.6068 | 2.4487 | 4.0745 |
| Same slot yesterday | Accuracy (%) | 4.5122 | 8.2686 | 1.8434 |
| Same slot last week | MAPE (%) | 0.6934 | 2.5658 | 4.1323 |
| Same slot last week | Accuracy (%) | 4.6647 | 11.1602 | 2.3990 |
| Frozen linear | MAPE (%) | 0.4263 | 1.4584 | 3.2781 |
| Frozen linear | Accuracy (%) | 4.5605 | 10.3847 | 2.2885 |
| Selected frozen pair | MAPE (%) | 0.3846 | 1.3107 | 3.2648 |
| Selected frozen pair | Accuracy (%) | 4.3788 | 9.8373 | 2.2638 |
| Frozen tree | MAPE (%) | 0.3846 | 1.3005 | 3.2465 |
| Frozen tree | Accuracy (%) | 4.3788 | 9.8399 | 2.2435 |
| Periodic expanding window | MAPE (%) | 0.3429 | 1.1430 | 3.2118 |
| Periodic expanding window | Accuracy (%) | 4.1908 | 8.5358 | 2.0401 |
| Periodic sliding window | MAPE (%) | 0.3391 | 1.1033 | 3.3787 |
| Periodic sliding window | Accuracy (%) | 4.2252 | 8.6883 | 2.0934 |
| Triggered sliding window | MAPE (%) | 0.3251 | 1.1067 | 3.2812 |
| Triggered sliding window | Accuracy (%) | 4.1766 | 8.5383 | 2.0476 |

## Historical complete-week analogues

| Task | Strategy | Metric | Weeks | Median | Empirical 2.5th percentile | Empirical 97.5th percentile | Interpretation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Regression | Periodic expanding window | MAPE (%) | 96 | 4.1714 | 2.3346 | 8.1393 | Historical weekly range with uncalibrated future coverage |
| Classification | Periodic expanding window | Balanced accuracy (%) | 96 | 80.6759 | 66.3961 | 93.0025 | Historical weekly range with uncalibrated future coverage |

## Retraining counts

| Strategy | Task | Count |
| --- | --- | --- |
| Periodic expanding window | Classification | 6 |
| Periodic expanding window | Regression | 6 |
| Periodic sliding window | Classification | 6 |
| Periodic sliding window | Regression | 6 |
| Triggered sliding window | Classification | 6 |
| Triggered sliding window | Regression | 6 |
