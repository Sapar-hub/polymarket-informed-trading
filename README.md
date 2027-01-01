# Informed trading on Polymarket

English | [Русский](README.ru.md)

**Question.** Can public trades tell someone who knew the outcome in advance from someone who got lucky?

**Data.** 588 million Polymarket trades, November 2022 – March 2026, 2.5 million wallets ([vgregoire/polymarket-users](https://huggingface.co/datasets/vgregoire/polymarket-users)).

**Method.** If a price of 0.14 is fair, that bet wins 14% of the time. For each wallet we compute how likely it is to win as much or more from the prices alone, and correct for 1.65 million tests (the number of wallets in the main group). Separately, we test new wallets making large bets on unlikely outcomes as a group, and look at purchases made before news.

**Conclusion. We did not find a mass insider signal, but we did not rule one out.**
- We found 332 unusually successful wallets in the main group. This is not evidence of insider trading: about 70% of them look like market makers, and about 20% more bet while a match is in progress.
- The group test finds nothing, although it always detects 50 simulated "insiders" in different events, and detects 20 of them in 72% of runs.
- One successful bet cannot be told apart from luck: an event has only one outcome.

![Power of the group test](reports/figures/group_test_power.png)

**Limitations.**
- **The pre-news test works well in simulation but did not single out the known real cases.** It detects a $20k leak in one event out of ten in 91–98% of simulations. On four known cases (three on Iran, one on Maduro) the main measure, the share of market volume bought by new wallets, showed nothing unusual: p from 0.16 to 0.77. Possible reasons, **which are hypotheses we have not tested:**
  - the simulated leak is simpler than a real one: new wallets buy YES in the last day. Real buyers may have bought earlier, in parts, or from old wallets;
  - high-profile markets have a lot of ordinary buying, which hides the share of new wallets. The simulation mostly describes small markets;
  - new wallets were also active in these markets on other days, so the last day does not stand out;
  - there may have been no leak through new wallets in these cases.
- The group test barely sees single cases or groups of 5–10 informed wallets.
- The data has no fees, transfers between wallets or negRisk conversions.
- The exact news time is known for only 24 of 219 events.
- The project does not claim that any wallet belongs to an insider.

## Quick start

```
./run_sample.sh
```

Requires Linux or macOS and Python 3.14. The command creates its own environment and runs the stage 1 wallet test on a sample. **The sample is synthetic:** 5,201 made-up trades, with no real wallets or trades ([sample/](sample/)). The test finds 5 of 5 planted "informed" wallets and does not find the wallet with one big win, even though that wallet has the largest profit.

## Results by stage

The reports and the decision log are in Russian.

| Stage | Question | Result |
|---|---|---|
| [1. Calibration and wallet tests](reports/stage1_summary.md) | Do some wallets win more often than prices imply? | Yes, but about 70% of them are liquidity and spread, and about 20% are in-play bets |
| [2. Purchases before news](reports/stage2_summary.md) | Do new wallets buy YES before news more than usual? | Passed the nominal threshold, not the strict one. Effect +3.9 pp, 95% CI [−0.9; +8.8]; missed earlier news could explain it |
| [3. Check of the ACDC report](reports/stage3_tables.md) | How many "Orca" wallets would appear by chance? | 614 real ones across all markets, against an average of 756–917 with random outcomes (at entry price) |
| [Closing check](reports/followup_flagged_wallets.md) | Where does the flagged wallets' profit come from? | Mostly turnover within a market: 91% in the main group without negRisk. This is a different set, 440 wallets under a looser rule |

Test plans, mistakes and changes made after seeing the data are recorded in the [decision log](docs/decisions.md). There was no external timestamped registration.

## The Axiom case

On 26 February 2026 Lookonchain [published a list of 12 wallets](https://x.com/lookonchain/status/2027044945572573534) that profited in a market on which company ZachXBT would name. One of them (`8446132089` in the reports, the start of the address's sha256) is used here as a check example. Our test does not single it out: p = 0.207. This says nothing for or against the owner having known the outcome: with three bets in one event, the test cannot show it.

## Structure
- `sample/`, `run_sample.sh` — synthetic sample and quick start
- `src/ingest`, `src/stage1`, `src/stage2`, `src/stage3`, `src/followup` — code
- `reports/` — reports; `reports/tables/` and `reports/figures/` — tables and charts
- `docs/` — decision log and description of the data columns
- `config.yaml` — all stage 1 thresholds

## Full run
Python 3.14, DuckDB, about 30 GB of RAM and 70 GB of disk.

```
python -m venv .venv && .venv/bin/pip install -r requirements.lock
make stage1
make stage3
make followup
```

There are no per-wallet tables here, because addresses are easy to recover from them. Some files mentioned in the reports and the decision log are therefore missing. Event tables hide amounts where there are fewer than three wallets or bets, and notes about the local machine were removed from the log.

The raw data is not in the repository either. Download it to `data/raw/` (paths are in `config.yaml`): `trades/`, `markets.parquet`, `events.parquet` and `user_features.parquet` from vgregoire, and `markets.parquet` from SII-WANGZJ. A full run from scratch on a clean machine has not been tested. Stage 2 and the event analysis also need manually collected files with news times.

## Data
- [vgregoire/polymarket-users](https://huggingface.co/datasets/vgregoire/polymarket-users), CC-BY 4.0. The tables here are derived from it.
- [SII-WANGZJ/Polymarket_data](https://huggingface.co/datasets/SII-WANGZJ/Polymarket_data): outcomes and market metadata.

## Author's contribution and use of AI

- **Author:** the topic and the idea. Took part in validation: checked news times and the labelling of markets and events.
- **AI (Claude Code, Anthropic):** proposed the methods and analysis criteria, and wrote the code, the reports and this README. The author did not review the analysis criteria in detail.
- No independent expert has reviewed the code or the conclusions.

## License

Code and texts are under [MIT](LICENSE). The tables in `reports/tables/` are derived from the vgregoire/polymarket-users dataset (CC-BY 4.0); please credit it as well when you use them.
