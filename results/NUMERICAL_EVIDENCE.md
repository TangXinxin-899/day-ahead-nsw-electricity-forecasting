# Computed numerical evidence

Tables generated from experiment outputs.

## 2014 validation

| task | family | param | validation_metric | n_train |
| --- | --- | --- | --- | --- |
| reg | linear | 10.0000 | 2.9844 | 69456 |
| reg | linear | 100.0000 | 2.9787 | 69456 |
| reg | linear | 1000.0000 | 2.9644 | 69456 |
| reg | tree | 15.0000 | 2.5964 | 69456 |
| reg | tree | 31.0000 | 2.4308 | 69456 |
| clf | linear | 0.0100 | 78.7754 | 69456 |
| clf | linear | 0.1000 | 78.7292 | 69456 |
| clf | linear | 1.0000 | 78.7820 | 69456 |
| clf | tree | 15.0000 | 81.1716 | 69456 |
| clf | tree | 31.0000 | 81.6052 | 69456 |

## 2014 baselines

| lag | MAPE | MAE | Acc | BalAcc |
| --- | --- | --- | --- | --- |
| 1 | 4.9350 | 394.4224 | 73.9041 | 73.9862 |
| 7 | 4.9339 | 401.2561 | 74.2466 | 74.2818 |

## 2015-2026 overall

| model | MAPE | MAE | Acc | BalAcc |
| --- | --- | --- | --- | --- |
| frozen_linear | 5.1110 | 381.5100 | 72.0741 | 69.7470 |
| frozen_tree | 4.0589 | 302.8212 | 75.7385 | 73.7653 |
| baseline_1 | 6.1501 | 470.6383 | 73.8104 | 73.4206 |
| baseline_7 | 7.4217 | 569.7349 | 70.8068 | 70.4167 |
| periodic_expanding | 3.4104 | 255.6414 | 78.5863 | 77.6776 |
| periodic_sliding | 3.4318 | 258.0953 | 77.8257 | 76.8642 |
| triggered_sliding | 3.4086 | 256.6293 | 78.4889 | 77.5081 |
| frozen_selected | 4.0589 | 302.8212 | 75.7385 | 73.7653 |

## Selected pair: development and later check

| period | MAPE | MAE | Acc | BalAcc |
| --- | --- | --- | --- | --- |
| development_2015_2024 | 3.2163 | 246.4251 | 78.0945 | 76.9235 |
| reserved_2025_2026 | 4.4703 | 305.9659 | 81.2718 | 81.2058 |

## 2014 feature ablation

| task | design | features | validation_metric |
| --- | --- | --- | --- |
| reg | full | 79 | 2.4308 |
| reg | without_weather | 58 | 2.8710 |
| reg | without_neighbour_markets | 55 | 2.4727 |
| reg | without_calendar | 60 | 3.3209 |
| clf | full | 79 | 81.6052 |
| clf | without_weather | 58 | 80.9501 |
| clf | without_neighbour_markets | 55 | 81.4504 |
| clf | without_calendar | 60 | 81.1684 |

## Monthly CI widths

| model | metric | median_iid_width | median_day_width | median_width_ratio |
| --- | --- | --- | --- | --- |
| baseline_1 | MAPE | 0.6068 | 2.4487 | 4.0745 |
| baseline_1 | Acc | 4.5122 | 8.2686 | 1.8434 |
| baseline_7 | MAPE | 0.6934 | 2.5658 | 4.1323 |
| baseline_7 | Acc | 4.6647 | 11.1602 | 2.3990 |
| frozen_linear | MAPE | 0.4263 | 1.4584 | 3.2781 |
| frozen_linear | Acc | 4.5605 | 10.3847 | 2.2885 |
| frozen_selected | MAPE | 0.3846 | 1.3107 | 3.2648 |
| frozen_selected | Acc | 4.3788 | 9.8373 | 2.2638 |
| frozen_tree | MAPE | 0.3846 | 1.3005 | 3.2465 |
| frozen_tree | Acc | 4.3788 | 9.8399 | 2.2435 |
| periodic_expanding | MAPE | 0.3429 | 1.1430 | 3.2118 |
| periodic_expanding | Acc | 4.1908 | 8.5358 | 2.0401 |
| periodic_sliding | MAPE | 0.3391 | 1.1033 | 3.3787 |
| periodic_sliding | Acc | 4.2252 | 8.6883 | 2.0934 |
| triggered_sliding | MAPE | 0.3251 | 1.1067 | 3.2812 |
| triggered_sliding | Acc | 4.1766 | 8.5383 | 2.0476 |

## Historical weekly analogues

| task | strategy | metric | n_weeks | median | empirical_2_5 | empirical_97_5 | interpretation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| reg | periodic_expanding | MAPE | 96 | 4.1714 | 2.3346 | 8.1393 | Historical weekly outcome range, not calibrated future coverage |
| clf | periodic_expanding | BalAcc | 96 | 80.6759 | 66.3961 | 93.0025 | Historical weekly outcome range, not calibrated future coverage |

## Retraining counts

| strategy | task | count |
| --- | --- | --- |
| periodic_expanding | clf | 6 |
| periodic_expanding | reg | 6 |
| periodic_sliding | clf | 6 |
| periodic_sliding | reg | 6 |
| triggered_sliding | clf | 6 |
| triggered_sliding | reg | 6 |
