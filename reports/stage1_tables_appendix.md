# Этап 1 — приложение: таблицы

Сгенерировано `src/stage1/step_06_report.py` из `reports/tables/`.

## A1. Находки кошельков (ACAT, q = 0,05)



| family | mm | procedure | cal | max | raw |
|---|---|---|---|---|---|
| wallet_cshort | all | BH | 2,303 | 768 | 1,322 |
| wallet_cshort | all | Bonferroni | 994 | 396 | 614 |
| wallet_cshort | all | DBH | 2,575 | 848 | 1,473 |
| wallet_cshort | ex_mm | BH | 1,535 | 346 | 579 |
| wallet_cshort | ex_mm | Bonferroni | 604 | 157 | 222 |
| wallet_cshort | ex_mm | DBH | 1,739 | 401 | 682 |
| wallet_main | all | BH | 440 | 301 | 429 |
| wallet_main | all | Bonferroni | 246 | 170 | 225 |
| wallet_main | all | DBH | 492 | 332 | 468 |
| wallet_main | ex_mm | BH | 205 | 130 | 187 |
| wallet_main | ex_mm | Bonferroni | 113 | 70 | 98 |
| wallet_main | ex_mm | DBH | 234 | 144 | 205 |

## A2. Нулевые прогоны v2



| run | mm | h0 | family | test | procedure | q | n_tests | n_testable_tarone | discoveries | storey_pi0 | min_p |
|---|---|---|---|---|---|---|---|---|---|---|---|
| null_A | all | cal | wallet_main | acat | BH | 0.01 | 1650541 | 439,172 | 0 |  |  |
| null_A | all | cal | wallet_main | acat | TaroneBH | 0.01 | 1650541 | 439,172 | 0 |  |  |
| null_A | all | cal | wallet_main | acat | DBH | 0.01 | 1650541 | 439,172 | 0 |  |  |
| null_A | all | cal | wallet_main | stake | BH | 0.01 | 1650541 | 441,095 | 0 |  |  |
| null_A | all | cal | wallet_main | stake | TaroneBH | 0.01 | 1650541 | 441,095 | 0 |  |  |
| null_A | all | cal | wallet_main | count | BH | 0.01 | 1650541 | 432,864 | 0 |  |  |
| null_A | all | cal | wallet_main | count | TaroneBH | 0.01 | 1650541 | 432,864 | 0 |  |  |
| null_A | all | cal | pair_longshot_main | pair | BH | 0.01 | 103710 | 0 | 0 |  |  |
| null_A | all | cal | pair_longshot_main | pair | TaroneBH | 0.01 | 103710 | 0 | 0 |  |  |
| null_A | all | cal | pair_longshot_main | pair | DBH | 0.01 | 103710 | 0 | 0 |  |  |
| null_A | all | cal | wallet_main | acat | BH | 0.05 | 1650541 | 477,136 | 0 |  |  |
| null_A | all | cal | wallet_main | acat | TaroneBH | 0.05 | 1650541 | 477,136 | 0 |  |  |
| null_A | all | cal | wallet_main | acat | DBH | 0.05 | 1650541 | 477,136 | 0 |  |  |
| null_A | all | cal | wallet_main | stake | BH | 0.05 | 1650541 | 479,349 | 0 |  |  |
| null_A | all | cal | wallet_main | stake | TaroneBH | 0.05 | 1650541 | 479,349 | 0 |  |  |
| null_A | all | cal | wallet_main | count | BH | 0.05 | 1650541 | 470,542 | 0 |  |  |
| null_A | all | cal | wallet_main | count | TaroneBH | 0.05 | 1650541 | 470,542 | 0 |  |  |
| null_A | all | cal | pair_longshot_main | pair | BH | 0.05 | 103710 | 363 | 0 |  |  |
| null_A | all | cal | pair_longshot_main | pair | TaroneBH | 0.05 | 103710 | 363 | 0 |  |  |
| null_A | all | cal | pair_longshot_main | pair | DBH | 0.05 | 103710 | 363 | 0 |  |  |
| null_A | all | cal | wallet_main | acat | BH | 0.1 | 1650541 | 494,582 | 0 |  |  |
| null_A | all | cal | wallet_main | acat | TaroneBH | 0.1 | 1650541 | 494,582 | 0 |  |  |
| null_A | all | cal | wallet_main | acat | DBH | 0.1 | 1650541 | 494,582 | 0 |  |  |
| null_A | all | cal | wallet_main | stake | BH | 0.1 | 1650541 | 496,663 | 0 |  |  |
| null_A | all | cal | wallet_main | stake | TaroneBH | 0.1 | 1650541 | 496,663 | 0 |  |  |
| null_A | all | cal | wallet_main | count | BH | 0.1 | 1650541 | 487,927 | 0 |  |  |
| null_A | all | cal | wallet_main | count | TaroneBH | 0.1 | 1650541 | 487,927 | 0 |  |  |
| null_A | all | cal | pair_longshot_main | pair | BH | 0.1 | 103710 | 446 | 0 |  |  |
| null_A | all | cal | pair_longshot_main | pair | TaroneBH | 0.1 | 103710 | 446 | 0 |  |  |
| null_A | all | cal | pair_longshot_main | pair | DBH | 0.1 | 103710 | 446 | 0 |  |  |
| null_A | all | cal | wallet_main | acat | Bonferroni | 0.05 | 1650541 |  | 0 |  |  |
| null_A | all | cal | wallet_main | acat | Storey_q | 0.05 | 1650541 |  | 0 | 1 |  |
| null_A | all | cal | wallet_main | acat | share_p<=0.05 |  | 1650541 |  | 0.0153 |  | 5.73e-07 |
| null_A | ex_mm | cal | wallet_main | acat | BH | 0.01 | 1359259 | 351,141 | 0 |  |  |
| null_A | ex_mm | cal | wallet_main | acat | TaroneBH | 0.01 | 1359259 | 351,141 | 0 |  |  |
| null_A | ex_mm | cal | wallet_main | acat | DBH | 0.01 | 1359259 | 351,141 | 0 |  |  |
| null_A | ex_mm | cal | wallet_main | stake | BH | 0.01 | 1359259 | 352,771 | 0 |  |  |
| null_A | ex_mm | cal | wallet_main | stake | TaroneBH | 0.01 | 1359259 | 352,771 | 0 |  |  |
| null_A | ex_mm | cal | wallet_main | count | BH | 0.01 | 1359259 | 345,880 | 0 |  |  |
| null_A | ex_mm | cal | wallet_main | count | TaroneBH | 0.01 | 1359259 | 345,880 | 0 |  |  |

## A3. Мощность v2 (синтетика)



| design | pi | level | test | procedure | q | n_insiders | power | fdr_actual | lucky_found | background_found | precision@50 | recall@50 | precision@100 | recall@100 | precision@500 | recall@500 | pr_auc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ordinary | 0.6 | wallet | acat | BH | 0.01 | 500 | 0.036 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | acat | TaroneBH | 0.01 | 500 | 0.038 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | acat | DBH | 0.01 | 500 | 0.038 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | stake | BH | 0.01 | 500 | 0.024 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | stake | TaroneBH | 0.01 | 500 | 0.026 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | count | BH | 0.01 | 500 | 0.038 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | count | TaroneBH | 0.01 | 500 | 0.04 | 0.0476 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | acat | BH | 0.05 | 500 | 0.04 | 0.0476 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | acat | TaroneBH | 0.05 | 500 | 0.044 | 0.0833 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | acat | DBH | 0.05 | 500 | 0.044 | 0.0435 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | stake | BH | 0.05 | 500 | 0.026 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | stake | TaroneBH | 0.05 | 500 | 0.026 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | count | BH | 0.05 | 500 | 0.042 | 0.0455 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | count | TaroneBH | 0.05 | 500 | 0.044 | 0.0833 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | acat | BH | 0.1 | 500 | 0.044 | 0.0435 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | acat | TaroneBH | 0.1 | 500 | 0.044 | 0.0833 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | acat | DBH | 0.1 | 500 | 0.046 | 0.08 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | stake | BH | 0.1 | 500 | 0.026 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | stake | TaroneBH | 0.1 | 500 | 0.03 | 0.0625 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | count | BH | 0.1 | 500 | 0.046 | 0.0417 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | count | TaroneBH | 0.1 | 500 | 0.044 | 0.0833 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.6 | wallet | acat | ranking |  | 500 |  |  |  |  | 0.58 | 0.058 | 0.32 | 0.064 | 0.09 | 0.09 | 0.0666 |
| ordinary | 0.6 | pair | pair | BH | 0.01 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | pair | pair | TaroneBH | 0.01 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | pair | pair | DBH | 0.01 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | pair | pair | BH | 0.05 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | pair | pair | TaroneBH | 0.05 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | pair | pair | DBH | 0.05 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | pair | pair | BH | 0.1 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | pair | pair | TaroneBH | 0.1 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.6 | pair | pair | DBH | 0.1 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | acat | BH | 0.01 | 500 | 0.058 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | acat | TaroneBH | 0.01 | 500 | 0.068 | 0.0286 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | acat | DBH | 0.01 | 500 | 0.06 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | stake | BH | 0.01 | 500 | 0.04 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | stake | TaroneBH | 0.01 | 500 | 0.052 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | count | BH | 0.01 | 500 | 0.058 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | count | TaroneBH | 0.01 | 500 | 0.07 | 0.0278 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | acat | BH | 0.05 | 500 | 0.074 | 0.0263 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | acat | TaroneBH | 0.05 | 500 | 0.082 | 0.0465 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | acat | DBH | 0.05 | 500 | 0.078 | 0.0488 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | stake | BH | 0.05 | 500 | 0.054 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | stake | TaroneBH | 0.05 | 500 | 0.06 | 0.0323 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | count | BH | 0.05 | 500 | 0.078 | 0.025 | 0 | 1 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | count | TaroneBH | 0.05 | 500 | 0.082 | 0.0465 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | acat | BH | 0.1 | 500 | 0.078 | 0.0488 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | acat | TaroneBH | 0.1 | 500 | 0.082 | 0.0889 | 0 | 4 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | acat | DBH | 0.1 | 500 | 0.084 | 0.0455 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | stake | BH | 0.1 | 500 | 0.058 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | stake | TaroneBH | 0.1 | 500 | 0.06 | 0.118 | 0 | 4 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | count | BH | 0.1 | 500 | 0.084 | 0.0455 | 0 | 2 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | count | TaroneBH | 0.1 | 500 | 0.082 | 0.0682 | 0 | 3 |  |  |  |  |  |  |  |
| ordinary | 0.8 | wallet | acat | ranking |  | 500 |  |  |  |  | 0.88 | 0.088 | 0.64 | 0.128 | 0.184 | 0.184 | 0.148 |
| ordinary | 0.8 | pair | pair | BH | 0.01 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | pair | pair | TaroneBH | 0.01 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | pair | pair | DBH | 0.01 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | pair | pair | BH | 0.05 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | pair | pair | TaroneBH | 0.05 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | pair | pair | DBH | 0.05 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |
| ordinary | 0.8 | pair | pair | BH | 0.1 | 500 | 0 | 0 | 0 | 0 |  |  |  |  |  |  |  |

## A4. Декомпозиция: число находок по подмножествам ставок (main, H0 = max)



