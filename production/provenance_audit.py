from restore import *
from feedback import annotate
import sys
def audit(no):
    rr=[json.loads(b) for b in Path(f'batch-{no:02}.jsonl').read_bytes().splitlines()]
    prompts={};report=[]
    def normtext(s):return ' '.join(s.split()).casefold()
    for r,x,h in restore(rr,'task',ROOT,True):
        prompts[r['task_id']]=normtext(x['document'] if r['source']=='D' else x['problem_statement'])
    for r,x,h in restore(rr,'trajectory',ROOT,True):
        k=r['source'];ms=x['messages'] if k=='D' else json.loads(x['messages'])
        u=next(m['content'] for m in ms if m['role']=='user');u=normtext(u if isinstance(u,str) else ' '.join(t['text'] for t in u))
        target=prompts[r['task_id']];entry={'task_id':r['task_id'],'entire_task_text_present':bool(target) and target in u}
        mismatch=0;pairs=0;pending=[]
        for pos,m in enumerate(ms):
            if m['role']=='tool':
                if not pending:mismatch+=1;continue
                c=pending.pop(0);pairs+=1
                if k=='S' and m['tool_call_ids']!=[c['id']]:mismatch+=1
            else:
                mismatch+=len(pending);pending=[]
                if m['role']=='assistant':pending=list(m.get('tool_calls',[]))
        if pending and not(k=='S' and len(pending)==1 and pending[0]['function']['name']=='submit'):mismatch+=len(pending)
        entry.update(matched_returns=pairs,unmatched_or_bad_ids=mismatch)
        if no<5 and r['feedback'].get('output')=='AssertionError raised:':
            entry['corrected_feedback']=annotate(ms,r['repo'],k)
        report.append(entry)
    Path(f'batch-{no:02}-provenance.jsonl').write_bytes(b''.join(pack(e)+b'\n' for e in report))
    print(no,sum(e['entire_task_text_present'] for e in report),sum(e['unmatched_or_bad_ids'] for e in report))
if __name__=='__main__':audit(int(sys.argv[1]))
