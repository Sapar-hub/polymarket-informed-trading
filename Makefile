PY := .venv/bin/python
STAGE1 := src/stage1

.PHONY: stage1 step01 step02a step02b step02 step03 step04 step04c step05 step05b step05c step05d step05e step05j step05k step06 gamma_game_start stage3 followup
step02a: ; $(PY) $(STAGE1)/step_02a_wallet_market_agg.py
stage1: step01 step02a step02 step02b step03 step04 step04c step05 step05b step05c gamma_game_start step05d step05e step05j step05k step06
step01: ; $(PY) $(STAGE1)/step_01_column_map.py
step02: ; $(PY) $(STAGE1)/step_02_universe.py
step03: ; $(PY) $(STAGE1)/step_03_positions.py
step04: ; $(PY) $(STAGE1)/step_04_calibration.py
step04c: ; $(PY) $(STAGE1)/step_04c_event_robustness.py
step05: ; cd $(STAGE1) && for m in null validate power real; do ../../$(PY) step_05_tests.py $$m || exit 1; done
step05b: ; $(PY) $(STAGE1)/step_05b_dedup_check.py
step06: ; cd $(STAGE1) && ../../$(PY) step_06_report.py
step02b: ; cd $(STAGE1) && ../../$(PY) step_02b_entry_roles.py
step05c: ; cd $(STAGE1) && ../../$(PY) step_05c_findings_tables.py
gamma_game_start: ; $(PY) src/ingest/fetch_gamma_game_start.py
step05d: ; cd $(STAGE1) && ../../$(PY) step_05d_decomposition.py && ../../$(PY) step_05f_cshort_timing.py && ../../$(PY) step_05g_class_c_review.py && ../../$(PY) step_05i_class_profiles.py && ../../$(PY) step_05h_positive_control.py
step05e: ; cd $(STAGE1) && ../../$(PY) aux/group_null_5000.py && for m in null real power; do ../../$(PY) step_05e_group_test.py $$m first_event || exit 1; done && ORCA_N=5,10,20 ORCA_SUF=_small ../../$(PY) step_05e_group_test.py power first_event && for m in null real power; do ../../$(PY) step_05e_group_test.py $$m minq || exit 1; done
step05j: ; cd $(STAGE1) && export PYTHONPATH=. && ../../$(PY) step_02c_universe_v3.py && STAGE1_MARKETS=markets_all_v3add.parquet STAGE1_POS_SUFFIX=_v3add ../../$(PY) step_03_positions.py A && STAGE1_ROLES_SRC=$(CURDIR)/data/interim/stage1/markets_all_v3add.parquet STAGE1_ROLES_SUFFIX=_v3add ../../$(PY) step_02b_entry_roles.py && ../../$(PY) aux/apply_pcal.py positions_A_v3add && ../../$(PY) aux/event_time_proxy.py && ../../$(PY) step_05h_positive_control.py && ../../$(PY) step_05j_group_test_v3.py real && ../../$(PY) step_05j_group_test_v3.py null && for m in real null power; do UNIV=v3 ../../$(PY) step_05j_group_test_v3.py $$m || exit 1; done && UNIV=v3 ../../$(PY) step_05h_positive_control.py
step05k: ; cd $(STAGE1) && export PYTHONPATH=. UNIV=v3 && for m in real null power; do ../../$(PY) step_05k_group_exact.py $$m || exit 1; done
step05l: ; cd $(STAGE1) && ../../$(PY) step_05l_pcx_wallets.py
stage2_events: ; $(PY) src/stage2/step_01_events.py bars && $(PY) src/stage2/step_01_events.py lists
stage2_jump: ; $(PY) src/stage2/step_01b_jump.py && $(PY) src/stage2/step_01c_anchor_check.py
stage2_news: ; $(PY) src/stage2/step_01d_news_fetch.py gkg && $(PY) src/stage2/step_01d_news_fetch.py men && $(PY) src/stage2/step_01g_news_table.py
stage2_flows: ; $(PY) src/stage2/step_02a_flows.py && $(PY) src/stage2/step_02b_windows.py
stage2_checks: ; $(PY) src/stage2/step_03_exchange.py && $(PY) src/stage2/step_04_power.py && $(PY) src/stage2/step_05_casecontrol.py
stage2_open: ; $(PY) src/stage2/step_06_gate.py && $(PY) src/stage2/step_07_open.py && $(PY) src/stage2/step_08_after.py
stage3: ; mkdir -p data/interim/stage3
	for s in step_01_longshots step_01b_history step_05_fills; do pids=; for k in 0 1 2; do STAGE1_MEM=5GB STAGE1_THREADS=2 $(PY) src/stage3/$$s.py $$k 3 & pids="$$pids $$!"; done; for p in $$pids; do wait $$p || exit 1; done; done
	for s in step_01c_wallets step_02_reproduce step_03_null step_04_military step_06_units step_07_null_unit step_08_report; do $(PY) src/stage3/$$s.py || exit 1; done
FU := $(PY) src/followup/flagged_positions.py
followup: ; for i in 1 2 3 4; do $(FU) fills $$i || exit 1; done && $(FU) skew && $(FU) examples && $(FU) positions && $(PY) src/followup/control_test.py