| variant | mm | q | procedure | n_tests | discoveries |
|---|---|---|---|---|---|
| all | all | 0.05 | BH | 1650541 | 301 |
| all | all | 0.05 | DBH | 1650541 | 332 |
| all | all | 0.1 | BH | 1650541 | 325 |
| all | all | 0.1 | DBH | 1650541 | 350 |
| all | all | 0.05 | Bonferroni | 1650541 | 170 |
| all | ex_mm | 0.05 | BH | 1359259 | 130 |
| all | ex_mm | 0.05 | DBH | 1359259 | 144 |
| all | ex_mm | 0.1 | BH | 1359259 | 139 |
| all | ex_mm | 0.1 | DBH | 1359259 | 152 |
| all | ex_mm | 0.05 | Bonferroni | 1359259 | 70 |
| taker_first | all | 0.05 | BH | 1569707 | 49 |
| taker_first | all | 0.05 | DBH | 1569707 | 57 |
| taker_first | all | 0.1 | BH | 1569707 | 55 |
| taker_first | all | 0.1 | DBH | 1569707 | 64 |
| taker_first | all | 0.05 | Bonferroni | 1569707 | 34 |
| taker_first | ex_mm | 0.05 | BH | 1289205 | 17 |
| taker_first | ex_mm | 0.05 | DBH | 1289205 | 19 |
| taker_first | ex_mm | 0.1 | BH | 1289205 | 19 |
| taker_first | ex_mm | 0.1 | DBH | 1289205 | 25 |
| taker_first | ex_mm | 0.05 | Bonferroni | 1289205 | 11 |
| taker_share05 | all | 0.05 | BH | 1567406 | 60 |
| taker_share05 | all | 0.05 | DBH | 1567406 | 71 |
| taker_share05 | all | 0.1 | BH | 1567406 | 69 |
| taker_share05 | all | 0.1 | DBH | 1567406 | 76 |
| taker_share05 | all | 0.05 | Bonferroni | 1567406 | 39 |
| taker_share05 | ex_mm | 0.05 | BH | 1286658 | 17 |
| taker_share05 | ex_mm | 0.05 | DBH | 1286658 | 19 |
| taker_share05 | ex_mm | 0.1 | BH | 1286658 | 19 |
| taker_share05 | ex_mm | 0.1 | DBH | 1286658 | 25 |
| taker_share05 | ex_mm | 0.05 | Bonferroni | 1286658 | 12 |
| pregame | all | 0.05 | BH | 1618982 | 144 |
| pregame | all | 0.05 | DBH | 1618982 | 154 |
| pregame | all | 0.1 | BH | 1618982 | 153 |
| pregame | all | 0.1 | DBH | 1618982 | 162 |
| pregame | all | 0.05 | Bonferroni | 1618982 | 72 |
| pregame | ex_mm | 0.05 | BH | 1332131 | 78 |
| pregame | ex_mm | 0.05 | DBH | 1332131 | 91 |
| pregame | ex_mm | 0.1 | BH | 1332131 | 90 |
| pregame | ex_mm | 0.1 | DBH | 1332131 | 98 |
| pregame | ex_mm | 0.05 | Bonferroni | 1332131 | 39 |
| taker_pregame | all | 0.05 | BH | 1538349 | 11 |
| taker_pregame | all | 0.05 | DBH | 1538349 | 14 |
| taker_pregame | all | 0.1 | BH | 1538349 | 13 |
| taker_pregame | all | 0.1 | DBH | 1538349 | 14 |
| taker_pregame | all | 0.05 | Bonferroni | 1538349 | 9 |
| taker_pregame | ex_mm | 0.05 | BH | 1262908 | 8 |
| taker_pregame | ex_mm | 0.05 | DBH | 1262908 | 10 |
| taker_pregame | ex_mm | 0.1 | BH | 1262908 | 9 |
| taker_pregame | ex_mm | 0.1 | DBH | 1262908 | 10 |
| taker_pregame | ex_mm | 0.05 | Bonferroni | 1262908 | 6 |

## A5. Декомпозиция по категориям (DBH 5%)



| category | all | taker_first | taker_share05 | pregame | taker_pregame |
|---|---|---|---|---|---|
| sports | 207 | 41 | 46 | 43 | 3 |
| other | 54 | 9 | 16 | 50 | 8 |
| entertainment | 23 | 2 | 3 | 23 | 1 |
| crypto | 20 | 3 | 3 | 15 | 2 |
| elections | 14 | 1 | 2 | 12 | 0 |
| military_geopolitics | 9 | 1 | 1 | 7 | 0 |
| us_politics | 5 | 0 | 0 | 4 | 0 |

## A6. Профили классов (описательно)



| cls | n_wallets | med_n_markets | med_active_days | med_age_days | med_taker_share | med_longshot_share | med_entry_p | share_mm | stake | pnl | med_pnl | top_categories |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a_liquidity_spread | 232 | 1,216 | 97.4 | 99.1 | 0.0507 | 0.876 | 0.11 | 0.56 | 241,064,748 | 10,772,547 | 6.3e+03 | sports 138, other 36, entertainment 19, crypto 14 |
| b_speed | 69 | 838 | 82.8 | 82.8 | 0.681 | 0.258 | 0.51 | 0.652 | 67,455,472 | 5,005,796 | 10,997 | sports 62, crypto 2, other 2, elections 2 |
| c_private_info_candidate | 13 | 1,343 | 193 | 193 | 0.978 | 0.26 | 0.655 | 0.308 | 9,677,077 | 863,311 | 15,013 | other 8, sports 2, crypto 2, entertainment 1 |
| cshort_liquidity_maker | 847 | 2,622 | 44 | 45.5 | 0.447 | 0.396 | 0.419 | 0.457 | 1,316,014,735 | 24,420,999 | 2.83e+03 | crypto_short 843, other 2, sports 2 |
| m_mixed | 19 | 400 | 80.8 | 81 | 0.743 | 0.275 | 0.611 | 0.158 | 106,945,833 | 3,608,777 | 9.29e+03 | other 6, entertainment 3, sports 3, elections 3 |

## A7. crypto_short: время входа и цена



| finding | n_bets | n_wallets | stake | q_min_to_end | stake_share_last1m | stake_share_last2m | stake_share_last5m | stake_share_after_end | mean_p | stake_w_p | stake_share_p_ge_09 | taker_stake_share | win_rate | excess_per_usdc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| False | 61283101 | 400413 | 3,806,019,826 | 0.6/2.1/4.7/12.5/21.2 | 0.197 | 0.265 | 0.461 | 0.0968 | 0.596 | 0.725 | 0.404 | 0.572 | 0.596 | 0.00956 |
| True | 5468429 | 848 | 1,296,452,108 | 0.4/2.4/4.8/14.4/15.2 | 0.098 | 0.109 | 0.372 | 0.0819 | 0.353 | 0.606 | 0.128 | 0.406 | 0.372 | 0.0563 |

## A8. Групповой тест (№58, первая ставка в событии)



