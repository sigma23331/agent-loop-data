import hashlib,json,re
from pathlib import Path
import pyarrow.parquet as pq
ROOT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def norm(s):return re.sub('[^a-z0-9]','',s.lower())
def forbidden(*names):
    exclusions={norm(v.strip().split('/')[-1]) for v in re.split(r'[,\n]',(ROOT/'exclusions.txt').read_text()) if v.strip()}
    for name in names:
        if not name:continue
        k=norm(name.split('/')[-1])
        if k in exclusions or any(z in k for z in ['cs61','61810','xv6','pydantic','sphinx','ansible','fastapi','voluptuous','unidecode','requests','sympy','flipt','seaborn','tinydb','markdownify','frontmatter','sqlparse','pathspec','sortedcontainers','slugify','qutebrowser','openlibrary','metaflow','deepdiff','scicode','swemarathon','tenacity','fuzzywuzzy']):return True
    return False
def safe(repo,title):
    return not re.search(r'exploit|payload injection|privilege escalation|pentest|malware|shellcode|antivirus|vulnerabilit|authentication bypass|weapons?|firearm|missile|pathogen|virolog|plasmid|genom|biopython|nucleotid|bioweapon|dnasynth|sqli|cross.site scripting|brute.force|credential theft|xxe|ransomware|cryptograph|pyopenssl|oauthlib|paramiko|\bCVE-\d',repo+' '+title,re.I)
