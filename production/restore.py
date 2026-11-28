"""Python 3.11+, pip install pyarrow. python restore.py batch-01.jsonl --cache downloads"""
import argparse,urllib.request,shutil,tempfile
from collections import defaultdict
from common import *
versions=json.loads((ROOT/'sources.json').read_text())
def restore(records,kind,cache,local=False):
    groups=defaultdict(list)
    for r in records:
        loc=r[kind];groups[r['source'],loc['file'],loc.get('rg')].append(r)
    for (source,file,g),rr in groups.items():
        dataset,rev=versions[source][kind]
        url=f'https://huggingface.co/datasets/{dataset}/resolve/{rev}/{file}'
        if g is not None:
            p=cache/rev/Path(file).name
            if local:
                p=ROOT/Path(file).name
                if file.endswith('tool-00000-of-00008.parquet'):p=ROOT.parent/'pilot/s.parquet'
            if not p.exists():
                p.parent.mkdir(parents=True,exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
                    with urllib.request.urlopen(url,timeout=180) as src:shutil.copyfileobj(src,f)
                Path(f.name).replace(p)
            table=pq.ParquetFile(p).read_row_group(g)
        for r in rr:
            loc=r[kind]
            if g is None:
                off,n=loc['offset'],loc['length']
                if local:
                    p=ROOT/('tasks.jsonl' if kind=='task' else ('traj.part2' if off>=1000000000 else 'traj.part'))
                    with p.open('rb') as f:
                        f.seek(off-(1000000000 if p.name=='traj.part2' else 0));b=f.read(n)
                else:
                    req=urllib.request.Request(url,headers={'Range':f'bytes={off}-{off+n-1}'})
                    with urllib.request.urlopen(req,timeout=180) as src:
                        assert src.status==206 and src.headers['Content-Range'].startswith(f'bytes {off}-{off+n-1}/');b=src.read(n)
                assert len(b)==n;x=json.loads(b)
            else:
                x=table.slice(loc['row'],1).to_pylist()[0];b=pack(x)
            h=sha(b)
            if 'sha256' in loc:assert h==loc['sha256']
            assert x.get('instance_id',x.get('extra_info',{}).get('instance_id'))==r['task_id']
            yield r,x,h
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('batch',type=Path);p.add_argument('--cache',type=Path,required=True);p.add_argument('--export',type=Path);args=p.parse_args()
    rr=[json.loads(b) for b in args.batch.read_bytes().splitlines()]
    if args.export:args.export.mkdir(parents=True,exist_ok=True)
    for kind in ['task','trajectory']:
        for r,x,h in restore(rr,kind,args.cache):
            if args.export:(args.export/(r['source']+'-'+r['task_id']+'.'+kind+'.json')).write_bytes(pack(x))
    print(len(rr),'complete task and trajectory pairs verified')