| group | h0 | split | n_bets | n_events | stake | wins | exp_wins | S_rel | p_stake | p_count | p_acat |
|---|---|---|---|---|---|---|---|---|---|---|---|
| G | max | all | 265 | 265 | 1,063,462 | 30 | 53.2 | -0.103 | 0.994 | 1 | 1 |
| G | raw | all | 265 | 265 | 1,063,462 | 30 | 49.1 | -0.0887 | 0.979 | 1 | 0.999 |
| G | cal | all | 265 | 265 | 1,063,462 | 30 | 30.3 | -0.0144 | 0.568 | 0.561 | 0.565 |
| G | max | year_2023 | 7 | 7 | 8.38e+03 | 1 | 1.35 | -0.0498 | 0.585 | 0.782 | 0.705 |
| G | max | year_2024 | 52 | 52 | 199,918 | 7 | 11.7 | -0.0913 | 0.891 | 0.971 | 0.954 |
| G | max | year_2025 | 163 | 163 | 750,120 | 18 | 32.3 | -0.123 | 0.99 | 0.999 | 0.999 |
| G | max | year_2026 | 43 | 43 | 105,043 | 4 | 7.82 | 0.0178 | 0.398 | 0.973 | 0.945 |
| G | max | drop_top1_events | 264 | 264 | 1,050,015 | 29 | 52.7 | -0.111 | 0.998 | 1 | 1 |
| G | max | drop_top3_events | 262 | 262 | 1,031,591 | 27 | 52.2 | -0.126 | 1 | 1 | 1 |
| G_military | max | all | 205 | 205 | 825,381 | 22 | 41.6 | -0.11 | 0.981 | 1 | 1 |
| G_military | raw | all | 205 | 205 | 825,381 | 22 | 38.1 | -0.0927 | 0.948 | 0.999 | 0.999 |
| G_military | cal | all | 205 | 205 | 825,381 | 22 | 20.7 | -0.00537 | 0.445 | 0.409 | 0.427 |
| G_military | max | year_2023 | 4 | 4 | 5.1e+03 | 0 | 0.579 | -0.145 | 1 | 1 | 1 |
| G_military | max | year_2024 | 34 | 34 | 122,821 | 3 | 7.7 | -0.145 | 0.927 | 0.992 | 0.986 |
| G_military | max | year_2025 | 129 | 129 | 601,880 | 15 | 26.2 | -0.124 | 0.963 | 0.998 | 0.996 |
| G_military | max | year_2026 | 38 | 38 | 95,577 | 4 | 7.12 | 0.0308 | 0.348 | 0.953 | 0.902 |
| G_military | max | drop_top1_events | 204 | 204 | 811,935 | 21 | 41.1 | -0.12 | 0.994 | 1 | 1 |
| G_military | max | drop_top3_events | 202 | 202 | 793,511 | 19 | 40.5 | -0.14 | 1 | 1 | 1 |
| G_us_politics | max | all | 61 | 61 | 241,124 | 8 | 11.9 | -0.0812 | 0.938 | 0.936 | 0.937 |
| G_us_politics | raw | all | 61 | 61 | 241,124 | 8 | 11.3 | -0.0777 | 0.924 | 0.906 | 0.916 |
| G_us_politics | cal | all | 61 | 61 | 241,124 | 8 | 9.67 | -0.0456 | 0.812 | 0.784 | 0.799 |
| G_us_politics | max | year_2023 | 3 | 3 | 3.28e+03 | 1 | 0.769 | 0.0982 | 0.368 | 0.593 | 0.478 |
| G_us_politics | max | year_2024 | 18 | 18 | 77,097 | 4 | 4.03 | -0.00504 | 0.426 | 0.606 | 0.517 |
| G_us_politics | max | year_2025 | 35 | 35 | 151,283 | 3 | 6.41 | -0.122 | 0.97 | 0.971 | 0.97 |
| G_us_politics | max | year_2026 | 5 | 5 | 9.47e+03 | 0 | 0.691 | -0.114 | 1 | 1 | 1 |
| G_us_politics | max | drop_top1_events | 60 | 60 | 237,724 | 7 | 11.6 | -0.0928 | 0.974 | 0.966 | 0.97 |
| G_us_politics | max | drop_top3_events | 58 | 58 | 233,249 | 5 | 11 | -0.108 | 0.995 | 0.993 | 0.994 |
| ctrl_sports_pregame | max | all | 6 | 6 | 10,597 | 0 | 1.16 | -0.201 | 1 | 1 | 1 |
| ctrl_sports_pregame | raw | all | 6 | 6 | 10,597 | 0 | 0.951 | -0.158 | 1 | 1 | 1 |
| ctrl_sports_pregame | cal | all | 6 | 6 | 10,597 | 0 | 1.04 | -0.187 | 1 | 1 | 1 |
| ctrl_sports_pregame | max | year_2024 | 1 | 1 | 2.55e+03 | 0 | 0.373 | -0.373 | 1 | 1 | 1 |
| ctrl_sports_pregame | max | year_2025 | 5 | 5 | 8.05e+03 | 0 | 0.787 | -0.147 | 1 | 1 | 1 |
| ctrl_sports_pregame | max | drop_top1_events | 5 | 5 | 9.31e+03 | 0 | 1.04 | -0.212 | 1 | 1 | 1 |
| ctrl_sports_pregame | max | drop_top3_events | 3 | 3 | 6.05e+03 | 0 | 0.695 | -0.25 | 1 | 1 | 1 |
| ctrl_entertainment | max | all | 29 | 29 | 68,245 | 1 | 5.34 | -0.172 | 0.998 | 0.998 | 0.998 |
| ctrl_entertainment | raw | all | 29 | 29 | 68,245 | 1 | 5.16 | -0.168 | 0.997 | 0.997 | 0.997 |
| ctrl_entertainment | cal | all | 29 | 29 | 68,245 | 1 | 4.64 | -0.145 | 0.995 | 0.995 | 0.995 |
| ctrl_entertainment | max | year_2023 | 1 | 1 | 1e+03 | 0 | 0.223 | -0.223 | 1 | 1 | 1 |
| ctrl_entertainment | max | year_2024 | 9 | 9 | 13,283 | 1 | 1.8 | -0.127 | 0.873 | 0.873 | 0.873 |
| ctrl_entertainment | max | year_2025 | 12 | 12 | 34,757 | 0 | 1.91 | -0.161 | 1 | 1 | 1 |
| ctrl_entertainment | max | year_2026 | 7 | 7 | 19,204 | 0 | 1.4 | -0.221 | 1 | 1 | 1 |
| ctrl_entertainment | max | drop_top1_events | 28 | 28 | 67,241 | 0 | 5.09 | -0.186 | 1 | 1 | 1 |
| ctrl_entertainment | max | drop_top3_events | 26 | 26 | 63,839 | 0 | 5.06 | -0.195 | 1 | 1 | 1 |
| ctrl_sports_all | max | all | 6 | 6 | 10,597 | 0 | 1.16 | -0.201 | 1 | 1 | 1 |
| ctrl_sports_all | raw | all | 6 | 6 | 10,597 | 0 | 0.951 | -0.158 | 1 | 1 | 1 |
| ctrl_sports_all | cal | all | 6 | 6 | 10,597 | 0 | 1.04 | -0.187 | 1 | 1 | 1 |
| ctrl_sports_all | max | year_2024 | 1 | 1 | 2.55e+03 | 0 | 0.373 | -0.373 | 1 | 1 | 1 |
| ctrl_sports_all | max | year_2025 | 5 | 5 | 8.05e+03 | 0 | 0.787 | -0.147 | 1 | 1 | 1 |
| ctrl_sports_all | max | drop_top1_events | 5 | 5 | 9.31e+03 | 0 | 1.04 | -0.212 | 1 | 1 | 1 |
| ctrl_sports_all | max | drop_top3_events | 3 | 3 | 6.05e+03 | 0 | 0.695 | -0.25 | 1 | 1 | 1 |
| G_no_taker_filter | max | all | 284 | 284 | 1,253,695 | 35 | 58.7 | -0.101 | 0.992 | 1 | 1 |
| G_no_taker_filter | raw | all | 284 | 284 | 1,253,695 | 35 | 53.9 | -0.0856 | 0.974 | 0.999 | 0.999 |
| G_no_taker_filter | cal | all | 284 | 284 | 1,253,695 | 35 | 35 | -0.0129 | 0.583 | 0.535 | 0.559 |
| G_no_taker_filter | max | year_2023 | 8 | 8 | 21,487 | 1 | 1.76 | -0.27 | 0.756 | 0.872 | 0.83 |
| G_no_taker_filter | max | year_2024 | 55 | 55 | 233,775 | 8 | 12.2 | -0.0868 | 0.882 | 0.948 | 0.928 |
| G_no_taker_filter | max | year_2025 | 177 | 177 | 894,707 | 21 | 36.7 | -0.116 | 0.981 | 1 | 0.999 |
| G_no_taker_filter | max | year_2026 | 44 | 44 | 103,727 | 5 | 8.11 | 0.0325 | 0.329 | 0.94 | 0.871 |
| G_no_taker_filter | max | drop_top1_events | 283 | 283 | 1,234,231 | 34 | 58.3 | -0.113 | 0.998 | 1 | 1 |
| G_no_taker_filter | max | drop_top3_events | 281 | 281 | 1,211,381 | 32 | 57.7 | -0.127 | 1 | 1 | 1 |
| G_any_market_type | max | all | 392 | 392 | 1,477,848 | 51 | 78.5 | -0.0944 | 0.999 | 1 | 1 |
| G_any_market_type | raw | all | 392 | 392 | 1,477,848 | 51 | 69.9 | -0.0756 | 0.988 | 0.997 | 0.995 |
| G_any_market_type | cal | all | 392 | 392 | 1,477,848 | 51 | 51.9 | -0.0234 | 0.752 | 0.583 | 0.681 |
| G_any_market_type | max | year_2023 | 10 | 10 | 14,844 | 1 | 1.72 | -0.0698 | 0.675 | 0.858 | 0.797 |
| G_any_market_type | max | year_2024 | 103 | 103 | 385,054 | 18 | 22.1 | -0.083 | 0.929 | 0.879 | 0.911 |
| G_any_market_type | max | year_2025 | 224 | 224 | 961,238 | 27 | 45.5 | -0.107 | 0.992 | 1 | 1 |
| G_any_market_type | max | year_2026 | 55 | 55 | 116,712 | 5 | 9.06 | -0.036 | 0.726 | 0.969 | 0.942 |
| G_any_market_type | max | drop_top1_events | 391 | 391 | 1,464,401 | 50 | 78 | -0.1 | 1 | 1 | 1 |
| G_any_market_type | max | drop_top3_events | 389 | 389 | 1,448,046 | 48 | 77.8 | -0.111 | 1 | 1 | 1 |
| ctrl_sports_pregame_any_market_type | max | all | 850 | 850 | 7,580,442 | 191 | 216 | -0.0219 | 0.696 | 0.982 | 0.966 |
| ctrl_sports_pregame_any_market_type | raw | all | 850 | 850 | 7,580,442 | 191 | 209 | -0.0185 | 0.665 | 0.932 | 0.883 |
| ctrl_sports_pregame_any_market_type | cal | all | 850 | 850 | 7,580,442 | 191 | 207 | -0.0112 | 0.599 | 0.912 | 0.848 |
| ctrl_sports_pregame_any_market_type | max | year_2023 | 1 | 1 | 7.04e+03 | 0 | 0.212 | -0.212 | 1 | 1 | 1 |
| ctrl_sports_pregame_any_market_type | max | year_2024 | 103 | 103 | 543,143 | 21 | 23.2 | 0.112 | 0.076 | 0.745 | 0.18 |
| ctrl_sports_pregame_any_market_type | max | year_2025 | 480 | 480 | 4,410,303 | 117 | 123 | 0.00928 | 0.407 | 0.742 | 0.6 |
| ctrl_sports_pregame_any_market_type | max | year_2026 | 266 | 266 | 2,619,959 | 53 | 70.4 | -0.102 | 0.83 | 0.995 | 0.991 |
| ctrl_sports_pregame_any_market_type | max | drop_top1_events | 849 | 849 | 7,328,073 | 190 | 216 | -0.0453 | 0.878 | 0.985 | 0.973 |
| ctrl_sports_pregame_any_market_type | max | drop_top3_events | 847 | 847 | 7,199,275 | 188 | 216 | -0.0586 | 0.94 | 0.989 | 0.981 |
| ctrl_entertainment_any_market_type | max | all | 179 | 179 | 408,597 | 23 | 37.3 | -0.064 | 0.924 | 0.998 | 0.997 |
| ctrl_entertainment_any_market_type | raw | all | 179 | 179 | 408,597 | 23 | 33.9 | -0.0466 | 0.842 | 0.99 | 0.982 |
| ctrl_entertainment_any_market_type | cal | all | 179 | 179 | 408,597 | 23 | 34.9 | -0.0506 | 0.866 | 0.994 | 0.989 |
| ctrl_entertainment_any_market_type | max | year_2023 | 5 | 5 | 8.11e+03 | 0 | 0.968 | -0.197 | 1 | 1 | 1 |
| ctrl_entertainment_any_market_type | max | year_2024 | 55 | 55 | 132,200 | 8 | 12.8 | 0.0469 | 0.287 | 0.965 | 0.925 |
| ctrl_entertainment_any_market_type | max | year_2025 | 79 | 79 | 186,426 | 8 | 15.5 | -0.133 | 0.993 | 0.994 | 0.994 |
| ctrl_entertainment_any_market_type | max | year_2026 | 40 | 40 | 81,858 | 7 | 7.94 | -0.0742 | 0.768 | 0.716 | 0.744 |
| ctrl_entertainment_any_market_type | max | drop_top1_events | 178 | 178 | 383,985 | 22 | 37 | -0.115 | 0.999 | 0.999 | 0.999 |
| ctrl_entertainment_any_market_type | max | drop_top3_events | 176 | 176 | 375,316 | 20 | 36.5 | -0.136 | 1 | 1 | 1 |
| ctrl_sports_all_any_market_type | max | all | 1188 | 1188 | 8,889,575 | 254 | 300 | -0.0247 | 0.753 | 0.999 | 0.999 |
| ctrl_sports_all_any_market_type | raw | all | 1188 | 1188 | 8,889,575 | 254 | 292 | -0.0216 | 0.723 | 0.997 | 0.993 |
| ctrl_sports_all_any_market_type | cal | all | 1188 | 1188 | 8,889,575 | 254 | 287 | -0.0137 | 0.646 | 0.99 | 0.98 |
| ctrl_sports_all_any_market_type | max | year_2023 | 1 | 1 | 7.04e+03 | 0 | 0.212 | -0.212 | 1 | 1 | 1 |
| ctrl_sports_all_any_market_type | max | year_2024 | 120 | 120 | 596,379 | 25 | 27.5 | 0.099 | 0.0844 | 0.744 | 0.202 |
| ctrl_sports_all_any_market_type | max | year_2025 | 647 | 647 | 5,104,715 | 142 | 163 | -0.00228 | 0.529 | 0.976 | 0.952 |
| ctrl_sports_all_any_market_type | max | year_2026 | 420 | 420 | 3,181,443 | 87 | 110 | -0.0834 | 0.829 | 0.997 | 0.994 |
| ctrl_sports_all_any_market_type | max | drop_top1_events | 1187 | 1187 | 8,637,206 | 253 | 300 | -0.0446 | 0.913 | 1 | 0.999 |
| ctrl_sports_all_any_market_type | max | drop_top3_events | 1185 | 1185 | 8,508,408 | 251 | 300 | -0.0558 | 0.961 | 1 | 0.999 |

## A9. Групповой тест, версия №57 (некорректна, для приложения)



| group | h0 | n_bets | n_events | wins | exp_wins | S_rel | p_stake | p_count |
|---|---|---|---|---|---|---|---|---|
| G | max | 2552 | 265 | 271 | 452 | -0.0681 | 0.106 | 0.137 |
| G | raw | 2552 | 265 | 271 | 398 | -0.0489 | 0.0853 | 0.113 |
| G | cal | 2552 | 265 | 271 | 292 | 0.0114 | 0.0321 | 0.042 |
| G_military | max | 2127 | 205 | 254 | 384 | -0.0586 | 0.0975 | 0.123 |
| G_military | raw | 2127 | 205 | 254 | 334 | -0.0375 | 0.0772 | 0.101 |
| G_military | cal | 2127 | 205 | 254 | 237 | 0.0279 | 0.0309 | 0.0393 |
| G_us_politics | max | 425 | 61 | 17 | 67.9 | -0.129 | 0.72 | 0.895 |
| G_us_politics | raw | 425 | 61 | 17 | 63.7 | -0.122 | 0.699 | 0.861 |
| G_us_politics | cal | 425 | 61 | 17 | 55 | -0.0949 | 0.548 | 0.756 |
| ctrl_sports_pregame | max | 24 | 6 | 2 | 5.16 | -0.145 | 0.511 | 0.553 |
| ctrl_sports_pregame | raw | 24 | 6 | 2 | 4.53 | -0.121 | 0.467 | 0.508 |
| ctrl_sports_pregame | cal | 24 | 6 | 2 | 4.98 | -0.137 | 0.496 | 0.529 |
| ctrl_entertainment | max | 288 | 29 | 26 | 33 | -0.0257 | 0.62 | 0.933 |
| ctrl_entertainment | raw | 288 | 29 | 26 | 30 | -0.0147 | 0.591 | 0.922 |
| ctrl_entertainment | cal | 288 | 29 | 26 | 29.2 | -0.0149 | 0.534 | 0.902 |
| ctrl_sports_all | max | 24 | 6 | 2 | 5.16 | -0.145 | 0.511 | 0.553 |
| ctrl_sports_all | raw | 24 | 6 | 2 | 4.53 | -0.121 | 0.467 | 0.508 |
| ctrl_sports_all | cal | 24 | 6 | 2 | 4.98 | -0.137 | 0.496 | 0.529 |
| G_no_taker_filter | max | 2896 | 284 | 353 | 525 | -0.0523 | 0.086 | 0.107 |
| G_no_taker_filter | raw | 2896 | 284 | 353 | 462 | -0.0317 | 0.0681 | 0.0894 |
| G_no_taker_filter | cal | 2896 | 284 | 353 | 344 | 0.0283 | 0.0261 | 0.0378 |
| G_any_market_type | max | 3394 | 392 | 405 | 598 | -0.0416 | 0.0615 | 0.121 |
| G_any_market_type | raw | 3394 | 392 | 405 | 519 | -0.0199 | 0.0442 | 0.0865 |
| G_any_market_type | cal | 3394 | 392 | 405 | 422 | 0.0238 | 0.0258 | 0.0389 |
| ctrl_sports_pregame_any_market_type | max | 7317 | 850 | 417 | 733 | -0.056 | 0.668 | 0.522 |
| ctrl_sports_pregame_any_market_type | raw | 7317 | 850 | 417 | 645 | -0.0454 | 0.599 | 0.394 |
| ctrl_sports_pregame_any_market_type | cal | 7317 | 850 | 417 | 705 | -0.0461 | 0.587 | 0.48 |
| ctrl_sports_all_any_market_type | max | 7851 | 1188 | 508 | 862 | -0.0565 | 0.691 | 0.653 |
| ctrl_sports_all_any_market_type | raw | 7851 | 1188 | 508 | 773 | -0.0467 | 0.633 | 0.545 |
| ctrl_sports_all_any_market_type | cal | 7851 | 1188 | 508 | 827 | -0.0465 | 0.593 | 0.573 |

## A10. Мощность группового теста



