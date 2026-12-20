import sys,glob,json,time,hashlib,collections
from analyze import analyze
from decode import rows,metadata
import argparse
parser=argparse.ArgumentParser();parser.add_argument('directory');parser.add_argument('--output',default='results.json');args=parser.parse_args()
paths=sorted(glob.glob(args.directory+'/part-*.parquet')); manifest=[]; dec=json.JSONDecoder(); modes=collections.Counter()
def stream():
 for p in paths:
  n=0;t=time.monotonic()
  for r in rows(p):
   n+=1; modes[str(r['game_mode'])]+=1
   raw=r['payload_json']; idx=raw.index('"battle"')+8; idx=raw.index(':',idx)+1
   while raw[idx].isspace():idx+=1
   b,_=dec.raw_decode(raw,idx);assert b['result']==r['result'];r['payload_json']=json.dumps({'battle':b});yield r
  assert n==metadata(p)[3];manifest.append({'file':p.rsplit('/',1)[-1],'rows':n,'sha256':hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()});print(p,n,round(time.monotonic()-t,1),flush=True)
out=analyze(stream());out['input_shards']=manifest;out['coverage_note']='19 user-supplied replay shards; not a random or complete sample.';out['modes']=dict(modes);out['analysis_period']='November 2026';open(args.output,'w').write(json.dumps(out,indent=2));print(out['quality']);print([(k,v['battles'],v['form_presence'],v['normalized_entropy'],v['levels']) for k,v in out['groups'].items()]);
