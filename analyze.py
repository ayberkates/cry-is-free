"""Compute descriptive card-form statistics from the IL_Replay_1115 dataset."""
import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

REPO = 'A1A2CV3/IL_Replay_1115'
REVISION = '90273c9116825a50c9f4bea0b643368cb77bff56'


def wilson(wins, n):
    if not n:
        return [None, None]
    p, z = wins / n, 1.95996398454
    d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return [max(0,c-h), min(1,c+h)]


def form(key):
    if key.endswith('-hero'): return 'Hero'
    if key.endswith('-ev1'): return 'Evolution'
    return 'Other'


def parse(row):
    p = json.loads(row['payload_json'])
    b = p['battle']
    decks = []
    for side in ('team','opponent'):
        players = b[side]['players']
        if len(players) != 1: raise ValueError('Not 1v1')
        deck = players[0]['deck']
        cards = [c['card_key'] for c in deck]
        if len(cards) != 8 or len(set(cards)) != 8 or not all(isinstance(c,str) and c for c in cards):
            raise ValueError('Invalid deck')
        decks.append((cards, [c.get('level') for c in deck]))
    result = row['result']
    if result not in ('victory','defeat','draw'): raise ValueError('Unknown result')
    return decks, result


def analyze(rows):
    groups = defaultdict(lambda: {'battles':0,'draws':0,'picks':Counter(),'wins':Counter(),'nonmirror':Counter(),'levels':Counter(),'forms':Counter(),'level_skipped':0})
    seen, quality = set(), Counter()
    for row in rows:
        quality['read'] += 1
        tag = row.get('replay_tag')
        if not tag or tag in seen:
            quality['missing_or_duplicate_id'] += 1; continue
        seen.add(tag)
        try: decks, result = parse(row)
        except (KeyError, TypeError, ValueError, IndexError):
            quality['invalid'] += 1; continue
        mode = row.get('game_mode')
        if mode != 'Ranked' or not row.get('ranked_league'):
            quality['excluded_mode'] += 1; continue
        quality['included'] += 1
        for label in ('All ranked', row['ranked_league']):
            g = groups[label]; g['battles'] += 1
            a,b = (set(x[0]) for x in decks)
            g['picks'].update(a); g['picks'].update(b)
            for cards,_ in decks:
                for f in ('Hero','Evolution'):
                    if any(form(c)==f for c in cards): g['forms'][f] += 1
            if result == 'draw': g['draws'] += 1; continue
            winner,loser = (a,b) if result=='victory' else (b,a)
            g['wins'].update(winner-loser); g['nonmirror'].update(a^b)
            la,lb = decks[0][1],decks[1][1]
            if all(isinstance(x,(int,float)) and x>0 for x in la+lb):
                delta = sum(la)-sum(lb)
                g['levels']['equal' if delta==0 else 'unequal'] += 1
                if delta: g['levels']['higher_wins'] += int((delta>0)==(result=='victory'))
            else: g['level_skipped'] += 1
    universe = set(groups.get('All ranked',{}).get('picks',{}))
    out = {}
    for name,g in groups.items():
        picks=g['picks']; total=sum(picks.values()); n=g['battles']
        h=-sum((x/total)*math.log(x/total) for x in picks.values()) if total else 0
        cards=[]
        for key,count in picks.most_common():
            m=g['nonmirror'][key]; w=g['wins'][key]
            cards.append({'key':key,'form':form(key),'usage':count/(2*n),'picks':count,'nonmirror':m,'wins':w,'win_rate':w/m if m else None,'ci':wilson(w,m)})
        levels=g['levels']; unequal=levels['unequal']; hw=levels['higher_wins']
        out[name]={'battles':n,'draws':g['draws'],'entropy':h,'normalized_entropy':h/math.log(len(universe)) if len(universe)>1 else None,'effective_forms':math.exp(h),'form_presence':{f:g['forms'][f]/(2*n) for f in ('Hero','Evolution')},'levels':{'equal':levels['equal'],'unequal':unequal,'higher_wins':hw,'higher_win_rate':hw/unequal if unequal else None,'ci':wilson(hw,unequal),'missing':g['level_skipped']},'cards':cards}
    return {'status':'computed','source':REPO,'revision':REVISION,'quality':dict(quality),'reference_forms':len(universe),'groups':out}


def parquet_rows(files):
    import pyarrow.parquet as pq
    cols=['replay_tag','game_mode','ranked_league','result','payload_json']
    for f in files:
        for batch in pq.ParquetFile(f).iter_batches(batch_size=512,columns=cols):
            yield from batch.to_pylist()

def source_rows():
    from huggingface_hub import snapshot_download
    import pyarrow.parquet as pq
    root=Path(snapshot_download(REPO,repo_type='dataset',revision=REVISION,allow_patterns=['replays/*.parquet']))
    files=sorted(root.glob('replays/*.parquet'))
    if not files: raise RuntimeError('No replay shards downloaded')
    cols=['replay_tag','game_mode','ranked_league','result','payload_json']
    for f in files:
        for batch in pq.ParquetFile(f).iter_batches(batch_size=512,columns=cols):
            yield from batch.to_pylist()


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--output',default='results.json'); parser.add_argument('--input-jsonl',help='Local test/export; not published as source results'); parser.add_argument('--local-dir',help='Directory containing the exact local replay shards'); args=parser.parse_args()
    if args.local_dir:
        import hashlib
        import pyarrow.parquet as pq
        files=sorted(Path(args.local_dir).glob('part-*.parquet'))
        if not files: raise RuntimeError('No local replay shards')
        out=analyze(parquet_rows(files))
        out['input_shards']=[{'file':f.name,'rows':pq.ParquetFile(f).metadata.num_rows,'sha256':hashlib.file_digest(f.open('rb'),'sha256').hexdigest()} for f in files]
        out['coverage_note']='User-supplied replay shards; not necessarily a random or complete sample.'
        out['analysis_period']='November 2026'
    elif args.input_jsonl:
        with open(args.input_jsonl) as f: out=analyze(json.loads(l) for l in f if l.strip())
        out['status']='local_input'; out['source']='user-supplied JSONL'
    else:
        out=analyze(source_rows())
        if out['quality'].get('read')!=156160 or out['quality'].get('included',0)<150000:
            raise RuntimeError(f'Unexpected source coverage: {out["quality"]}')
    Path(args.output).write_text(json.dumps(out,indent=2),encoding='utf-8')
    print(out['quality'])

if __name__=='__main__': main()