| n_orca | pi | reps | power_stake_0.05 | power_count_0.05 | power_acat_0.05 | power_stake_0.01 | power_count_0.01 | power_acat_0.01 |
|---|---|---|---|---|---|---|---|---|
| 5 | 0.8 | 200 | 0.35 | 0.215 | 0.355 | 0.09 | 0.045 | 0.085 |
| 5 | 1.0 | 200 | 0.5 | 0.35 | 0.535 | 0.19 | 0.12 | 0.22 |
| 5 | lucky | 200 | 0.035 | 0.02 | 0.03 | 0.005 | 0.005 | 0 |
| 10 | 0.8 | 200 | 0.805 | 0.6 | 0.82 | 0.5 | 0.285 | 0.485 |
| 10 | 1.0 | 200 | 0.955 | 0.775 | 0.95 | 0.83 | 0.5 | 0.82 |
| 10 | lucky | 200 | 0.04 | 0.03 | 0.03 | 0 | 0.005 | 0 |
| 20 | 0.8 | 200 | 1 | 0.975 | 1 | 0.995 | 0.895 | 0.99 |
| 20 | 1.0 | 200 | 1 | 1 | 1 | 1 | 0.995 | 1 |
| 20 | lucky | 200 | 0.06 | 0.035 | 0.035 | 0.015 | 0.01 | 0.015 |
| 50 | 0.8 | 200 | 1 | 1 | 1 | 1 | 1 | 1 |
| 50 | 1.0 | 200 | 1 | 1 | 1 | 1 | 1 | 1 |
| 50 | lucky | 200 | 0.05 | 0.055 | 0.05 | 0 | 0.01 | 0 |
| 100 | 0.8 | 200 | 1 | 1 | 1 | 1 | 1 | 1 |
| 100 | 1.0 | 200 | 1 | 1 | 1 | 1 | 1 | 1 |
| 100 | lucky | 200 | 0.045 | 0.025 | 0.045 | 0.01 | 0.005 | 0 |
| 200 | 0.8 | 200 | 1 | 1 | 1 | 1 | 1 | 1 |
| 200 | 1.0 | 200 | 1 | 1 | 1 | 1 | 1 | 1 |
| 200 | lucky | 200 | 0.05 | 0.025 | 0.04 | 0.01 | 0.005 | 0.005 |

## A11. Нулевой прогон группового теста, 5000 повторов



| p | P(p<=0.01) | P(p<=0.05) | P(p<=0.1) | P(p<=0.2) | P(p<=0.5) | mean |
|---|---|---|---|---|---|---|
| p_stake | 0.0108 | 0.0492 | 0.103 | 0.199 | 0.496 | 0.5 |
| p_count | 0.0072 | 0.0388 | 0.0964 | 0.2 | 0.481 | 0.516 |
| p_acat | 0.0098 | 0.0504 | 0.102 | 0.206 | 0.494 | 0.504 |

## A12. Позитивный контроль



| case | t0_utc | t0_source | proxy_utc | n_markets | n_events | yes_bets_72h | wallets | stake | pnl_entry | new_wallets(age<7d) | new_wallets_pnl | new_wallets_pnl_ge_10k | pnl_of_those | in_profile_bets | G_units |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| iran_strike_2026_02_28 | 2026-02-28 06:15:00+00:00 | events.csv | 2026-02-28 06:20:00+00 | 29 | 14 | 3642 | 3257 | 2,892,931 | 6,642,249 | 1299 | 3,317,923 | 60 | 2,500,983 | 43 | 0 |
| maduro_2026_01_03 | 2026-01-03 06:00:00+00:00 | events.csv | 2026-01-03 06:20:00+00 | 14 | 7 | 352 | 296 | 292,807 | 954,920 | 74 | 355,130 | 6 | 286,879 | 4 | 0 |

## A15. Групповой тест v3 (№61–62: все ставки G, кластеры по событию)



| group | h0 | cluster | n_bets | n_events | n_clusters | stake | wins | exp_wins | S_rel | t | p_norm | p_wcb |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G | max | event | 2552 | 265 | 265 | 12,246,121 | 271 | 452 | -0.0681 | -1.7 | 0.956 | 0.957 |
| G | cal | event | 2552 | 265 | 265 | 12,246,121 | 271 | 292 | 0.0114 | 0.293 | 0.385 | 0.459 |
| G | raw | event | 2552 | 265 | 265 | 12,246,121 | 271 | 398 | -0.0489 | -0.994 | 0.84 | 0.808 |
| G | max | category_week | 2552 | 265 | 99 | 12,246,121 | 271 | 452 | -0.0681 | -0.993 | 0.84 | 0.811 |
| G_military | max | event | 2127 | 205 | 205 | 10,602,245 | 254 | 384 | -0.0586 | -1.28 | 0.9 | 0.886 |
| G_military | cal | event | 2127 | 205 | 205 | 10,602,245 | 254 | 237 | 0.0279 | 0.625 | 0.266 | 0.38 |
| G_military | raw | event | 2127 | 205 | 205 | 10,602,245 | 254 | 334 | -0.0375 | -0.665 | 0.747 | 0.708 |
| G_military | max | category_week | 2127 | 205 | 62 | 10,602,245 | 254 | 384 | -0.0586 | -0.744 | 0.772 | 0.738 |
| G_us_politics | max | event | 425 | 61 | 61 | 1,643,876 | 17 | 67.9 | -0.129 | -2.73 | 0.997 | 1 |
| G_us_politics | cal | event | 425 | 61 | 61 | 1,643,876 | 17 | 55 | -0.0949 | -2.38 | 0.991 | 0.996 |
| G_us_politics | raw | event | 425 | 61 | 61 | 1,643,876 | 17 | 63.7 | -0.122 | -2.69 | 0.996 | 0.999 |
| G_us_politics | max | category_week | 425 | 61 | 37 | 1,643,876 | 17 | 67.9 | -0.129 | -2.37 | 0.991 | 0.995 |
| ctrl_sports_pregame | max | event | 24 | 6 | 6 | 66,851 | 2 | 5.16 | -0.145 | -1.06 | 0.855 | 0.876 |
| ctrl_sports_pregame | cal | event | 24 | 6 | 6 | 66,851 | 2 | 4.98 | -0.137 | -1.02 | 0.846 | 0.876 |
| ctrl_sports_pregame | raw | event | 24 | 6 | 6 | 66,851 | 2 | 4.53 | -0.121 | -0.992 | 0.839 | 0.874 |
| ctrl_sports_pregame | max | category_week | 24 | 6 | 5 | 66,851 | 2 | 5.16 | -0.145 | -1.03 | 0.849 | 0.876 |
| ctrl_entertainment | max | event | 288 | 29 | 29 | 1,375,920 | 26 | 33 | -0.0257 | -1.14 | 0.873 | 0.855 |
| ctrl_entertainment | cal | event | 288 | 29 | 29 | 1,375,920 | 26 | 29.2 | -0.0149 | -0.842 | 0.8 | 0.774 |
| ctrl_entertainment | raw | event | 288 | 29 | 29 | 1,375,920 | 26 | 30 | -0.0147 | -0.828 | 0.796 | 0.774 |
| ctrl_entertainment | max | category_week | 288 | 29 | 20 | 1,375,920 | 26 | 33 | -0.0257 | -1.04 | 0.85 | 0.838 |
| ctrl_sports_all | max | event | 24 | 6 | 6 | 66,851 | 2 | 5.16 | -0.145 | -1.06 | 0.855 | 0.879 |
| ctrl_sports_all | cal | event | 24 | 6 | 6 | 66,851 | 2 | 4.98 | -0.137 | -1.02 | 0.846 | 0.871 |
| ctrl_sports_all | raw | event | 24 | 6 | 6 | 66,851 | 2 | 4.53 | -0.121 | -0.992 | 0.839 | 0.871 |
| ctrl_sports_all | max | category_week | 24 | 6 | 5 | 66,851 | 2 | 5.16 | -0.145 | -1.03 | 0.849 | 0.878 |
| G_no_taker_filter | max | event | 2896 | 284 | 284 | 14,438,105 | 353 | 525 | -0.0523 | -1.09 | 0.862 | 0.836 |
| G_no_taker_filter | cal | event | 2896 | 284 | 284 | 14,438,105 | 353 | 344 | 0.0283 | 0.586 | 0.279 | 0.43 |
| G_no_taker_filter | raw | event | 2896 | 284 | 284 | 14,438,105 | 353 | 462 | -0.0317 | -0.541 | 0.706 | 0.649 |
| G_no_taker_filter | max | category_week | 2896 | 284 | 103 | 14,438,105 | 353 | 525 | -0.0523 | -0.692 | 0.756 | 0.715 |
| G_any_market_type | max | event | 3394 | 392 | 392 | 16,195,086 | 405 | 598 | -0.0416 | -1.23 | 0.891 | 0.886 |
| G_any_market_type | cal | event | 3394 | 392 | 392 | 16,195,086 | 405 | 422 | 0.0238 | 0.717 | 0.237 | 0.278 |
| G_any_market_type | raw | event | 3394 | 392 | 392 | 16,195,086 | 405 | 519 | -0.0199 | -0.49 | 0.688 | 0.653 |
| G_any_market_type | max | category_week | 3394 | 392 | 128 | 16,195,086 | 405 | 598 | -0.0416 | -0.765 | 0.778 | 0.748 |
| ctrl_sports_pregame_any_market_type | max | event | 7317 | 850 | 850 | 25,052,959 | 417 | 733 | -0.056 | -2.45 | 0.993 | 0.997 |
| ctrl_sports_pregame_any_market_type | cal | event | 7317 | 850 | 850 | 25,052,959 | 417 | 705 | -0.0461 | -2.07 | 0.981 | 0.986 |
| ctrl_sports_pregame_any_market_type | raw | event | 7317 | 850 | 850 | 25,052,959 | 417 | 645 | -0.0454 | -2.11 | 0.982 | 0.987 |
| ctrl_sports_pregame_any_market_type | max | category_week | 7317 | 850 | 96 | 25,052,959 | 417 | 733 | -0.056 | -2.15 | 0.984 | 0.989 |
| ctrl_entertainment_any_market_type | max | event | 734 | 179 | 179 | 2,589,344 | 64 | 110 | -0.0582 | -2.17 | 0.985 | 0.993 |
| ctrl_entertainment_any_market_type | cal | event | 734 | 179 | 179 | 2,589,344 | 64 | 101 | -0.0456 | -1.86 | 0.968 | 0.981 |
| ctrl_entertainment_any_market_type | raw | event | 734 | 179 | 179 | 2,589,344 | 64 | 98.9 | -0.0447 | -1.72 | 0.958 | 0.968 |
| ctrl_entertainment_any_market_type | max | category_week | 734 | 179 | 68 | 2,589,344 | 64 | 110 | -0.0582 | -1.66 | 0.951 | 0.97 |

## A16. v3: leave-one-event-out (топ-5 по |T_e|)



