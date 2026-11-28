from restore import *
import sys
def patch_paths(p):return set(re.findall(r'^diff --git a/.*? b/([^\n\r]+)',p or '',re.M))
def inspect_patch(x):
    ms=json.loads(x['messages']); paths=set();diffs=[]
    for n,m in enumerate(ms,1):
        for c in m.get('tool_calls',[]):
            f=c['function'];a=json.loads(f['arguments'])
            if f['name']=='str_replace_editor' and a.get('command') in ('create','str_replace','insert'):
                paths.add(a.get('path','').removeprefix('/testbed/'))
        if m['role']=='tool':
            t=m['content'][0]['text'].replace('\r\n','\n')
            for d in re.findall(r'<diff>\s*\n(diff --git .*?)\n</diff>',t,re.S):diffs.append((n,d))
    pp=patch_paths(x['patch']);seen=paths|set().union(*(patch_paths(d) for _,d in diffs))
    return {'patch_column_paths':sorted(pp),'observed_patch_path_overlap':sorted(seen&pp),'submit_preview_msgs':[n for n,_ in diffs],'status':'path_overlap_only' if seen&pp else 'no_path_match_do_not_apply'},diffs
if __name__=='__main__':
    no=int(sys.argv[1]);rows=[json.loads(l) for l in Path(f'batch-{no:02}.jsonl').read_bytes().splitlines()]
    audits=[]
    for r,x,h in restore([r for r in rows if r['source']=='S'],'trajectory',ROOT,True):
        audit,diffs=inspect_patch(x);audits.append(dict(task_id=r['task_id'],**audit))
        if r['task_id']=='google__textfsm.c31b6007.func_pm_ctrl_shuffle__hjtsbxdc':
            Path('textfsm-replay/observed.patch').write_text(diffs[-1][1]+'\n')
    Path(f'batch-{no:02}-patch-audit.jsonl').write_bytes(b''.join(pack(r)+b'\n' for r in audits))
