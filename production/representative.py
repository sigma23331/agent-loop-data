from pathlib import Path
import json,tarfile,io
task='keis_base58_pr63'
for b in open('tasks.jsonl','rb'):
    x=json.loads(b)
    if x['instance_id']==task:break
r=json.loads(Path('../pilot/d.raw').read_bytes().splitlines()[4]); files={}
for m in r['messages']:
    for c in m.get('tool_calls',[]):
        f=c['function'];a=json.loads(f['arguments'])
        if f['name']!='str_replace_editor' or not a['path'].startswith('/workspace/base58/base58/'):continue
        name=a['path'].removeprefix('/workspace/base58/')
        if a['command']=='create': files[name]=a['file_text']
        if a['command']=='str_replace':
            assert files[name].count(a['old_str'])==1
            files[name]=files[name].replace(a['old_str'],a['new_str'])
files['test.patch']=x['test_patch']
with tarfile.open('base58-replay.tar','w') as t:
    for n,v in files.items():
        raw=v.encode();i=tarfile.TarInfo(n);i.size=len(raw);t.addfile(i,io.BytesIO(raw))