| group | h0 | rank_abs | dropped | question | T_e | S_rel | t | p_norm | p_wcb |
|---|---|---|---|---|---|---|---|---|---|
| G | max | 1 | 114242 | US strikes Iran by January 31, 2026? | 337,425 | -0.118 | -3.3 | 1 | 1 |
| G | max | 2 | 13551 | Trump ends Ukraine war in first 90 days? | -242,899 | -0.0517 | -1.39 | 0.918 | 0.914 |
| G | max | 3 | 143573 | Khamenei out as Supreme Leader of Iran by January 31? | -145,930 | -0.0602 | -1.47 | 0.929 | 0.92 |
| G | max | 4 | 117606 | Israel strikes Iran by January 31, 2026? | -90,279 | -0.0624 | -1.54 | 0.939 | 0.938 |
| G | max | 5 | 17088 | Russia x Ukraine ceasefire before July? | -78,986 | -0.0629 | -1.56 | 0.941 | 0.939 |
| G | max | 0 | 114242;13551;143573;117606;17088 | all top-5 | -220,668 | -0.0797 | -3.46 | 1 | 1 |
| G | cal | 1 | 114242 | US strikes Iran by January 31, 2026? | 437,960 | -0.0301 | -1.56 | 0.94 | 0.945 |
| G | cal | 2 | 143573 | Khamenei out as Supreme Leader of Iran by January 31? | -86,272 | 0.0198 | 0.481 | 0.315 | 0.444 |
| G | cal | 3 | 21903 | Israel military action against Iran before July? | 73,218 | 0.00549 | 0.141 | 0.444 | 0.49 |
| G | cal | 4 | 16180 | Maduro out in 2025? | 72,060 | 0.00587 | 0.144 | 0.443 | 0.488 |
| G | cal | 5 | 117606 | Israel strikes Iran by January 31, 2026? | -57,745 | 0.0166 | 0.417 | 0.339 | 0.456 |
| G | cal | 0 | 114242;143573;21903;16180;117606 | all top-5 | 439,221 | -0.0376 | -2.42 | 0.992 | 0.992 |
| G_military | max | 1 | 114242 | US strikes Iran by January 31, 2026? | 337,425 | -0.116 | -2.77 | 0.997 | 1 |
| G_military | max | 2 | 13551 | Trump ends Ukraine war in first 90 days? | -242,899 | -0.0387 | -0.905 | 0.817 | 0.783 |
| G_military | max | 3 | 143573 | Khamenei out as Supreme Leader of Iran by January 31? | -145,930 | -0.0486 | -1.03 | 0.849 | 0.814 |
| G_military | max | 4 | 117606 | Israel strikes Iran by January 31, 2026? | -90,279 | -0.0517 | -1.12 | 0.868 | 0.853 |
| G_military | max | 5 | 17088 | Russia x Ukraine ceasefire before July? | -78,986 | -0.0524 | -1.14 | 0.872 | 0.854 |
| G_military | max | 0 | 114242;13551;143573;117606;17088 | all top-5 | -220,668 | -0.0662 | -2.51 | 0.994 | 0.995 |
| G_military | cal | 1 | 114242 | US strikes Iran by January 31, 2026? | 437,960 | -0.0172 | -0.79 | 0.785 | 0.788 |
| G_military | cal | 2 | 143573 | Khamenei out as Supreme Leader of Iran by January 31? | -86,272 | 0.0391 | 0.821 | 0.206 | 0.324 |
| G_military | cal | 3 | 21903 | Israel military action against Iran before July? | 73,218 | 0.0212 | 0.476 | 0.317 | 0.453 |
| G_military | cal | 4 | 16180 | Maduro out in 2025? | 72,060 | 0.0226 | 0.478 | 0.316 | 0.452 |
| G_military | cal | 5 | 117606 | Israel strikes Iran by January 31, 2026? | -57,745 | 0.0344 | 0.752 | 0.226 | 0.338 |
| G_military | cal | 0 | 114242;143573;21903;16180;117606 | all top-5 | 439,221 | -0.0227 | -1.36 | 0.914 | 0.908 |
| G_us_politics | max | 1 | 14178 | Will Trump pardon Ross Ulbricht in his first 100 days? | -46,866 | -0.113 | -2.67 | 0.996 | 0.999 |
| G_us_politics | max | 2 | 14199 | Will Trump create Bitcoin reserve in first 100 days? | -36,205 | -0.118 | -2.56 | 0.995 | 0.999 |
| G_us_politics | max | 3 | 41136 | US government shutdown by October 1? | -23,481 | -0.126 | -2.55 | 0.995 | 0.999 |
| G_us_politics | max | 4 | 33495 | Will Trump meet with Xi Jinping by October 31? | -22,430 | -0.123 | -2.55 | 0.995 | 0.998 |
| G_us_politics | max | 5 | 22987 | Will Trump pardon Sam Bankman-Fried in 2025? | 21,237 | -0.149 | -3.12 | 0.999 | 1 |
| G_us_politics | max | 0 | 14178;14199;41136;33495;22987 | all top-5 | -107,745 | -0.104 | -3.23 | 0.999 | 1 |
| G_us_politics | cal | 1 | 14178 | Will Trump pardon Ross Ulbricht in his first 100 days? | -41,552 | -0.0777 | -2.26 | 0.988 | 0.992 |
| G_us_politics | cal | 2 | 14199 | Will Trump create Bitcoin reserve in first 100 days? | -26,401 | -0.0869 | -2.16 | 0.985 | 0.991 |
| G_us_politics | cal | 3 | 22987 | Will Trump pardon Sam Bankman-Fried in 2025? | 24,901 | -0.115 | -2.98 | 0.999 | 1 |
| G_us_politics | cal | 4 | 33495 | Will Trump meet with Xi Jinping by October 31? | -20,304 | -0.088 | -2.18 | 0.985 | 0.99 |
| G_us_politics | cal | 5 | 41136 | US government shutdown by October 1? | -14,977 | -0.0937 | -2.21 | 0.986 | 0.992 |
| G_us_politics | cal | 0 | 14178;14199;22987;33495;41136 | all top-5 | -78,334 | -0.0773 | -3.14 | 0.999 | 1 |

## A17. v3: топ-15 событий G по T_e (p_max)



| event_id | question | n_bets | n_wallets | stake | wins | exp_wins | T_max | T_cal | rank_T_max |
|---|---|---|---|---|---|---|---|---|---|
| 114242 | US strikes Iran by January 31, 2026? | 549 | 454 | 2,330,736 | 129 | 124 | 337,425 | 437,960 | 1 |
| 21903 | Israel military action against Iran before July? | 17 | 17 | 96,903 | 17 | 5.46 | 65,865 | 73,218 | 2 |
| 162818 | Khamenei out as Supreme Leader of Iran by February 28? | 71 | 71 | 276,315 | 18 | 8.81 | 32,776 | 46,567 | 3 |
| 89411 | Will Trump meet with Zelenskyy by December 28? | 6 | 6 | 54,164 | 4 | 1.75 | 27,293 | 27,431 | 4 |
| 168115 | Israel strikes Iran by February 28, 2026? | 13 | 13 | 35,485 | 13 | 3.85 | 26,174 | 28,471 | 5 |
| 22987 | Will Trump pardon Sam Bankman-Fried in 2025? | 13 | 12 | 72,896 | 6 | 3.41 | 21,237 | 24,901 | 6 |
| 17522 | Will Russia capture Pokrovsk by December 31? | 12 | 11 | 39,006 | 10 | 3.06 | 20,275 | 25,484 | 7 |
| 24906 | Israel strike on Iranian nuclear facility before July? | 4 | 4 | 24,402 | 3 | 1.03 | 12,656 | 13,254 | 8 |
| 27192 | Israel x Iran ceasefire before July?  | 17 | 17 | 34,607 | 2 | 1.34 | 7.57e+03 | 8.79e+03 | 9 |
| 189845 | Will the US not strike Iran by February 28, 2026? | 1 | 1 | 10,174 | 1 | 0.426 | 5.84e+03 | 5.84e+03 | 10 |
| 12563 | Will Israel invade Syria in 2024? | 7 | 7 | 18,476 | 4 | 2.37 | 5.63e+03 | 6.32e+03 | 11 |
| 14262 | Trump declassifies Epstein list in first 100 days? | 3 | 3 | 8.57e+03 | 2 | 0.822 | 4.22e+03 | 4.64e+03 | 12 |
| 51169 | Will Hamas release all Israeli hostages by October 31? | 6 | 6 | 10,967 | 4 | 1.56 | 3.93e+03 | 5.36e+03 | 13 |
| 23806 | Israel military action on Yemen before June? | 1 | 1 | 4.49e+03 | 1 | 0.437 | 2.53e+03 | 2.53e+03 | 14 |
| 39885 | Will Russia capture Pokrovsk train station by October 31? | 2 | 2 | 4.64e+03 | 2 | 0.842 | 2.49e+03 | 2.79e+03 | 15 |

## A18. v3: нулевая проверка (1000 повторов на закон)



| law | p | P(p<=0.01) | P(p<=0.05) | P(p<=0.1) | mean_S |
|---|---|---|---|---|---|
| null_A | p_norm | 0 | 0 | 0 | -1,482,794 |
| null_A | p_wcb | 0 | 0 | 0 | -1,482,794 |
| null_M | p_norm | 0 | 0.011 | 0.052 | 12,627 |
| null_M | p_wcb | 0 | 0.017 | 0.042 | 12,627 |

## A19. Времена событий: первоисточники против рыночного прокси



| event_id | t_first_public_utc | t_official_utc | proxy_utc | proxy_market | proxy_minus_first_min | proxy_minus_official_min |
|---|---|---|---|---|---|---|
| iran_strike_2025_06_13 | 2025-06-12 23:30:00+00:00 |  | 2025-06-13 00:00:00+00:00 | Israel military action against Iran by Monday? | 30 |  |
| us_strike_2025_06_21 | 2025-06-21 23:50:00+00:00 | 2025-06-22 02:02:00+00:00 | 2025-06-21 23:50:00+00:00 | US military action against Iran by Sunday? | 0 | -132 |
| iran_strike_2026_02_28 | 2026-02-28 06:15:00+00:00 |  | 2026-02-28 06:20:00+00:00 | Israel strikes Iran by February 28, 2026? | 5 |  |
| maduro_2026_01_03 | 2026-01-03 06:00:00+00:00 | 2026-01-03 09:25:00+00:00 | 2026-01-03 06:20:00+00:00 | US x Venezuela military engagement by January 15, 2026? | 20 | -185 |
| tariff_pause_2025_04_09 | 2025-04-09 17:18:00+00:00 | 2025-04-09 17:18:00+00:00 | 2025-04-09 17:30:00+00:00 | Will Trump reduce majority of tariffs before July? | 12 | 12 |
| zachxbt_2026_02_26 |  |  | 2026-02-26 13:40:00+00:00 | Will ZachXBT release his investigation on February 26, 8-9am? |  |  |
| china_tariff_2025_10_10 |  |  |  | нет рынка, разрешившегося YES |  |  |
| iran_moratorium_2026 |  |  |  | нет рынка, разрешившегося YES |  |  |
| cbs_interview_2026_03_09 |  |  |  | нет рынка, разрешившегося YES |  |  |

## A20. group_test_v3_u3



