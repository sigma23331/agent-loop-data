from restore import *
from concurrent.futures import ThreadPoolExecutor
import sys,time
no=int(sys.argv[1]);rr=[json.loads(l) for l in Path(f'batch-{no:02}.jsonl').read_bytes().splitlines()]
def verify(arg):
    records,kind=arg
    for retry in range(4):
        try:return sum(1 for r,x,h in restore(records,kind,ROOT/'independent-cache'))
        except (TimeoutError,urllib.error.URLError,ConnectionError):
            if retry==3:raise
            time.sleep(2**retry)
d=[r for r in rr if r['source']=='D'];s=[r for r in rr if r['source']=='S']
jobs=[([r],kind) for r in d for kind in ('trajectory','task')]+[(s,kind) for kind in ('trajectory','task')]
with ThreadPoolExecutor(8) as ex:count=sum(ex.map(verify,jobs))
assert count==200
Path(f'online-{no:02}.ok').write_text(str(count))
print(no,count,flush=True)
