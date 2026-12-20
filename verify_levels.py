"""Independent recount of deck-level advantage from the supplied Parquet shards.
Run: python verify_levels.py /path/to/replays
Requires the project dependencies (PyArrow). No use of results.json.
"""
import sys
import json
from pathlib import Path
from collections import Counter
from analyze import parquet_rows

def recount(records):
    counts = Counter()
    seen = set()
    for row in records:
        tag = row['replay_tag']
        if not tag or tag in seen:
            continue
        seen.add(tag)
        if row['game_mode'] != 'Ranked' or not row['ranked_league']:
            continue
        battle = json.loads(row['payload_json'])['battle']
        decks = [battle[side]['players'][0]['deck'] for side in ('team', 'opponent')]
        if any(len(deck) != 8 or len({card['card_key'] for card in deck}) != 8 for deck in decks):
            continue
        outcome = row['result']
        if outcome not in ('victory', 'defeat', 'draw'):
            continue
        counts['ranked'] += 1
        if outcome == 'draw':
            counts['draws'] += 1
            continue
        levels = [[card.get('level') for card in deck] for deck in decks]
        if not all(isinstance(level, (int, float)) and level > 0 for deck in levels for level in deck):
            counts['missing_levels'] += 1
            continue
        team, opponent = map(sum, levels)
        if team == opponent:
            counts['equal'] += 1
        else:
            counts['unequal'] += 1
            if (team > opponent and outcome == 'victory') or (opponent > team and outcome == 'defeat'):
                counts['higher_wins'] += 1
    return counts

if __name__ == '__main__':
    files = sorted(Path(sys.argv[1]).glob('part-*.parquet'))
    if not files:
        raise SystemExit('No Parquet shards found')
    counts = recount(parquet_rows(files))
    print(dict(counts))
    if counts['unequal']:
        print(f"Higher-level deck win rate: {100 * counts['higher_wins'] / counts['unequal']:.2f}%")