| group | h0 | cluster | n_bets | n_wallets | n_events | n_clusters | stake | wins | exp_wins | S | S_rel | t | p_norm | p_wcb | top_cluster_share_of_S |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G | max | event | 3327 | 2904 | 310 | 310 | 17,272,747 | 449 | 614 | -998,295 | -0.0578 | -1.41 | 0.921 | 0.911 |  |
| G | cal | event | 3327 | 2904 | 310 | 310 | 17,272,747 | 449 | 384 | 565,245 | 0.0327 | 0.816 | 0.207 | 0.266 | 1.05 |
| G | raw | event | 3327 | 2904 | 310 | 310 | 17,272,747 | 449 | 537 | -685,716 | -0.0397 | -0.799 | 0.788 | 0.748 |  |
| G | max | category_week | 3327 | 2904 | 310 | 109 | 17,272,747 | 449 | 614 | -971,920 | -0.0563 | -0.909 | 0.818 | 0.793 |  |
| G_military | max | event | 2818 | 2423 | 244 | 244 | 15,237,783 | 430 | 536 | -748,008 | -0.0491 | -1.06 | 0.856 | 0.84 |  |
| G_military | cal | event | 2818 | 2423 | 244 | 244 | 15,237,783 | 430 | 321 | 749,110 | 0.0492 | 1.09 | 0.139 | 0.171 | 0.794 |
| G_military | raw | event | 2818 | 2423 | 244 | 244 | 15,237,783 | 430 | 464 | -447,103 | -0.0293 | -0.523 | 0.7 | 0.664 |  |
| G_military | max | category_week | 2818 | 2423 | 244 | 69 | 15,237,783 | 430 | 536 | -721,632 | -0.0474 | -0.678 | 0.751 | 0.711 |  |
| G_us_politics | max | event | 509 | 493 | 67 | 67 | 2,034,964 | 19 | 78.3 | -250,287 | -0.123 | -3.1 | 0.999 | 1 |  |
| G_us_politics | cal | event | 509 | 493 | 67 | 67 | 2,034,964 | 19 | 63.7 | -183,865 | -0.0904 | -2.73 | 0.997 | 0.999 |  |
| G_us_politics | raw | event | 509 | 493 | 67 | 67 | 2,034,964 | 19 | 73.7 | -238,613 | -0.117 | -3.07 | 0.999 | 1 |  |
| G_us_politics | max | category_week | 509 | 493 | 67 | 40 | 2,034,964 | 19 | 78.3 | -250,287 | -0.123 | -2.71 | 0.997 | 0.999 |  |
| ctrl_sports_pregame | max | event | 24 | 23 | 6 | 6 | 66,851 | 2 | 5.16 | -9.72e+03 | -0.145 | -1.06 | 0.855 | 0.871 |  |
| ctrl_sports_pregame | cal | event | 24 | 23 | 6 | 6 | 66,851 | 2 | 4.98 | -9.18e+03 | -0.137 | -1.02 | 0.846 | 0.874 |  |
| ctrl_sports_pregame | raw | event | 24 | 23 | 6 | 6 | 66,851 | 2 | 4.53 | -8.09e+03 | -0.121 | -0.992 | 0.839 | 0.877 |  |
| ctrl_sports_pregame | max | category_week | 24 | 23 | 6 | 5 | 66,851 | 2 | 5.16 | -9.72e+03 | -0.145 | -1.03 | 0.849 | 0.881 |  |
| ctrl_entertainment | max | event | 291 | 288 | 31 | 31 | 1,379,287 | 27 | 33.3 | -34,580 | -0.0251 | -1.12 | 0.868 | 0.85 |  |
| ctrl_entertainment | cal | event | 291 | 288 | 31 | 31 | 1,379,287 | 27 | 29.5 | -19,731 | -0.0143 | -0.808 | 0.791 | 0.765 |  |
| ctrl_entertainment | raw | event | 291 | 288 | 31 | 31 | 1,379,287 | 27 | 30.3 | -19,491 | -0.0141 | -0.797 | 0.787 | 0.763 |  |
| ctrl_entertainment | max | category_week | 291 | 288 | 31 | 22 | 1,379,287 | 27 | 33.3 | -34,580 | -0.0251 | -1.01 | 0.844 | 0.833 |  |
| ctrl_sports_all | max | event | 24 | 23 | 6 | 6 | 66,851 | 2 | 5.16 | -9.72e+03 | -0.145 | -1.06 | 0.855 | 0.872 |  |
| ctrl_sports_all | cal | event | 24 | 23 | 6 | 6 | 66,851 | 2 | 4.98 | -9.18e+03 | -0.137 | -1.02 | 0.846 | 0.873 |  |
| ctrl_sports_all | raw | event | 24 | 23 | 6 | 6 | 66,851 | 2 | 4.53 | -8.09e+03 | -0.121 | -0.992 | 0.839 | 0.873 |  |
| ctrl_sports_all | max | category_week | 24 | 23 | 6 | 5 | 66,851 | 2 | 5.16 | -9.72e+03 | -0.145 | -1.03 | 0.849 | 0.877 |  |
| G_no_taker_filter | max | event | 3752 | 3259 | 331 | 331 | 20,117,028 | 542 | 704 | -725,946 | -0.0361 | -0.737 | 0.77 | 0.742 |  |
| G_no_taker_filter | cal | event | 3752 | 3259 | 331 | 331 | 20,117,028 | 542 | 446 | 1,136,056 | 0.0565 | 1.09 | 0.138 | 0.213 | 0.724 |
| G_no_taker_filter | raw | event | 3752 | 3259 | 331 | 331 | 20,117,028 | 542 | 617 | -335,651 | -0.0167 | -0.287 | 0.613 | 0.588 |  |
| G_no_taker_filter | max | category_week | 3752 | 3259 | 331 | 113 | 20,117,028 | 542 | 704 | -694,362 | -0.0345 | -0.499 | 0.691 | 0.663 |  |
| G_any_market_type | max | event | 4189 | 3698 | 446 | 446 | 21,279,659 | 586 | 765 | -842,810 | -0.0396 | -1.13 | 0.87 | 0.859 |  |
| G_any_market_type | cal | event | 4189 | 3698 | 446 | 446 | 21,279,659 | 586 | 518 | 808,858 | 0.038 | 1.1 | 0.136 | 0.165 | 0.735 |
| G_any_market_type | raw | event | 4189 | 3698 | 446 | 446 | 21,279,659 | 586 | 663 | -410,304 | -0.0193 | -0.458 | 0.676 | 0.65 |  |
| G_any_market_type | max | category_week | 4189 | 3698 | 446 | 138 | 21,279,659 | 586 | 765 | -816,049 | -0.0383 | -0.738 | 0.77 | 0.747 |  |
| ctrl_sports_pregame_any_market_type | max | event | 7965 | 7525 | 904 | 904 | 27,122,882 | 452 | 830 | -1,586,515 | -0.0585 | -2.77 | 0.997 | 0.999 |  |
| ctrl_sports_pregame_any_market_type | cal | event | 7965 | 7525 | 904 | 904 | 27,122,882 | 452 | 788 | -1,290,749 | -0.0476 | -2.32 | 0.99 | 0.994 |  |
| ctrl_sports_pregame_any_market_type | raw | event | 7965 | 7525 | 904 | 904 | 27,122,882 | 452 | 739 | -1,311,163 | -0.0483 | -2.44 | 0.993 | 0.996 |  |
| ctrl_sports_pregame_any_market_type | max | category_week | 7965 | 7525 | 904 | 104 | 27,122,882 | 452 | 830 | -1,586,515 | -0.0585 | -2.4 | 0.992 | 0.995 |  |
| ctrl_entertainment_any_market_type | max | event | 752 | 714 | 188 | 188 | 2,630,551 | 66 | 112 | -152,977 | -0.0582 | -2.2 | 0.986 | 0.994 |  |
| ctrl_entertainment_any_market_type | cal | event | 752 | 714 | 188 | 188 | 2,630,551 | 66 | 103 | -119,729 | -0.0455 | -1.88 | 0.97 | 0.984 |  |
| ctrl_entertainment_any_market_type | raw | event | 752 | 714 | 188 | 188 | 2,630,551 | 66 | 101 | -117,898 | -0.0448 | -1.76 | 0.96 | 0.974 |  |
| ctrl_entertainment_any_market_type | max | category_week | 752 | 714 | 188 | 71 | 2,630,551 | 66 | 112 | -152,977 | -0.0582 | -1.68 | 0.954 | 0.972 |  |
| Gcrypto | max | event | 1620 | 1478 | 172 | 172 | 7,888,671 | 212 | 307 | -577,345 | -0.0732 | -1.88 | 0.97 | 0.971 |  |
| Gcrypto | cal | event | 1620 | 1478 | 172 | 172 | 7,888,671 | 212 | 264 | -333,588 | -0.0423 | -1.16 | 0.877 | 0.87 |  |
| Gcrypto | raw | event | 1620 | 1478 | 172 | 172 | 7,888,671 | 212 | 284 | -449,752 | -0.057 | -1.59 | 0.944 | 0.938 |  |
| Gcrypto | max | category_week | 1620 | 1478 | 172 | 68 | 7,888,671 | 212 | 307 | -577,070 | -0.0732 | -1.61 | 0.947 | 0.944 |  |
| Gcrypto_no_taker_filter | max | event | 1950 | 1767 | 190 | 190 | 10,333,915 | 262 | 375 | -913,341 | -0.0884 | -2.83 | 0.998 | 0.999 |  |
| Gcrypto_no_taker_filter | cal | event | 1950 | 1767 | 190 | 190 | 10,333,915 | 262 | 323 | -561,781 | -0.0544 | -1.96 | 0.975 | 0.977 |  |
| Gcrypto_no_taker_filter | raw | event | 1950 | 1767 | 190 | 190 | 10,333,915 | 262 | 347 | -752,740 | -0.0728 | -2.62 | 0.996 | 0.998 |  |
| Gcrypto_no_taker_filter | max | category_week | 1950 | 1767 | 190 | 71 | 10,333,915 | 262 | 375 | -913,066 | -0.0884 | -2.28 | 0.989 | 0.992 |  |

## A20. group_test_v3_power_u3



| h0 | placement | n_orca | pi | reps | power_norm_0.05 | power_wcb_0.05 | power_norm_0.01 | mean_S |
|---|---|---|---|---|---|---|---|---|
| max | spread | 5 | 0.8 | 200 | 0.025 | 0.03 | 0 | 123,526 |
| max | spread | 5 | 1 | 200 | 0.025 | 0.025 | 0 | 109,980 |
| max | spread | 5 | 0 | 200 | 0.01 | 0.01 | 0 | -22,051 |
| max | spread | 10 | 0.8 | 200 | 0.02 | 0.035 | 0 | 226,288 |
| max | spread | 10 | 1 | 200 | 0.02 | 0.02 | 0 | 221,068 |
| max | spread | 10 | 0 | 200 | 0.005 | 0.005 | 0.005 | -126,766 |
| max | spread | 20 | 0.8 | 200 | 0.05 | 0.05 | 0.005 | 524,520 |
| max | spread | 20 | 1 | 200 | 0.045 | 0.07 | 0.005 | 558,896 |
| max | spread | 20 | 0 | 200 | 0.02 | 0.02 | 0 | -158,188 |
| max | spread | 50 | 0.8 | 200 | 0.17 | 0.19 | 0.025 | 1,113,873 |
| max | spread | 50 | 1 | 200 | 0.295 | 0.28 | 0.05 | 1,222,097 |
| max | spread | 50 | 0 | 200 | 0.01 | 0.01 | 0 | -60,589 |
| max | one_event | 5 | 0.8 | 200 | 0.03 | 0.025 | 0 | 96,092 |
| max | one_event | 5 | 1 | 200 | 0.015 | 0.025 | 0 | 22,928 |
| max | one_event | 5 | 0 | 200 | 0 | 0.005 | 0 | 33,947 |
| max | one_event | 10 | 0.8 | 200 | 0.045 | 0.04 | 0 | 204,590 |
| max | one_event | 10 | 1 | 200 | 0.03 | 0.03 | 0.005 | 214,127 |
| max | one_event | 10 | 0 | 200 | 0.02 | 0.03 | 0 | -68,587 |
| max | one_event | 20 | 0.8 | 200 | 0.015 | 0.025 | 0 | 403,097 |
| max | one_event | 20 | 1 | 200 | 0.04 | 0.04 | 0 | 396,992 |
| max | one_event | 20 | 0 | 200 | 0 | 0 | 0 | 47,303 |
| max | one_event | 50 | 0.8 | 200 | 0.045 | 0.04 | 0 | 1,085,529 |
| max | one_event | 50 | 1 | 200 | 0.055 | 0.05 | 0 | 1,253,438 |
| max | one_event | 50 | 0 | 200 | 0.015 | 0.015 | 0 | 21,788 |
| cal | spread | 5 | 0.8 | 200 | 0 | 0 | 0 | 109,902 |
| cal | spread | 5 | 1 | 200 | 0 | 0.01 | 0 | 193,777 |
| cal | spread | 5 | 0 | 200 | 0 | 0.01 | 0 | -16,091 |
| cal | spread | 10 | 0.8 | 200 | 0.01 | 0.025 | 0 | 272,421 |
| cal | spread | 10 | 1 | 200 | 0.025 | 0.03 | 0.005 | 275,114 |
| cal | spread | 10 | 0 | 200 | 0 | 0 | 0 | -80,312 |
| cal | spread | 20 | 0.8 | 200 | 0.04 | 0.075 | 0 | 348,779 |
| cal | spread | 20 | 1 | 200 | 0.085 | 0.135 | 0.01 | 521,456 |
| cal | spread | 20 | 0 | 200 | 0 | 0.01 | 0 | 47,220 |
| cal | spread | 50 | 0.8 | 200 | 0.43 | 0.56 | 0.195 | 1,196,496 |
| cal | spread | 50 | 1 | 200 | 0.6 | 0.645 | 0.31 | 1,338,505 |
| cal | spread | 50 | 0 | 200 | 0 | 0 | 0 | -63,808 |
| cal | one_event | 5 | 0.8 | 200 | 0 | 0.005 | 0 | 52,950 |
| cal | one_event | 5 | 1 | 200 | 0 | 0.005 | 0 | 141,912 |
| cal | one_event | 5 | 0 | 200 | 0.005 | 0.01 | 0 | -33,987 |
| cal | one_event | 10 | 0.8 | 200 | 0.01 | 0.015 | 0 | 129,979 |
| cal | one_event | 10 | 1 | 200 | 0.01 | 0.005 | 0 | 272,767 |
| cal | one_event | 10 | 0 | 200 | 0.015 | 0.02 | 0 | 62,386 |
| cal | one_event | 20 | 0.8 | 200 | 0.025 | 0.03 | 0 | 425,841 |
| cal | one_event | 20 | 1 | 200 | 0.03 | 0.035 | 0 | 555,207 |
| cal | one_event | 20 | 0 | 200 | 0 | 0 | 0 | -102,809 |
| cal | one_event | 50 | 0.8 | 200 | 0.01 | 0.005 | 0 | 1,112,202 |
| cal | one_event | 50 | 1 | 200 | 0.01 | 0.005 | 0 | 1,321,938 |
| cal | one_event | 50 | 0 | 200 | 0.01 | 0.02 | 0 | 36,422 |

## A20. pc_summary_u3



| case | t0_utc | t0_source | proxy_utc | n_markets | n_events | yes_bets_72h | wallets | stake | pnl_entry | new_wallets(age<7d) | new_wallets_pnl | new_wallets_pnl_ge_10k | pnl_of_those | in_profile_bets | G_units |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| iran_strike_2026_02_28 | 2026-02-28 06:15:00+00:00 | events.csv | 2026-02-28 06:20:00+00 | 72 | 31 | 12891 | 8651 | 6,456,126 | 12,346,181 | 2718 | 4,818,322 | 75 | 3,243,624 | 87 | 0 |
| maduro_2026_01_03 | 2026-01-03 06:00:00+00:00 | events.csv | 2026-01-03 06:20:00+00 | 21 | 9 | 524 | 413 | 369,803 | 1,030,684 | 107 | 360,004 | 6 | 286,879 | 4 | 0 |
| zachxbt_2026_02_26 | 2026-02-26 13:41:04+00:00 | events.csv | 2026-02-26 13:40:00+00 | 11 | 4 | 2460 | 2292 | 1,516,937 | 3,289,671 | 495 | 1,841,804 | 29 | 1,585,358 | 0 | 0 |

## A20. pc_axiom_rank_u3



