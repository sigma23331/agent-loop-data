from restore import *
from feedback import events
import sys
def detail(no):
    rr=[json.loads(l) for l in Path(f'batch-{no:02}.jsonl').read_bytes().splitlines()];out=[]
    for r,x,_ in restore(rr,'trajectory',ROOT,True):
        fb=r['feedback'];ms=x['messages'];ms=json.loads(ms) if isinstance(ms,str) else ms
        n=fb.get('tool_msg');entry={'task_id':r['task_id'],'source':r['source'],'tool_msg':n}
        if fb.get('method')=='pilot_review':entry['basis']=fb['kind'];out.append(entry);continue
        if not n:entry['basis']='未观察到可定位的实现失败';out.append(entry);continue
        ev=list(events(ms));j,_,name,c,line,t=next(y for y in ev if y[1]==n)
        frames=re.findall(r'File "([^"]+)", line (\d+)(?:, in ([^\n]+))?',t)
        entry['traceback_tail']=frames[-3:]
        where='';at=''
        if frames:
            where,ln,_=frames[-1]
            if where in ['<stdin>','<string>']:
                # Inline snippets commonly begin on the next physical line; preserve a window, not an inferred exact line.
                code=c.splitlines();a=int(ln)
                at='\n'.join(s.strip()[:180] for s in code[max(0,a-2):a+2])
            entry['last_frame_origin']=('script_or_test' if where.startswith('<') or re.search(r'/(?:tests?/|(?:test_|reproduc|verify)[^/]*\.py$)',where) else 'project' if where.startswith(('/workspace/','/testbed/')) else 'environment_or_dependency')
            entry['basis']='回溯末帧位置，未判定根因'
        elif fb['kind']=='diagnostic_output_no_explicit_verdict':entry['basis']='复现脚本打印值，未证实实现失败'
        else:entry['basis']='工具输出含测试判据，需核对自测预期'
        # Preserve only executable assertion lines, and omit comments or prose from the action.
        entry['nearby_assertions']=[s for s in at.splitlines() if s.startswith('assert ')][:2]
        entry['retest_results']=[]
        for a in fb['retests']:
            target=next(y[-1] for y in ev if y[1]==a['tool_msg'])
            explicit=re.findall(r'(?m)^.*(?:\b\d+ passed\b|\b\d+ failed\b|\[Command finished with exit code \d+\]|^OK$|^All tests passed!?$).*$',target)
            entry['retest_results'].append(dict(tool_msg=a['tool_msg'],same_command=a['match']=='same_command',summary_lines=[s.strip()[:180] for s in explicit[-3:]],same_error_text_present=isinstance(fb['output'],str) and fb['output'] in target))
        out.append(entry)
    Path(f'batch-{no:02}-evidence.jsonl').write_bytes(b''.join(pack(r)+b'\n' for r in out))
if __name__=='__main__':detail(int(sys.argv[1]))
