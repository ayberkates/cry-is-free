# cry is free

**Scope:** Historical competitive Clash Royale analytics, November 4–15, 2026 UTC. Findings describe the supplied, predominantly upper-league ranked subset only; they do not represent all players or the current meta.

An independent, AI-assisted product analytics project exploring Hero and Evolution card forms, competitive balance and meta diversity in Clash Royale.

**Status:** analyzed 95,000 supplied replay records from 19 of 32 shards; 94,534 ranked battles included. [Live dashboard](https://ayberkates.github.io/cry-is-free/) (after deployment).

## Data
[IL_Replay_1115](https://huggingface.co/datasets/A1A2CV3/IL_Replay_1115), frozen November 15, 2026; records span November 4–15 UTC. Source reports 156,160 replays: 155,410 ranked and 750 selected Grand Challenge matches. This release uses 19 supplied replay shards, not a random sample. See `results.json` for the exact filenames, row counts and SHA-256 hashes. The analysis targets ranked only, not the action table. The snapshot is pinned in `analyze.py`. No raw game data or artwork is redistributed. The replay payload identifies RoyaleAPI as its origin. The dataset card specifies `apache-2.0-original-contributions`: Apache 2.0 covers the publisher’s original documentation and licensable compilation work, not an unrestricted grant of rights to third-party game content. Original player IDs, exact match times and source links were removed; detailed upstream collection procedures are not independently verified. This is not affiliated with Supercell or RoyaleAPI.

## Results (19 supplied shards)

- 95,000 records read; 94,534 ranked battles, 466 excluded other-mode records, 19 ranked draws, zero duplicate/missing replay IDs or invalid decks.
- 81.04% of decks contain a `-hero` form; 99.94% contain an `-ev1` form. There are 186 observed card forms; normalized card-form entropy is 0.9232.
- In 7,559 decisive matches with unequal summed deck levels, the higher-level deck won 56.45% (nominal Wilson 95% CI 55.33–57.56%). In 86,956 decisive matches the sums were equal.
- Review Evolution Baby Dragon and Battle Ram as exploratory candidates, not proven imbalances. See [PRODUCT_NOTES.md](PRODUCT_NOTES.md).

## Reproduce

Open `index.html` directly: the release's aggregate data is embedded and no server is required. To recompute using the exact shards listed in `results.json`, download them into a directory outside the repository and run:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python analyze.py --local-dir /path/to/replays --output recomputed.json
```

The shipped release was computed using `analyze_local.py` on Linux, with Python Thrift and libzstd to read the specific flat dictionary-encoded Parquet pages (page checksums verified). This fallback is not a general-purpose Parquet library. The standard PyArrow path above is provided for portability but was not run in the release environment. Raw files are not redistributed. To publish the existing dashboard, choose Settings > Pages > Deploy from a branch > main > /(root). The optional full-source CLI (`python analyze.py`) is separate and not used for the published subset.

## Verification

An independent recount of the 19 supplied shards returned 4,267 higher-level wins out of 7,559 unequal-level decisive matches (56.4493%), 86,956 equal-level decisive matches and 19 draws. The ten unit tests were rerun successfully, and the dashboard embedded JSON was checked for equality with `results.json`. For a standalone recount on a machine with PyArrow installed, run `python verify_levels.py /path/to/replays`. The PyArrow reader itself was not available in the original environment.

The dataset identifies Hero forms with `-hero`; for example `tombstone-hero` is distinct from `tombstone`. Supercell explicitly documents Hero Tombstone in its [June 2026 update](https://supercell.com/en/games/clashroyale/blog/release-notes/june-update-2026/). This is a spot check of the naming convention, not a full independent validation of every form against the game catalog.

## Methods
- Deduplicate by replay ID, require two eight-card decks with distinct card keys and a recognized result; count exclusions. Ranked leagues are analyzed separately and pooled descriptively. Card keys retain exact forms; suffix `-hero` / `-ev1` classifies the observed naming convention (other variants are not silently merged).
- Usage: decks containing an exact form / all valid decks (both sides, including draws). Non-mirror win rate: wins / decisive battles where exactly one side used that form. Wilson 95% intervals are nominal, not adjusted for repeated players or multiple comparisons.
- Shannon entropy: `H = -sum(p*log(p))` with p the share of all card slots; normalize by `log(K)` using the same observed ranked card-form universe K for every league. Effective forms = `exp(H)`. This measures card-form variety, not deck variety or health by itself.
- Level analysis: compare summed displayed deck-card levels on decisive battles with complete positive numeric levels. Report equal and unequal counts and the higher-level side's observed win rate. Ranked level caps can leave little variation. No causal, skill or spending inference.

## Product use
See [PRODUCT_NOTES.md](PRODUCT_NOTES.md). The project identifies candidates for further investigation, not automatic nerfs or buffs. No causal claim about which card is strongest is made.

## Limitations
Top-league biased, short historical snapshot; not all players or today's meta. Player IDs reset per match, so clustering by player and retention are unavailable. Deck synergy, player skill, matchup and selection bias confound associations. Hero or evolution suffixes are schema conventions that need validation against observed forms. Actions are deliberately out of scope in v1. AI assistance was used to implement and document the pipeline; the author should review the code and interpret results before presenting them.