| profile | h0 | n_events | n_bets | S_rel | p_norm | p_wcb | axiom_T | axiom_rank | axiom_bets | wallet_in |
|---|---|---|---|---|---|---|---|---|---|---|
| Gcrypto_any_type | max | 507 | 2678 | -0.069 | 0.972 | 0.972 | 245,424 | 1 | 73 | True |
| Gcrypto_any_type | cal | 507 | 2678 | -0.0443 | 0.9 | 0.897 | 246,689 | 1 | 73 | True |
| Gcrypto_any_type_no_taker | max | 637 | 3478 | -0.0844 | 0.997 | 0.999 | 251,910 | 1 | 82 | True |
| Gcrypto_any_type_no_taker | cal | 637 | 3478 | -0.0584 | 0.979 | 0.98 | 253,267 | 1 | 82 | True |

## A20. universe_v3_yes_check



| set | res_in_sample | n | yes |
|---|---|---|---|
| added | False | 1978 | 0.12 |
| added | True | 1699 | 0.376 |
| base | False | 56 | 0.107 |
| base | True | 14630 | 0.233 |

## A20. universe_v3_calibration_slopes



| category | n_bets_base | n_bets_added | slope_base | slope_added | a_base | a_added |
|---|---|---|---|---|---|---|
| crypto | 7,768,871 | 516,295 | 1.06 | 1.13 | -0.0629 | -0.164 |
| elections | 3,121,487 | 279,582 | 1.15 | 0.941 | 0.00665 | -0.0301 |
| entertainment | 4,994,362 | 322,325 | 1.07 | 0.987 | -0.0615 | -0.0953 |
| macro_tariffs | 1,280,778 | 93,595 | 1.52 | 1.26 | 0.0232 | -0.023 |
| military_geopolitics | 2,182,799 | 723,965 | 1.13 | 1.18 | -0.118 | 0.0225 |
| other | 6,102,477 | 736,314 | 1.09 | 1.17 | -0.0224 | -0.0551 |
| sports | 27,998,077 | 2,474,244 | 1.04 | 1.24 | -0.0136 | 0.064 |
| us_politics | 1,622,679 | 182,991 | 1.09 | 1.49 | -0.0436 | -0.241 |

## A20. event_times_before_after



| event_id | t_first_public_utc_before | t_official_utc_before | timestamp_quality_before | t_first_public_utc_after | t_official_utc_after | timestamp_quality_after |
|---|---|---|---|---|---|---|
| iran_strike_2025_06_13 | 2025-06-12T23:30:00Z |  | 10min | 2025-06-12T23:30:00Z |  | 10min |
| us_strike_2025_06_21 | 2025-06-21T23:50:00Z | 2025-06-22T02:02:00Z | minute | 2025-06-21T23:50:59Z | 2025-06-22T02:02:00Z | second |
| iran_strike_2026_02_28 | 2026-02-28T06:15:00Z |  | minute | 2026-02-28T06:15:00Z | 2026-02-28T10:02:50Z | minute |
| maduro_2026_01_03 | 2026-01-03T06:00:00Z | 2026-01-03T09:25:00Z | minute | 2026-01-03T06:00:00Z | 2026-01-03T09:21:19Z | second |
| tariff_pause_2025_04_09 | 2025-04-09T17:18:00Z | 2025-04-09T17:18:00Z | minute | 2025-04-09T17:18:40Z | 2025-04-09T17:18:40Z | second |
| china_tariff_2025_10_10 |  | 2025-10-10T20:50:00Z | minute | 2025-10-10T14:57:52Z | 2025-10-10T20:50:01Z | second |
| zachxbt_2026_02_26 |  |  | TODO | 2026-02-26T13:41:04Z | 2026-02-26T13:41:04Z | second |
| iran_moratorium_2026 | 2026-03-23T11:04:00Z | 2026-03-23T11:04:00Z | minute | 2026-03-23T11:23:40Z | 2026-03-23T11:23:40Z | second |
| cbs_interview_2026_03_09 |  |  | TODO |  |  | TODO |
| iran_post_2026_03_23 | 2026-03-23T11:04:00Z | 2026-03-23T11:04:00Z | minute | 2026-03-23T11:23:40Z | 2026-03-23T11:23:40Z | second |

## A21. G-exact (комонотонная связка), p_cx и e-value (№65)



| group | h0 | n_bets | n_events | stake | wins | exp_wins | S | S_rel | sd_como | p_hybrid | p_como | p_cx | lattice_delta | lattice_mean | K_final | K_sup | p_e | lam_mean | n_events_e |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G | max | 3327 | 310 | 17,272,747 | 449 | 614 | -998,295 | -0.0578 | 1,155,811 | 0.803 | 0.796 | 1 | 4.12 | 152 | 1 | 1 | 1 | 0 | 310 |
| G | cal | 3327 | 310 | 17,272,747 | 449 | 384 | 565,245 | 0.0327 | 861,544 | 0.218 | 0.216 | 0.554 | 4.12 | 106 | 1 | 1 | 1 | 0 | 310 |
| G_no_taker_filter | max | 3752 | 331 | 20,117,028 | 542 | 704 | -725,946 | -0.0361 | 1,386,992 | 0.665 | 0.662 | 1 | 4.8 | 208 | 1 | 1 | 1 | 0 | 331 |
| G_no_taker_filter | cal | 3752 | 331 | 20,117,028 | 542 | 446 | 1,136,056 | 0.0565 | 1,045,855 | 0.153 | 0.152 | 0.362 | 4.8 | 141 | 1 | 1 | 1 | 0 | 331 |
| G_military | max | 2818 | 244 | 15,237,783 | 430 | 536 | -748,008 | -0.0491 | 1,147,222 | 0.717 | 0.715 | 1 | 3.63 | 116 | 1 | 1 | 1 | 0 | 244 |
| G_military | cal | 2818 | 244 | 15,237,783 | 430 | 321 | 749,110 | 0.0492 | 852,710 | 0.178 | 0.177 | 0.443 | 3.63 | 71.6 | 1 | 1 | 1 | 0 | 244 |
| G_us_politics | max | 509 | 67 | 2,034,964 | 19 | 78.3 | -250,287 | -0.123 | 140,625 | 0.974 | 0.986 | 1 | 0.485 | 4.25 | 1 | 1 | 1 | 0 | 67 |
| G_us_politics | cal | 509 | 67 | 2,034,964 | 19 | 63.7 | -183,865 | -0.0904 | 123,057 | 0.948 | 0.96 | 1 | 0.485 | 3.74 | 0.847 | 1 | 1 | 0.00332 | 67 |
| Gcrypto_any_type | max | 2678 | 507 | 12,311,954 | 354 | 538 | -850,088 | -0.069 | 740,648 | 0.877 | 0.875 | 1 | 2.94 | 180 | 0.216 | 1 | 1 | 0.00664 | 507 |
| Gcrypto_any_type | cal | 2678 | 507 | 12,311,954 | 354 | 482 | -545,499 | -0.0443 | 696,262 | 0.778 | 0.769 | 1 | 2.94 | 166 | 0.215 | 1 | 1 | 0.00828 | 507 |

## A21. G-exact: leave-one-event-out



| group | h0 | rank_abs | dropped | T_e | question | n_bets | n_events | stake | wins | exp_wins | S | S_rel | sd_como | p_hybrid | p_como | p_cx | lattice_delta | lattice_mean | K_final | K_sup | p_e | lam_mean | n_events_e |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G | max | 1 | 114242 | 484,612 | US strikes Iran by January 31, 2026? | 2700 | 309 | 14,653,914 | 247 | 456 | -1,482,906 | -0.101 | 818,962 | 0.972 | 0.982 | 1 | 3.49 | 132 | 1 | 1 | 1 | 0 | 309 |
| G | max | 2 | 108634 | -267,764 | Will the Iranian regime fall by June 30? | 3307 | 309 | 16,359,977 | 449 | 609 | -730,531 | -0.0447 | 1,082,031 | 0.725 | 0.722 | 1 | 3.9 | 150 | 1 | 1 | 1 | 0 | 309 |
| G | max | 3 | 13551 | -242,899 | Trump ends Ukraine war in first 90 days? | 3270 | 309 | 16,458,876 | 449 | 601 | -755,396 | -0.0459 | 1,102,483 | 0.726 | 0.725 | 1 | 3.92 | 155 | 1 | 1 | 1 | 0 | 309 |
| G | max | 4 | 102773 | 197,798 | Khamenei out as Supreme Leader of Iran by March 31? | 3248 | 309 | 16,893,013 | 398 | 597 | -1,196,093 | -0.0708 | 1,147,794 | 0.86 | 0.855 | 1 | 4.03 | 159 | 1 | 1 | 1 | 0 | 309 |
| G | max | 5 | 143573 | -145,930 | Khamenei out as Supreme Leader of Iran by January 31? | 3145 | 309 | 16,454,207 | 449 | 583 | -852,365 | -0.0518 | 1,121,970 | 0.76 | 0.757 | 1 | 3.92 | 154 | 1 | 1 | 1 | 0 | 309 |
| G | max | 0 | 114242;108634;13551;102773;143573 | 25,818 | all top-5 | 2362 | 305 | 11,728,998 | 196 | 391 | -1,024,112 | -0.0873 | 538,153 | 0.976 | 0.99 | 1 | 2.8 | 113 | 1 | 1 | 1 | 0 | 305 |
| G | cal | 1 | 114242 | 594,469 | US strikes Iran by January 31, 2026? | 2700 | 309 | 14,653,914 | 247 | 248 | -29,224 | -0.00199 | 487,458 | 0.447 | 0.445 | 1 | 3.49 | 85.6 | 1 | 1 | 1 | 0 | 309 |
| G | cal | 2 | 102773 | 263,473 | Khamenei out as Supreme Leader of Iran by March 31? | 3248 | 309 | 16,893,013 | 398 | 380 | 301,772 | 0.0179 | 858,582 | 0.288 | 0.285 | 0.743 | 4.03 | 108 | 1 | 1 | 1 | 0 | 309 |
| G | cal | 3 | 236840 | 108,028 | US x Iran ceasefire by March 2? | 3256 | 309 | 16,925,209 | 423 | 378 | 457,217 | 0.027 | 859,740 | 0.244 | 0.242 | 0.626 | 4.04 | 106 | 1 | 1 | 1 | 0 | 309 |
| G | cal | 4 | 143573 | -86,272 | Khamenei out as Supreme Leader of Iran by January 31? | 3145 | 309 | 16,454,207 | 449 | 366 | 651,517 | 0.0396 | 832,516 | 0.19 | 0.19 | 0.483 | 3.92 | 104 | 1 | 1 | 1 | 0 | 309 |
| G | cal | 5 | 21903 | 73,218 | Israel military action against Iran before July? | 3310 | 309 | 17,175,844 | 432 | 380 | 492,027 | 0.0286 | 860,996 | 0.235 | 0.233 | 0.602 | 4.1 | 107 | 1 | 1 | 1 | 0 | 309 |
| G | cal | 0 | 114242;102773;236840;143573;21903 | 952,917 | all top-5 | 2351 | 305 | 13,011,198 | 153 | 214 | -387,672 | -0.0298 | 423,432 | 0.841 | 0.839 | 1 | 3.1 | 77.4 | 1 | 1 | 1 | 0 | 305 |
| G_no_taker_filter | max | 1 | 114242 | 691,920 | US strikes Iran by January 31, 2026? | 3051 | 330 | 16,972,422 | 315 | 529 | -1,417,866 | -0.0835 | 961,938 | 0.935 | 0.941 | 1 | 4.05 | 177 | 1 | 1 | 1 | 0 | 330 |
| G_no_taker_filter | max | 2 | 102773 | 434,512 | Khamenei out as Supreme Leader of Iran by March 31? | 3668 | 330 | 19,396,617 | 487 | 686 | -1,160,458 | -0.0598 | 1,357,250 | 0.8 | 0.792 | 1 | 4.62 | 198 | 1 | 1 | 1 | 0 | 330 |
| G_no_taker_filter | max | 3 | 13551 | -329,082 | Trump ends Ukraine war in first 90 days? | 3685 | 330 | 19,028,276 | 542 | 689 | -396,864 | -0.0209 | 1,304,983 | 0.564 | 0.56 | 1 | 4.54 | 194 | 1 | 1 | 1 | 0 | 330 |
| G_no_taker_filter | max | 4 | 108634 | -273,730 | Will the Iranian regime fall by June 30? | 3729 | 330 | 19,183,601 | 542 | 698 | -452,216 | -0.0236 | 1,323,340 | 0.582 | 0.579 | 1 | 4.57 | 201 | 1 | 1 | 1 | 0 | 330 |
| G_no_taker_filter | max | 5 | 143573 | -162,851 | Khamenei out as Supreme Leader of Iran by January 31? | 3557 | 330 | 19,156,458 | 542 | 671 | -563,095 | -0.0294 | 1,350,723 | 0.618 | 0.615 | 1 | 4.57 | 190 | 1 | 1 | 1 | 0 | 330 |
| G_no_taker_filter | max | 0 | 114242;102773;13551;108634;143573 | 360,769 | all top-5 | 2682 | 326 | 13,269,264 | 260 | 458 | -1,086,715 | -0.0819 | 592,557 | 0.971 | 0.985 | 1 | 3.16 | 124 | 1 | 1 | 1 | 0 | 326 |
| G_no_taker_filter | cal | 1 | 114242 | 821,953 | US strikes Iran by January 31, 2026? | 3051 | 330 | 16,972,422 | 315 | 294 | 314,103 | 0.0185 | 571,952 | 0.263 | 0.258 | 0.627 | 4.05 | 124 | 1 | 1 | 1 | 0 | 330 |
| G_no_taker_filter | cal | 2 | 102773 | 580,720 | Khamenei out as Supreme Leader of Iran by March 31? | 3668 | 330 | 19,396,617 | 487 | 441 | 555,336 | 0.0286 | 1,036,020 | 0.244 | 0.242 | 0.622 | 4.62 | 137 | 1 | 1 | 1 | 0 | 330 |
| G_no_taker_filter | cal | 3 | 236840 | 106,256 | US x Iran ceasefire by March 2? | 3671 | 330 | 19,746,728 | 516 | 438 | 1,029,800 | 0.0522 | 1,044,220 | 0.166 | 0.166 | 0.4 | 4.71 | 143 | 1 | 1 | 1 | 0 | 330 |
| G_no_taker_filter | cal | 4 | 21903 | 98,866 | Israel military action against Iran before July? | 3733 | 330 | 19,992,285 | 523 | 442 | 1,037,190 | 0.0519 | 1,045,237 | 0.165 | 0.165 | 0.398 | 4.77 | 140 | 1 | 1 | 1 | 0 | 330 |
| G_no_taker_filter | cal | 5 | 143573 | -95,521 | Khamenei out as Supreme Leader of Iran by January 31? | 3557 | 330 | 19,156,458 | 542 | 427 | 1,231,577 | 0.0643 | 1,015,614 | 0.138 | 0.137 | 0.319 | 4.57 | 135 | 1 | 1 | 1 | 0 | 330 |
| G_no_taker_filter | cal | 0 | 114242;102773;236840;21903;143573 | 1,512,274 | all top-5 | 2672 | 326 | 14,796,399 | 215 | 258 | -376,218 | -0.0254 | 489,491 | 0.786 | 0.774 | 1 | 3.53 | 99.8 | 1 | 1 | 1 | 0 | 326 |

