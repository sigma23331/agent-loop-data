import json,re
def events(ms):
    calls=[]
    for n,m in enumerate(ms,1):
        if m['role']=='assistant':
            calls=[]
            for c in m.get('tool_calls',[]):
                f=c['function']; a=json.loads(f['arguments']);calls.append((n,f['name'],a))
        elif m['role']=='tool':
            j,name,a=calls.pop(0)
            t=m['content'];t=t if isinstance(t,str) else '\n'.join(x['text'] for x in t)
            t=t.removeprefix('OBSERVATION:').strip().replace('\r','')
            cmd=a.get('command','');line=cmd.strip().splitlines()[0][:220] if cmd.strip() else name
            if name=='str_replace_editor':line=cmd+' '+a.get('path','')
            yield j,n,name,cmd,line,t
def feedback(ms):
    ev=list(events(ms))
    for i,(j,n,name,cmd,line,t) in enumerate(ev):
        if name not in ('bash','execute_bash'):continue
        if not re.search(r'\b(python[23]?|pytest|unittest|tox)\b',line) or re.search(r'\b(cat|grep|head|pip|sed)\s',line):continue
        verdict=re.search(r'(?m)^FAILED [^\n]{1,240}|^AssertionError\b[^\n]{0,220}|^E\s+assert [^\n]{1,200}',t)
        error=re.search(r'(?m)^(?:[\w.]+Error|[\w.]+Exception): [^\n]{1,200}',t) if 'Traceback (most recent call last)' in t else None
        if not (verdict or error):continue
        quote=(verdict or error)[0].strip()
        kind='observed_test_failure_cause_unconfirmed' if verdict else 'runtime_exception_cause_unconfirmed'
        if re.search('No module named|Permission denied|No such file or directory',quote):kind='dependency_path_or_fixture_unconfirmed'
        after=[];again=None
        for jj,nn,na,cc,ll,tt in ev[i+1:]:
            if jj==j:continue
            if len(after)<3:after.append([jj,nn,ll])
            if na!=name or cc.strip()!=cmd.strip():continue
            lines=[s[:200] for s in tt.splitlines() if s.strip()]
            again=[jj,nn,ll,lines[-4:]];break
        return dict(action_msg=j,tool_msg=n,action=line,output=quote,kind=kind,subsequent_actions=after,exact_command_repeat=again,interpretation='同命令复测结果仅按所引输出判断；命令不同的复测及因果未确认')
    return dict(kind='no_confirmed_signal_in_rule',interpretation='规则未识别确切失败；语义性输出、改写脚本及复测未确认')

def annotate(ms,repo,source):
    ev=list(events(ms))
    def highlight(t):
        lines=[s.strip()[:180] for s in t.splitlines() if s.strip()]
        return lines[:3]+(['…']+lines[-3:] if len(lines)>6 else lines[3:])
    probes=[]; chosen=None; diagnostic=None
    for idx,(j,n,name,cmd,line,t) in enumerate(ev):
        if name not in ('bash','execute_bash'):continue
        if not re.search(r'\b(?:python[23]?|pytest|unittest|tox)\b',line) or re.search(r'^(?:cat|grep|head|sed)\s',line):continue
        if 'cat >' in line or 'cat <<' in line:continue
        diagnostic_run=bool(re.search(r'reproduc|verify|pytest|unittest|test_\w+\.py|assert |# [Tt]est',cmd))
        m=re.search(r'(?m)^FAILED [^\n]{1,220}|^AssertionError\b[^\n]{0,220}|^E\s+assert [^\n]{1,190}|^(?:FAIL(?:ED)?[: ]|[✗✘])[^\n]{1,190}',t)
        err=re.search(r'(?m)^(?:[\w.]+Error|[\w.]+Exception): [^\n]{1,200}',t) if 'Traceback (most recent call last)' in t else None
        if m and "Traceback" not in t and m[0].strip().startswith("AssertionError raised"):
            m=None
        if not (m or err):
            if diagnostic is None and re.search('reproduce',line) and t:diagnostic=idx
            continue
        quote=(m or err)[0].strip()
        if not diagnostic_run or re.search('No module named|Permission denied|No such file or directory',quote):
            if len(probes)<3:probes.append([j,n,line,quote])
            continue
        chosen=(idx,quote,'test_verdict' if m else 'exception_in_test_or_reproducer');break
    if not chosen and diagnostic is not None:chosen=(diagnostic,None,'diagnostic_output_no_explicit_verdict')
    if not chosen:return dict(kind='未观察到明确实现测试失败',other_errors=probes,subsequent_actions=[],retests=[])
    idx,quote,kind=chosen;j,n,name,cmd,line,t=ev[idx]
    def anchors(c):
        return {s.strip() for s in c.splitlines() if s.strip().startswith('assert ') and len(s.strip())>=16}
    key=anchors(cmd);after=[];again=[];edits=[]
    for jj,nn,na,cc,ll,tt in ev[idx+1:]:
        if jj==j:continue
        if len(after)<3:after.append([jj,nn,ll])
        if len(edits)<3 and na=='str_replace_editor' and re.match('(?:str_replace|create|insert) ',ll):edits.append([jj,nn,ll])
        match='same_command' if cc.strip()==cmd.strip() and na==name else 'shared_assertion' if key & anchors(cc) and na==name else ''
        if match and len(again)<2:again.append(dict(action_msg=jj,tool_msg=nn,match=match,evidence=highlight(tt),common_assertion=sorted(key&anchors(cc))[:1]))
    return dict(kind=kind,action_msg=j,tool_msg=n,action=line,output=quote or highlight(t),earlier_probe_errors=probes,subsequent_actions=after,subsequent_edits=edits,retests=again)