## A21. G-exact и e-value: мощность (α = 5%)



| h0 | placement | n_orca | pi | reps | power_como_0.05 | power_e_0.05 | power_como_0.01 | mean_S |
|---|---|---|---|---|---|---|---|---|
| max | spread | 5 | 0.8 | 200 | 0.08 | 0.02 | 0.025 | 59,545 |
| max | spread | 5 | 1 | 200 | 0.025 | 0.06 | 0.01 | 223,070 |
| max | spread | 5 | 0 | 200 | 0.055 | 0.01 | 0.01 | 76,363 |
| max | spread | 10 | 0.8 | 200 | 0.065 | 0.125 | 0.01 | 221,364 |
| max | spread | 10 | 1 | 200 | 0.055 | 0.16 | 0.015 | 273,726 |
| max | spread | 10 | 0 | 200 | 0.03 | 0 | 0.01 | 32,906 |
| max | spread | 20 | 0.8 | 200 | 0.055 | 0.445 | 0.015 | 384,451 |
| max | spread | 20 | 1 | 200 | 0.075 | 0.72 | 0.03 | 532,063 |
| max | spread | 20 | 0 | 200 | 0.05 | 0.005 | 0 | -129,091 |
| max | spread | 50 | 0.8 | 200 | 0.205 | 1 | 0.06 | 1,114,364 |
| max | spread | 50 | 1 | 200 | 0.25 | 1 | 0.06 | 1,225,191 |
| max | spread | 50 | 0 | 200 | 0.025 | 0.02 | 0.015 | 34,806 |
| max | one_event | 5 | 0.8 | 200 | 0.06 | 0.02 | 0.025 | 32,909 |
| max | one_event | 5 | 1 | 200 | 0.075 | 0.015 | 0.015 | 97,681 |
| max | one_event | 5 | 0 | 200 | 0.065 | 0.01 | 0.01 | 32,794 |
| max | one_event | 10 | 0.8 | 200 | 0.065 | 0.005 | 0.02 | 182,235 |
| max | one_event | 10 | 1 | 200 | 0.065 | 0.005 | 0.005 | 230,366 |
| max | one_event | 10 | 0 | 200 | 0.035 | 0.005 | 0.01 | -74,468 |
| max | one_event | 20 | 0.8 | 200 | 0.1 | 0.005 | 0.015 | 473,150 |
| max | one_event | 20 | 1 | 200 | 0.1 | 0.01 | 0.015 | 453,347 |
| max | one_event | 20 | 0 | 200 | 0.055 | 0.005 | 0.015 | -13,257 |
| max | one_event | 50 | 0.8 | 200 | 0.135 | 0.025 | 0.045 | 1,005,438 |
| max | one_event | 50 | 1 | 200 | 0.175 | 0.03 | 0.05 | 1,304,388 |
| max | one_event | 50 | 0 | 200 | 0.035 | 0.01 | 0.005 | 51,354 |
| cal | spread | 5 | 0.8 | 200 | 0.085 | 0.03 | 0.025 | 234,964 |
| cal | spread | 5 | 1 | 200 | 0.05 | 0.08 | 0.015 | 159,898 |
| cal | spread | 5 | 0 | 200 | 0.005 | 0 | 0 | -49,117 |
| cal | spread | 10 | 0.8 | 200 | 0.085 | 0.225 | 0.015 | 266,575 |
| cal | spread | 10 | 1 | 200 | 0.085 | 0.3 | 0 | 280,627 |
| cal | spread | 10 | 0 | 200 | 0.035 | 0.01 | 0.01 | 42,795 |
| cal | spread | 20 | 0.8 | 200 | 0.125 | 0.795 | 0.045 | 533,242 |
| cal | spread | 20 | 1 | 200 | 0.09 | 0.925 | 0.015 | 598,161 |
| cal | spread | 20 | 0 | 200 | 0.05 | 0.005 | 0.015 | -14,778 |
| cal | spread | 50 | 0.8 | 200 | 0.19 | 1 | 0.09 | 1,130,016 |
| cal | spread | 50 | 1 | 200 | 0.27 | 1 | 0.115 | 1,422,644 |
| cal | spread | 50 | 0 | 200 | 0.03 | 0.01 | 0.005 | -15,108 |
| cal | one_event | 5 | 0.8 | 200 | 0.06 | 0.015 | 0.015 | 176,851 |
| cal | one_event | 5 | 1 | 200 | 0.045 | 0.01 | 0.015 | 114,928 |
| cal | one_event | 5 | 0 | 200 | 0.045 | 0.01 | 0.01 | -14,872 |
| cal | one_event | 10 | 0.8 | 200 | 0.065 | 0.015 | 0.01 | 205,879 |
| cal | one_event | 10 | 1 | 200 | 0.07 | 0.02 | 0.025 | 259,991 |
| cal | one_event | 10 | 0 | 200 | 0.065 | 0 | 0.015 | 26,001 |
| cal | one_event | 20 | 0.8 | 200 | 0.105 | 0 | 0.015 | 420,597 |
| cal | one_event | 20 | 1 | 200 | 0.095 | 0.005 | 0.025 | 457,887 |
| cal | one_event | 20 | 0 | 200 | 0.025 | 0.01 | 0.015 | -5.19e+03 |
| cal | one_event | 50 | 0.8 | 200 | 0.235 | 0.02 | 0.125 | 1,247,922 |
| cal | one_event | 50 | 1 | 200 | 0.22 | 0.005 | 0.115 | 1,430,423 |
| cal | one_event | 50 | 0 | 200 | 0.025 | 0 | 0 | -115,687 |

## A21. Позитивные контроли: ранг T_e и потолок по исходу



| case | group | h0 | event_id | question | n_bets | wins | stake | T_e | p_exact_como | p_norm_como_var | p_norm_indep_var | ceiling_min_p | e_factor_max | rank_T | n_events_profile |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| iran_strike_2026_02_28 | G | max | 114242 | US strikes Iran by January 31, 2026? | 627 | 202 | 2,618,833 | 484,612 | 0.247 | 0.276 | 1.98e-09 | 0.00574 | 2.43 | 1 | 310 |
| iran_strike_2026_02_28 | G | cal | 114242 | US strikes Iran by January 31, 2026? | 627 | 202 | 2,618,833 | 594,469 | 0.162 | 0.201 | 9.16e-17 | 0.000996 | 2.81 | 1 | 310 |
| maduro_2026_01_03 | G | max | 16180 | Maduro out in 2025? | 111 | 10 | 694,142 | -483 | 0.212 | 0.501 | 0.505 | 0.00612 | 3.93 | 139 | 310 |
| maduro_2026_01_03 | G | cal | 16180 | Maduro out in 2025? | 111 | 10 | 694,142 | 72,060 | 0.079 | 0.183 | 0.000121 | 0.00113 | 12.6 | 5 | 310 |
| zachxbt_2026_02_26 | Gcrypto_any_type | max | 225752 | Will Binance be accused of insider trading? | 73 | 30 | 468,476 | 245,424 | 0.138 | 0.0611 | 2.97e-07 | 0.022 | 2.77 | 1 | 507 |
| zachxbt_2026_02_26 | Gcrypto_any_type | cal | 225752 | Will Binance be accused of insider trading? | 73 | 30 | 468,476 | 246,689 | 0.132 | 0.0582 | 2.17e-07 | 0.0196 | 2.8 | 1 | 507 |

## A21. G-exact: null_M, 1000 повторов



| h0 | p | P(p<=0.01) | P(p<=0.05) | P(p<=0.1) |
|---|---|---|---|---|
| cal | p_como | 0.013 | 0.05 | 0.104 |
| cal | p_hybrid | 0.013 | 0.047 | 0.105 |
| cal | p_cx | 0.003 | 0.023 | 0.039 |
| cal | p_e | 0 | 0.01 | 0.019 |
| max | p_como | 0.006 | 0.045 | 0.092 |
| max | p_hybrid | 0.006 | 0.045 | 0.091 |
| max | p_cx | 0.001 | 0.015 | 0.035 |
| max | p_e | 0.001 | 0.007 | 0.018 |

## A21. Потолок по исходу: топ-10 событий G по T_e (p_max)



| group | h0 | event_id | question | n_bets | wins | stake | T_e | p_exact_como | p_norm_como_var | p_norm_indep_var | ceiling_min_p | e_factor_max | rank_T | n_events_profile |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G | max | 114242 | US strikes Iran by January 31, 2026? | 627 | 202 | 2,618,833 | 484,612 | 0.247 | 0.276 | 1.98e-09 | 0.00574 | 2.43 | 1 | 310 |
| G | max | 102773 | Khamenei out as Supreme Leader of Iran by March 31? | 79 | 51 | 379,734 | 197,798 | 0.174 | 0.0728 | 3.16e-07 | 0.00407 | 2.6 | 2 | 310 |
| G | max | 236840 | US x Iran ceasefire by March 2? | 71 | 26 | 347,538 | 74,261 | 0.243 | 0.237 | 0.000102 | 0.0248 | 3.26 | 3 | 310 |
| G | max | 21903 | Israel military action against Iran before July? | 17 | 17 | 96,903 | 65,865 | 0.22 | 0.0486 | 5.09e-06 | 0.22 | 2.06 | 4 | 310 |
| G | max | 160707 | Russia x Ukraine ceasefire by June 30, 2026? | 5 | 5 | 45,735 | 35,976 | 0.162 | 0.0244 | 0.00834 | 0.162 | 2.84 | 5 | 310 |
| G | max | 162818 | Khamenei out as Supreme Leader of Iran by February 28? | 71 | 18 | 276,315 | 32,776 | 0.215 | 0.316 | 0.0628 | 0.00148 | 3.75 | 6 | 310 |
| G | max | 89411 | Will Trump meet with Zelenskyy by December 28? | 6 | 4 | 54,164 | 27,293 | 0.331 | 0.127 | 0.0317 | 0.0336 | 1.68 | 7 | 310 |
| G | max | 168115 | Israel strikes Iran by February 28, 2026? | 13 | 13 | 35,485 | 26,174 | 0.12 | 0.0134 | 5.64e-09 | 0.12 | 2.41 | 8 | 310 |
| G | max | 22987 | Will Trump pardon Sam Bankman-Fried in 2025? | 13 | 6 | 72,896 | 21,237 | 0.325 | 0.243 | 0.0797 | 0.112 | 2.22 | 9 | 310 |
| G | max | 17522 | Will Russia capture Pokrovsk by December 31? | 12 | 10 | 39,006 | 20,275 | 0.196 | 0.0952 | 0.000606 | 0.163 | 2.23 | 10 | 310 |
