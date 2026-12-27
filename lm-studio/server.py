#!/usr/bin/env python3
"""Reel Studio: a local tool server (MCP over stdio) that lets an offline model research, write, render and save reels.
Standard library only. Nothing here posts, schedules or uploads. Internet is used only by search_facts/read_source for new sources."""
import csv,datetime,difflib,gzip,html,io,json,os,re,subprocess,sys,time,urllib.parse
from pathlib import Path
ROOT=Path(__file__).resolve().parent;KIT=ROOT/'kit';LIBR=ROOT/'library';WORK=ROOT/'work';OUT=ROOT/'My Reels';MADE=ROOT/'made.json'
for d in(LIBR,WORK,OUT):d.mkdir(exist_ok=True)
RULES=json.load(open(ROOT/'rules.json'))
art=(KIT/'scenes.js').read_text()
LOOKS=re.findall(r'^ (\w+):\{bgs',art,re.M);OBJECTS=re.findall(r'^ (\w+):(?:t=>|\(\)=>)',art[art.index('const OB={'):art.index('Object.assign(OB')],re.M)+['exclamation']
SCENES={'spotlight':'one big object on turning rays','closeup':'one object, very large','landscape':'object on hills under the sun','night':'object under moon and stars','sea':'object floating on waves (ship by default)','storm':'object in rain and lightning','fire':'object above flames','room':'object on a table by a window','row':'three objects one after another: object, object2, object3','split':'two halves: object against object2','crossed_out':'object gets a red X (for "no" or "wrong")','stamped':'object with a stamped word: needs text','big_text':'one or two huge words: needs text','number':'a big number or year counts up: needs text such as 1797','falling':'object tumbles down','crowd':'twenty of object, one is object2','page':'a letter or page with a short line written on it: needs text','mystery':'object inside a spinning swirl','bookshelf':'object in front of bookshelves','path':'footprints leading to object'}
MOODS=['noir','epic','flirty','deep','parlour','arcade','wonder'];VOICES=['bm_george','am_fenrir','bf_emma','am_puck','bf_isabella','bm_lewis','af_heart','am_michael']
CAPS={'papercut':'pop','mosaic':'pop','comic':'tape','shadowplay':'serif','woodblock':'tape','chalkboard':'type','blueprint':'type','noir':'block','stainedglass':'serif','neon':'pop','oldmap':'serif','artdeco':'block'}
STYLE={'pop':dict(ink='#ffffff',key='#ffc94d',edge='#14101c'),'tape':dict(ink='#fff7e6',key='#ffd34d',edge='#17121c'),'serif':dict(ink='#fff1cf',key='#ffc65a',edge='#1c0a04'),'type':dict(ink='#f4f4ee',key='#ffd76a',edge='#0d141c'),'block':dict(ink='#f6ecd6',key='#ffb84a',edge='#0c0c12')}
FX_S={'sea':'splash','storm':'rumble','fire':'fire','crossed_out':'hit','stamped':'hit','big_text':'hit','number':'tick','falling':'down','page':'pen','mystery':'sting','path':'tick','split':'rip','night':'wind'}
FX_O={'bell':'ding','clock':'clock','pocket_watch':'clock','heart':'heart','broken_heart':'glass','letter':'paper','torn_letter':'paper','book':'paper','open_book':'paper','map':'paper','newspaper':'paper','lightning':'rumble','coin':'chime','crown':'chime','star':'chime','quill':'pen','sword':'hit','dagger':'stab','ghost':'wind','gavel':'hit','train':'rumble','mirror':'glass','poison':'glass'}
load=lambda p,d:json.load(open(p)) if Path(p).exists() else d
def save(p,o):q=Path(str(p)+'.tmp');q.write_text(json.dumps(o,indent=1,ensure_ascii=False));q.replace(p)
norm=lambda s:' '.join(re.findall(r'[a-z0-9]+',s.lower().replace('’',"'").replace("'",'')))
class Bad(Exception):pass
# ---------- research
def get(url,timeout=20,raw=False):
    # macOS curl uses the system's trusted certificates, which are kept up to date
    r=subprocess.run(['/usr/bin/curl','-sfL','--proto','=https','--proto-redir','=https','-m',str(timeout),'-A','reel-studio-offline/1.0','--',url],capture_output=True)
    if r.returncode:raise Bad(f'No internet, or the site did not answer (curl {r.returncode}). Use a source already saved on this Mac: {saved()}')
    return r.stdout if raw else r.stdout.decode('utf-8','replace')
def saved():return ', '.join(sorted(('book:' if p.stem.isdigit() else 'wiki:')+(p.stem if p.stem.isdigit() else p.stem[5:].replace('_',' ')) for p in LIBR.glob('*.txt'))) or 'none yet'
def catalog():
    p=LIBR/'pg_catalog.csv'
    if not p.exists():
        p.write_bytes(gzip.decompress(get('https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv.gz',50,True)))
    return csv.DictReader(io.StringIO(p.read_text()))
def books(q,n=6):
    w=norm(q).split();hit=[]
    for r in catalog():
        if r['Type']!='Text' or r['Language']!='en':continue
        t=norm(r['Title']+' '+r['Authors']);k=sum(1 for z in w if z in t.split())
        if k and k>=len(w)*.6:hit.append((k-len(t)/400,r))
    hit.sort(key=lambda z:-z[0]);return [r for _,r in hit[:n]]
def search_facts(query):
    out=[]
    try:
        d=json.loads(get('https://en.wikipedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',list='search',srsearch=query,format='json',srlimit=5))))
        out.append('WIKIPEDIA (facts about books and authors)');out+=[f"- source_id \"wiki:{h['title']}\": {html.unescape(re.sub('<[^>]+>','',h['snippet']))}" for h in d['query']['search']]
    except Bad as e:out.append(str(e))
    try:
        b=books(query)
        if b:out.append('FREE CLASSIC BOOKS (read the real text)');out+=[f"- source_id \"book:{r['Text#']}\": {r['Title'].splitlines()[0]} by {r['Authors']}" for r in b]
    except Bad as e:out.append('Book search is offline.')
    return '\n'.join(out)+'\nNext: call read_source with one source_id and a few words to find.'
def source(sid):
    m=re.match(r'\s*(book|wiki|saved)\s*:\s*(.+?)\s*$',sid or '')
    if not m:raise Bad('source_id must look like "book:1522" or "wiki:Jane Austen". Copy it from search_facts.')
    kind,k=m[1],m[2]
    if kind=='saved':   # a page the user copied into library/saved_NAME.txt, such as official statistics
        p=LIBR/('saved_'+re.sub(r'[^\w -]','',k).strip().replace(' ','_')+'.txt')
        if not p.exists():raise Bad(f'Nothing is saved as "{k}". Saved pages: '+(', '.join(q.stem[6:] for q in LIBR.glob('saved_*.txt')) or 'none')+'.')
        return p.read_text()
    if kind=='book':
        if not k.isdigit():raise Bad('A book source_id is a number, such as book:1522.')
        p=LIBR/f'{k}.txt'
        if not p.exists():p.write_text(get(f'https://www.gutenberg.org/cache/epub/{k}/pg{k}.txt',60))
    else:
        p=LIBR/('wiki_'+re.sub(r'[^\w() -]','',k).strip().replace(' ','_')+'.txt')
        if not p.exists():
            d=json.loads(get('https://en.wikipedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',prop='extracts',explaintext=1,redirects=1,titles=k,format='json'))));t=next(iter(d['query']['pages'].values())).get('extract','')
            if not t:raise Bad(f'No Wikipedia page called "{k}". Copy the title exactly from search_facts.')
            p.write_text(t)
    return re.sub(r'\s+',' ',p.read_text())
def read_source(source_id,find=''):
    t=source(source_id);w=[z for z in norm(find).split() if len(z)>2]
    if not w:return t[:2500]
    S=re.split(r'(?<=[.!?])["”’)]*\s+',t);N=[set(norm(z).split()) for z in S];sc=[]
    for i in range(len(S)):
        near=set().union(*N[max(0,i-1):i+2]);sc.append((sum(z in near for z in w)+.5*sum(z in N[i] for z in w),i))
    sc.sort(key=lambda z:(-z[0],z[1]));used=set();out=[]
    for k,i in sc:
        if k<=0 or len(out)>=4:break
        if any(abs(i-u)<4 for u in used):continue
        used.add(i);out.append('... '+' '.join(S[max(0,i-2):i+4])[:900]+' ...')
    return ('\n\n'.join(out) if out else 'Those words are not in this source. Try other words or another source.')+'\n\nCopy one full sentence exactly as printed when you give it as proof.'
# ---------- writing rules
def year(m):
    y=int(m[0]);O='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split();Ts='x x twenty thirty forty fifty sixty seventy eighty ninety'.split();z=lambda n:O[n] if n<20 else Ts[n//10]+(' '+O[n%10] if n%10 else '');a,b=divmod(y,100)
    return z(a)+' '+('hundred' if b==0 else 'oh '+O[b] if b<10 else z(b))
def captions(say,hi):
    out=[]
    for part in re.split(r'(?<=[.,!?;:…])\s+',say.strip()):
        w=part.split();cur=[]
        for i,z in enumerate(w):
            if cur and (len(cur)>=4 or len(' '.join(cur+[z]))>20) and not(i==len(w)-1 and len(z)<6 and len(' '.join(cur+[z]))<=25):out.append(cur);cur=[]
            cur.append(z)
        if cur:out.append(cur)
    m=[]
    for c in out:
        if m and (len(' '.join(c))<6 or len(' '.join(m[-1]))<5) and len(' '.join(m[-1]+c))<=31:m[-1]+=c
        else:m.append(c)
    H=set(norm(hi or '').split());res=[]
    for c in m:
        k=[bool(H) and norm(z) in H for z in c]
        if not any(k):
            j=max(range(len(c)),key=lambda q:len(c[q]));k[j]=len(c[j])>=5 and not H
        s='';i=0
        while i<len(c):
            if k[i]:
                j=i
                while j<len(c) and k[j]:j+=1
                s+='*'+' '.join(c[i:j])+'* ';i=j
            else:s+=c[i]+' ';i+=1
        res.append(s.strip())
    return '|'.join(res)
def aslist(v):
    if isinstance(v,str):
        try:v=json.loads(v)
        except Exception:raise Bad('This must be a list, not text.')
    return v if isinstance(v,list) else [v]
def recent(k,n=6):return [m.get(k) for m in load(MADE,[])[-n:]]
def rotate(opts,k,n):
    r=[z for z in recent(k,n)];free=[o for o in opts if o not in r];return (free or opts)[len(load(MADE,[]))%len(free or opts)]
def allobj():return OBJECTS+list(load(ROOT/'my_objects.json',{}))
NUMW='two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million'.split()
COMMON=set("i i'm i'd a the and but or so yet then now not no never nope wrong right oops what who why how when where which he she it they we you his her its their this that these those there here in on at by for from to of with as if is was are were did does do has had have can could would will still even only just one two three real true actually because after before every nobody everyone someone imagine guess think meet instead twist plot".split())
MONTH='january february march april may june july august september october november december monday tuesday wednesday thursday friday saturday sunday'.split()
def claims(t):
    """numbers and names in a line: the things a small model most often gets wrong"""
    t=t.replace('’',"'");num=set(re.findall(r'\d[\d,]*',t));num={n.replace(',','').strip() for n in num};w=set(re.findall(r'[a-z]+',t.lower()));num|={z for z in NUMW if z in w}
    names={re.sub(r"'s?$",'',z) for z in re.findall(r"\b[A-Z][A-Za-z']+",t)};names={z.lower() for z in names if z.lower() not in COMMON};return num,names
_U='one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split();_T='twenty thirty forty fifty sixty seventy eighty ninety'.split()
_u='(?:'+'|'.join(sorted(_U,key=len,reverse=True))+')';_t='(?:'+'|'.join(_T)+')';_z=rf'(?:{_t}(?:[ -]{_u})?|{_u})';_h=rf'(?:{_u} hundred(?:(?: and)? {_z})?|{_z})'
def figures(t):
    """ "three hundred eleven" becomes 311, so a number said in words can be checked against the figure in the source"""
    def f(m):
        n=s=0
        for w in re.split(r'[ -]',m[0].lower()):
            if w in _U:s+=_U.index(w)+1
            elif w in _T:s+=20+10*_T.index(w)
            elif w=='hundred':s*=100
            elif w=='thousand':n+=s*1000;s=0
        return str(n+s) if re.search(r'[ -]',m[0]) else m[0]
    return re.sub(rf'\b(?:{_u} thousand(?:(?: and)? {_h})?|{_h})\b',f,t,flags=re.I)
def unsupported(line,proof,extra='',strict_first=True):
    line=figures(line);P=norm(proof+' '+figures(proof)+' '+extra);W=set(P.split());num,names=claims(line);D={w:str(n) for n,w in enumerate(_U,1) if n>1}|{w:str(20+10*n) for n,w in enumerate(_T)};first=re.findall(r"[A-Za-z']+",line)[:1]
    bad=[n for n in num if n not in W and D.get(n) not in W and not(n.isdigit() and n in P.replace(' ',''))];starts={re.sub(r"'s?$",'',z).lower() for z in re.findall(r"(?:^|[.!?:]\s+)[\"“]?([A-Z][A-Za-z']+)",line)}
    return bad+[n for n in names if n not in W and n+'s' not in W and n.rstrip('s') not in W and (n not in starts or n in MONTH or (strict_first and len(n)>4 and n not in ENGLISH and n.rstrip('s') not in ENGLISH))]
try:ENGLISH={z.strip() for z in open('/usr/share/dict/words') if z[0].islower()}
except OSError:ENGLISH=set()
def proofs_of(a):return [p for p in aslist(a.get('proofs') or []) if isinstance(p,dict)]
def factcheck(a,good,E):
    e=[];PR=proofs_of(a);every=' '.join(str(p.get('sentence'))+' '+str(p.get('source_id')) for p in PR);LISTED=(ROOT/'my-books.txt').read_text();full=''
    if any(b.get('shots') for b in good):LISTED+=' '+every   # a photo reel links facts: names may come from any proof, numbers only from their own
    for p in PR:
        try:full+=' '+source(p.get('source_id'))
        except Bad:pass
    names_only=lambda line,bad,text:[z for z in bad if z.isdigit() or z in NUMW or z not in set(norm(text).split())]
    for i,b in enumerate(good,1):
        k=b.get('proof');k=int(k) if str(k).isdigit() else None
        if k is None or k>len(PR):e.append(f'beat {i}: proof must be the number of the sentence in proofs that shows it is true (1 to {len(PR)}), or 0 if the beat states no fact, such as "Wrong."');continue
        if k==0:
            n=len((b.get('say') or '').split())
            if n>7:e.append(f'beat {i}: this states something, so it needs a proof number, not 0. If you have no sentence for it, remove the claim.')
            bad=names_only(b['say'],unsupported(b['say'],every),full+' '+LISTED)
        else:bad=names_only(b['say'],unsupported(b['say'],PR[k-1].get('sentence',''),str(PR[k-1].get('source_id'))),LISTED)
        first=(norm(b.get('say') or '').split() or [''])[0];prev=str(good[i-2].get('proof')) if i>1 else '0'
        if first in('wrong','false','nope','incorrect','untrue') and prev.isdigit() and int(prev)>0:e.append(f'beat {i}: "{b["say"]}" tells viewers that beat {i-1} is false, but beat {i-1} is a proven fact. Use "True.", "Really." or "But why?" here, or make beat {i-1} the false belief (proof 0).')
        if bad:e.append(f'beat {i}: {", ".join(sorted(bad))} is not in its proof sentence. Use a sentence that says it, or change the beat.')
        if b.get('text') and re.search(r'\d',str(b['text'])):
            bad=unsupported(str(b['text']),every)
            if bad:e.append(f'beat {i}: the number in text ({", ".join(bad)}) is not in any proof.')
    for where,t in [('caption',a.get('caption') or '')]+[(f'beat {i}',b.get('say') or '') for i,b in enumerate(good,1)]:
        w=norm(t).split()
        for p in PR:
            if str(p.get('source_id')).startswith('wiki') and any(' '.join(w[j:j+9]) in norm(p['sentence']) for j in range(len(w)-8)):e.append(f'{where}: this copies Wikipedia word for word. Say it in your own simple words, as if telling a friend.');break
    bad=[z for z in unsupported(a.get('caption') or '',every,LISTED+' instagram comments') ]
    if bad:e.append(f'caption: {", ".join(sorted(bad))} is not in any proof. Remove it, or add a proof. Do not calculate years yourself.')
    return e
def review(a,B):
    PR=proofs_of(a);o=['FACT CHECK. Read each pair slowly, as a strict editor would. The sentence must say the same thing: the same person, the same action, the same book, the same time. "Mentioned" is not "read". "Offered" is not "sold".']
    for i,b in enumerate(B,1):
        k=int(b['proof'])
        if k:o.append(f'{i}. YOU SAY: {b["say"]}\n   SOURCE SAYS: {PR[k-1]["sentence"]}')
    o.append('CAPTION: '+a['caption']);o.append('Everything in the caption must also be in the source sentences above.');return '\n'.join(o)
def check(a,rid=None):
    e=[];B=aslist(a.get('beats') or []);E=a.get('ending') or {};E=json.loads(E) if isinstance(E,str) else E;OBJ=allobj();title=(a.get('title') or '').strip()
    if not title:e.append('title is missing.')
    if not 6<=len(B)<=10:e.append(f'beats: you sent {len(B)}. Send 7 to 9.')
    for i,b in enumerate(B,1):
        if not isinstance(b,dict):e.append(f'beat {i} must be an object with say, scene and object.');continue
        s=(b.get('say') or '').strip();n=len(s.split())
        if not s:e.append(f'beat {i}: say is missing.')
        if n>13:e.append(f'beat {i}: {n} words is too long. Use 12 or fewer, or split it into two beats.')
        if b.get('scene') not in SCENES:e.append(f"beat {i}: scene \"{b.get('scene')}\" does not exist. Closest: {difflib.get_close_matches(str(b.get('scene')),SCENES,3,.1)}")
        for k in('object','object2','object3'):
            if b.get(k) and b[k] not in OBJ:e.append(f"beat {i}: {k} \"{b[k]}\" does not exist. Closest: {difflib.get_close_matches(str(b[k]),OBJ,4,.2)}. Pick one, or make it with add_object.")
        if not b.get('object') and b.get('scene') not in('sea','page','mystery','bookshelf'):e.append(f'beat {i}: object is missing.')
        if b.get('scene') in('stamped','big_text','number','page') and not b.get('text'):e.append(f"beat {i}: scene {b['scene']} needs text.")
        if len(str(b.get('text') or ''))>28:e.append(f'beat {i}: text must be 28 letters or fewer.')
        if b.get('scene')=='number' and not re.search(r'\d',str(b.get('text'))):e.append(f'beat {i}: number needs digits in text.')
        if i>1 and isinstance(B[i-2],dict) and b.get('scene')==B[i-2].get('scene'):e.append(f'beat {i}: same scene as beat {i-1}. Change it, because the picture must look new.')
    good=[b for b in B if isinstance(b,dict)]
    if len({b.get('scene') for b in good})<min(6,len(B)):e.append('Use at least 6 different scenes.')
    if len({b.get('object') for b in good})<4:e.append('Use at least 4 different objects.')
    for k in('say_a','label_a','object_a','say_b','label_b','object_b'):
        if not E.get(k):e.append(f'ending.{k} is missing.')
    for k in('object_a','object_b'):
        if E.get(k) and E[k] not in OBJ:e.append(f'ending.{k} "{E[k]}" does not exist. Closest: {difflib.get_close_matches(E[k],OBJ,4,.2)}')
    for k in('label_a','label_b'):
        if len(E.get(k) or '')>12:e.append(f'ending.{k}: 12 letters or fewer, one or two words.')
    says=[b.get('say') or '' for b in good]+[E.get('say_a') or '',E.get('say_b') or ''];tot=sum(len(s.split()) for s in says)
    if not 36<=tot<=64:e.append(f'The whole script has {tot} words, counting the ending. The limit is 40 to 62. '+(f'Cut at least {tot-60} words: drop a whole beat if you can.' if tot>64 else f'Add {42-tot} words.'))
    if says and len(says[0].split())>11:e.append('Beat 1 is the hook: 11 words or fewer.')
    if says and len(says[0].split())<4:e.append('Beat 1 is the hook, so it cannot be only "'+says[0]+'". Start with the belief, question or surprise itself, 4 to 11 words. "Wrong." belongs in beat 2.')
    cap=(a.get('caption') or '').strip()
    if len(cap)<40:e.append('caption is missing or too short: 2 or 3 sentences and a question.')
    allt=norm(' '.join(says)+' '+cap+' '+title+' '+' '.join(str(b.get('text') or '') for b in good))
    for r in RULES['blocked_until']:
        if norm(r['phrase']) in allt and datetime.date.today().isoformat()<r['date']:e.append(f"Do not mention \"{r['phrase']}\" before {r['date']}.")
    PR=aslist(a.get('proofs') or [])
    if not PR:e.append('proofs is missing: give 2 to 6 {source_id, sentence} copied from read_source.')
    for i,p in enumerate(PR,1):
        if not isinstance(p,dict) or not p.get('sentence'):e.append(f'proof {i} needs source_id and sentence.');continue
        try:t=norm(source(p.get('source_id')))
        except Bad as x:e.append(f'proof {i}: {x}');continue
        q=norm(p['sentence'])
        if len(q.split())<5:e.append(f'proof {i}: copy a full sentence, at least 5 words.')
        elif q not in t:e.append(f'proof {i}: that sentence is not in {p["source_id"]}. Copy it exactly from read_source, or fix the story if the source does not support it.')
    if not rid:
        A=set(norm(title).split())-set('the a an of in and to is was that who his her not for why how'.split())
        for m in load(MADE,[]):
            M=set(norm(m['title']+' '+m.get('topic','')).split())
            if A and len(A&M)>=max(2,.6*len(A)):e.append(f"You already made a reel about this: \"{m['title']}\". Choose another story.");break
    if a.get('look') and a['look'] not in LOOKS+['auto']:e.append(f'look must be auto or one of {LOOKS}')
    if a.get('look') and a['look'] in recent('look',5) and not rid:e.append(f"look \"{a['look']}\" was used in the last 5 reels. Use auto.")
    if a.get('mood') and a['mood'] not in MOODS+['auto']:e.append(f'mood must be auto or one of {MOODS}')
    if not e:e+=factcheck(a,good,E)
    return e,good,E
MYVOICE=ROOT/'my-voice.json'
def own(a):
    """your own voice for every kind of reel, through your voice service: my-voice.json holds {"service": "NAME"}"""
    n=load(MYVOICE,{}).get('service') if MYVOICE.exists() else None;return f'service:{n}' if n and a.get('voice')!='studio' else None
def names_():
    """names.json: how names sound, for every reel, such as {"Siobhan":"Shivawn"}"""
    try:return {k:v for k,v in json.loads((ROOT/'names.json').read_text()).items()}
    except(OSError,ValueError):return {}
def aloud(t,N):
    for w,z in sorted(N.items(),key=lambda q:-len(str(q[0]))):t=re.sub(r'(?<!\w)'+re.escape(str(w))+r'(?!\w)',str(z),t)
    return t
def natural(J):
    N=names_()
    for l in J['lines']:
        if N and not l.get('speak') and aloud(l['say'],N)!=l['say']:l['speak']=aloud(l['say'],N)
    """your own voice keeps its real melody: no pitch or feeling effects, only a gentle change of pace"""
    if str(J['voice']).startswith('service:'):
        J['one_voice']=True
        for l in J['lines']:l.pop('feel',None);l.pop('take',None);l['pitch']=0;l['speed']=round(min(1.08,max(.94,l.get('speed',1.1)/1.12)),3)
    return J
def story(a,B,E,keep=None):
    look=(keep or {}).get('look') or (a['look'] if a.get('look') in LOOKS else rotate(LOOKS,'look',9));mood=a['mood'] if a.get('mood') in MOODS else (keep or {}).get('mood') or rotate(MOODS,'mood',4);voice=own(a) or (keep or {}).get('voice') or rotate(VOICES,'voice',5)
    slug=re.sub(r'[^a-z0-9]+','-',a['title'].lower()).strip('-')[:40] or 'reel';L=[];pit=[.3,-.6,.5,-.3,.7,-.8,.2]
    Y=lambda s:re.sub(r'\b(1[1-9]|20)\d\d\b(?!,)',lambda m:year(m) if int(m[0])<2000 else m[0],s)
    for i,b in enumerate(B):
        pace={'fast':1.18,'slow':1.0}.get(b.get('pace'),1.1)+.015*(i%3);sc,ob=b['scene'],b.get('object') or {'sea':'ship','page':'quill','mystery':'question','bookshelf':'book'}[b['scene']]
        f=FX_S.get(sc) or FX_O.get(ob);fx=[[f,0]] if f else []
        if sc in FX_S and ob in FX_O:fx.append([FX_O[ob],.35])
        L.append(dict(id=f'b{i+1}',say=Y(b['say']),speed=round(pace,3),pitch=pit[i%7],gap={'slow':.42}.get(b.get('pace'),.24+.06*(i%3)),cap=captions(b['say'],b.get('highlight')),fx=fx,scene=sc,object=ob,object2=b.get('object2'),object3=b.get('object3'),text=str(b.get('text') or '')))
        if b.get('feel') in FEELS:L[-1].update(feel=b['feel'],pitch=0)
        if b.get('pace')=='slow':L[-1]['music']=.45
    L.append(dict(id='va',say=Y(E['say_a']),speed=1.1,pitch=.5,gap=.15,cap=None,fx=[['hit',0]],vote=E['label_a'],object=E['object_a']));L.append(dict(id='vb',say=Y(E['say_b']),speed=1.03,pitch=-.4,gap=0,cap=None,fx=[['hit',0],['pop',.4]],vote=E['label_b'],object=E['object_b']))
    L[0].update(look=look,seed=sum(map(ord,slug)),pill='Comment one');c=CAPS[look]
    tags=a.get('hashtags') or '';tags=' '.join(tags) if isinstance(tags,list) else tags
    # repair misspelled names in hashtags, using the names in the proofs and the book list
    names={re.sub(r'\W','',n).lower() for n in re.findall(r"[A-Z][\w']+(?: [A-Z][\w']+){1,2}",' '.join(str(p.get('sentence'))+'\n'+str(p.get('source_id')) for p in proofs_of(a))+'\n'+(ROOT/'my-books.txt').read_text())}
    tags=' '.join('#'+(z if z in names else (difflib.get_close_matches(z,names,1,.9) or [z])[0]) for z in dict.fromkeys(re.findall(r'#?(\w+)',tags.lower())))
    return natural(dict(slug=slug,voice=voice,mood=mood,tail=1.4,look=look,style=dict(cap=c,**STYLE[c],mottle=.3 if look=='mosaic' else .7,grain=.12),lines=L,caption=a['caption'].strip()+('\n\n'+tags if tags else ''),request=a))
def start(rid,J):
    if (J.get('request') or {}).get('versions'):J['versions']=J['request']['versions']
    D=WORK/rid;D.mkdir(exist_ok=True);save(D/'story.json',J);save(D/'status.json',dict(state='working',stage='starting',at=time.time()))
    env={**os.environ,'HF_HUB_OFFLINE':'1','PATH':'/opt/homebrew/bin:/usr/local/bin:'+os.environ.get('PATH','/usr/bin:/bin')}
    subprocess.Popen([sys.executable,str(ROOT/'make.py'),str(D)],stdin=subprocess.DEVNULL,stdout=open(D/'log.txt','w'),stderr=subprocess.STDOUT,start_new_session=True,env=env)
def create_reel(**a):
    e,B,E=check(a)
    if e:raise Bad('Not started. Fix these and call create_reel again with the full script:\n- '+'\n- '.join(e))
    did=time.strftime('%Y%m%d-%H%M%S');save(WORK/f'draft-{did}.json',a)
    return review(a,B)+f'\n\nNothing is being made yet. If any line says more than its source, call create_reel again with it corrected. If every line is right, show the user the full script and wait for a yes. Only after that yes, call confirm_reel with draft_id {did}.'
def confirm_reel(draft_id):
    p=WORK/f'draft-{re.sub(r"[^0-9-]","",str(draft_id))}.json'
    if not p.exists():raise Bad('No such draft_id, or it was already used. Call create_reel first.')
    a=load(p,{});quiz=bool(a.get('questions'));ph=bool(a.get('photo_reel'))
    if ph:e,B=check_photo(a)
    elif quiz:e,B=check_quiz(a)
    else:e,B,E=check(a)
    if e:raise Bad('Not started:\n- '+'\n- '.join(e))
    J=photo_story(a,B) if ph else quiz_story(a,B) if quiz else story(a,B,E);rid=time.strftime('%Y%m%d-%H%M%S-')+J['slug'];start(rid,J);p.unlink()
    return f"Started. reel_id: {rid}\nLook: {J['look']}, music: {J['mood']}, voice: {'your own voice' if str(J['voice']).startswith('service:') else J['voice']}. It takes about {'5 to 12' if J.get('openings') else '3 to 8' if ph else '1 to 3'} minutes. Now call check_reel with this reel_id."
def change_reel(reel_id,beat=None,changes=None,ending=None,caption=None,pronounce=None):
    D=WORK/reel_id
    if not (D/'story.json').exists():raise Bad('No such reel_id. Call list_reels.')
    J=load(D/'story.json',{});a=J['request']
    if a.get('questions'):
        Q=aslist(a['questions'])
        if beat:
            if not 1<=int(beat)<=5:raise Bad('beat must be the question number, 1 to 5.')
            Q[int(beat)-1]={**Q[int(beat)-1],**(json.loads(changes) if isinstance(changes,str) else changes or {})}
        a['questions']=Q
        if caption:a['caption']=caption
        e,Q=check_quiz(a,reel_id)
        if e:raise Bad('Not changed. Fix these:\n- '+'\n- '.join(e))
        start(reel_id,quiz_story(a,Q,J));return f'Making it again with your change. Call check_reel with {reel_id}.'
    B=aslist(a['beats'])
    if beat:
        i=int(beat)-1
        if not 0<=i<len(B):raise Bad(f'beat must be 1 to {len(B)}.')
        B[i]={**B[i],**(json.loads(changes) if isinstance(changes,str) else changes or {})}
    a['beats']=B
    if a.get('photo_reel'):
        if caption:a['caption']=caption
        if pronounce:a['pronounce']={**(a.get('pronounce') or {}),**(json.loads(pronounce) if isinstance(pronounce,str) else pronounce)}
        e,G=check_photo(a,reel_id)
        if e:raise Bad('Not changed. Fix these:\n- '+'\n- '.join(e))
        start(reel_id,photo_story(a,G,J));return f'Making it again with your change. Call check_reel with {reel_id}.'
    if ending:a['ending']={**a['ending'],**(json.loads(ending) if isinstance(ending,str) else ending)}
    if caption:a['caption']=caption
    e,G,E=check(a,reel_id)
    if e:raise Bad('Not changed. Fix these:\n- '+'\n- '.join(e))
    start(reel_id,story(a,G,E,J));return f'Making it again with your change. Call check_reel with {reel_id}.'
def check_reel(reel_id):
    p=WORK/reel_id/'status.json'
    if not p.exists():raise Bad('No such reel_id. Call list_reels.')
    for _ in range(40):
        s=load(p,{})
        if s['state']!='working':break
        time.sleep(1)
    if s['state']=='working':
        if time.time()-s['at']>1200:return 'It seems stuck. Tell the user to look at '+str(p.parent/'log.txt')
        return f"Still working: {s['stage']}. Call check_reel again."
    return s['message']
def list_reels():
    m=load(MADE,[]);return 'REELS ALREADY MADE (do not repeat these stories)\n'+'\n'.join(f"- {q['title']}"+(f" [{q['look']}] {q['file']}" if q.get('file') else '')+(f" reel_id {q['id']}" if q.get('id') else '') for q in m)
def add_object(name,shapes):
    name=re.sub(r'\W+','_',name.lower()).strip('_');S=aslist(shapes);js=[];n=lambda v:float(v) if isinstance(v,(int,float)) and abs(v)<=400 else (_ for _ in ()).throw(Bad('Every number must be between -400 and 400.'))
    if not name or name in OBJECTS:raise Bad('That name is empty or already exists as a built-in object.')
    if not 1<=len(S)<=30:raise Bad('Use 1 to 30 shapes.')
    for i,q in enumerate(S,1):
        c={'dark':'k','main':'m','accent':'a','second':'s','light':'l'}.get(q.get('color','main'))
        if not c:raise Bad(f'shape {i}: color must be dark, main, accent, second or light.')
        try:
            k=q['kind']
            if k=='circle':js.append(f"o_({n(q['x'])},{n(q['y'])},{abs(n(q['r']))},'{c}')")
            elif k=='oval':js.append(f"o_({n(q['x'])},{n(q['y'])},{abs(n(q['w']))/2},'{c}',{abs(n(q['h']))/2})")
            elif k=='box':js.append(f"r_({n(q['x'])},{n(q['y'])},{abs(n(q['w']))},{abs(n(q['h']))},'{c}',8)")
            elif k in('shape','line'):
                P=[[n(v) for v in z] for z in q['points']]
                if len(P)<2 or any(len(z) not in(2,4) for z in P) or len(P[0])!=2:raise Bad(f'shape {i}: points must be [x,y] pairs, at least 2.')
                js.append(f"p({json.dumps(P)},'{c}')" if k=='shape' else f"l_({json.dumps(P)},'{c}',{min(60,abs(n(q.get('width',12))))})")
            else:raise Bad(f'shape {i}: kind must be circle, oval, box, shape or line.')
        except KeyError as x:raise Bad(f'shape {i} ({q.get("kind")}) is missing {x}.')
    M=load(ROOT/'my_objects.json',{});M[name]=js;save(ROOT/'my_objects.json',M);(KIT/'my_objects.js').write_text('window.MY_OBJECTS={'+',\n'.join(f'{k}:t=>{{{";".join(v)}}}' for k,v in M.items())+'};\n')
    return f'Saved "{name}". You can now use it as an object in any reel.'
# ---------- quiz: five questions, each harder, a 3-second timer, then the answer
qart=(KIT/'quiz.js').read_text();ALLOB=re.findall(r'^ (\w+):(?:t=>|\(\)=>)',(KIT/'objects.js').read_text(),re.M)
THEMES={'storybook':'candles and parchment: magic, fantasy, fairy tales','gaslight':'typewriter and street lamps: detectives, Victorian, horror','deco':'gold and black: 1920s, Christie, glamour','regency':'soft paper and hearts: Austen, romance','scifi':'neon glass: science fiction, technology','chalk':'blackboard: school, science, children','poster':'bold and bright: adventure, sport, comedy'}
ROOMS={'stage':'plain, turning rays','tower':'castle window at night','street':'old houses and lamps','shop':'striped shop front','shelves':'library','classroom':'blackboard and desk','hall':'great hall with candles','forest':'dark trees and fireflies','vault':'gold coins and torches','pitch':'sports ground with tents','lab':'bottles on shelves','sea':'stormy waves','study':'room with a fire','chess':'giant chess board','city':'skyline at night','space':'planet and stars','hills':'sunny hills'}
LEVELS=['EASY','WARMING UP','TRICKY','HARD','TRUE FANS ONLY'];HARD=['TRICKY','HARD','VERY HARD','BRUTAL','TRUE FANS ONLY']
QMOOD={'storybook':'wonder','gaslight':'noir','deco':'noir','regency':'parlour','scifi':'drive','chalk':'parlour','poster':'epic'}
NUM='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()
def twolines(q):
    w=q.split()
    if len(w)<4:return [q]
    i=min(range(1,len(w)),key=lambda i:abs(len(' '.join(w[:i]))-len(' '.join(w[i:]))));return [' '.join(w[:i]),' '.join(w[i:])]
def check_quiz(a,rid=None):
    e=[];Q=[q for q in aslist(a.get('questions') or []) if isinstance(q,dict)];PR=proofs_of(a);OBJ=ALLOB+list(load(ROOT/'my_objects.json',{}));title=(a.get('title') or '').strip()
    if not title:e.append('title is missing: the book or author, such as Sherlock Holmes.')
    if len(title)>26:e.append('title: 26 letters or fewer.')
    if len(a.get('subtitle') or '')>30:e.append('subtitle: 30 letters or fewer.')
    if len(Q)!=5:e.append(f'questions: you sent {len(Q)}. Send exactly 5, easiest first and hardest last.')
    if a.get('theme') not in THEMES:e.append(f'theme must be one of {list(THEMES)}')
    for i,q in enumerate(Q,1):
        s=(q.get('question') or '').strip();n=str(q.get('answer') or '').strip()
        if not s.endswith('?'):e.append(f'question {i}: write it as a question that ends with ?')
        if not 3<=len(s.split())<=8:e.append(f'question {i}: {len(s.split())} words. Use 3 to 8, because the whole question is read aloud.')
        if not 1<=len(n)<=24:e.append(f'question {i}: answer must be 1 to 24 letters.')
        if n and norm(n) and re.search(r'\b'+re.escape(norm(n))+r'\b',norm(s)):e.append(f'question {i}: the question gives away its answer.')
        if q.get('room') not in ROOMS:e.append(f'question {i}: room must be one of {list(ROOMS)}')
        for k in('object','reveal'):
            if q.get(k) and q[k] not in OBJ:e.append(f'question {i}: {k} "{q[k]}" does not exist. Closest: {difflib.get_close_matches(str(q[k]),OBJ,4,.2)}')
        if not q.get('object'):e.append(f'question {i}: object is missing.')
        elif norm(str(q['object']).replace('_',' ')) in norm(n).split() or norm(n)==norm(str(q['object']).replace('_',' ')):e.append(f'question {i}: the picture "{q["object"]}" shows the answer too early. Use "question" as object and "{q["object"]}" as reveal.')
        k=q.get('proof');k=int(k) if str(k).isdigit() else 0
        if not 1<=k<=len(PR):e.append(f'question {i}: proof must be the number of the sentence in proofs that contains the answer.');continue
        P=set(norm(PR[k-1].get('sentence','')).split());miss=[]
        for w in norm(n).split():
            alt=NUM[int(w)] if w.isdigit() and int(w)<21 else str(NUM.index(w)) if w in NUM else w
            if len(w)>2 or w.isdigit():
                if not {w,alt,w+'s',w.rstrip('s')}&P:miss.append(w)
        if miss:e.append(f'question {i}: "{" ".join(miss)}" is not in its proof sentence. Use a sentence that contains the answer, or ask something else.')
    if len({q.get('room') for q in Q})<3:e.append('Use at least 3 different rooms.')
    if len({norm(str(q.get('question'))) for q in Q})<len(Q):e.append('Two questions are the same.')
    old={norm(z) for m in load(MADE,[]) if m.get('id')!=rid for z in m.get('questions',[])}
    for i,q in enumerate(Q,1):
        if norm(str(q.get('question'))) in old:e.append(f'question {i} was used in an earlier quiz. Ask another.')
    if len((a.get('caption') or '').strip())<40:e.append('caption is missing or too short: 2 or 3 sentences that ask people to comment their score.')
    for i,p in enumerate(PR,1):
        try:t=norm(source(p.get('source_id')))
        except Bad as x:e.append(f'proof {i}: {x}');continue
        if len(norm(p.get('sentence','')).split())<4 or norm(p['sentence']) not in t:e.append(f'proof {i}: copy one full sentence exactly from read_source.')
    allt=norm(' '.join([title,a.get('caption') or '']+[str(q.get('question'))+' '+str(q.get('answer')) for q in Q]))
    for r in RULES['blocked_until']:
        if norm(r['phrase']) in allt and datetime.date.today().isoformat()<r['date']:e.append(f"Do not mention \"{r['phrase']}\" before {r['date']}.")
    return e,Q
def quiz_story(a,Q,keep=None):
    voice=own(a) or (keep or {}).get('voice') or rotate(['bm_george','bf_emma','bm_fable','bf_isabella','bm_lewis'],'voice',4);slug=re.sub(r'[^a-z0-9]+','-',(a['title']+' quiz '+(a.get('subtitle') or '')).lower()).strip('-')[:44];th=a['theme'];n=len(load(MADE,[]));lv=HARD if a.get('hard') in(True,'true') else LEVELS
    L=[dict(id='h',say='Only true fans get number five.',speed=1.2,pitch=-.2,gap=.12,cap=None,fx=[['chime',.1]])]
    for i,q in enumerate(Q):
        l=dict(id=f'q{i+1}',ask=twolines(q['question'].strip()),answer=str(q['answer']).strip().upper(),level=lv[i],room=q['room'],object=q['object'],speed=[1.22,1.18,1.2,1.16,1.19][i],pitch=[.5,.1,-.2,-.5,-.9][i],cap=None,music=[.7,.7,.7,.6,.4][i])
        l['say']=' '.join(l['ask'])
        if q.get('reveal'):l['reveal']=q['reveal']
        if l['answer'].isdigit() and 2<=int(l['answer'])<=40:l['many']=int(l['answer'])
        if i==4:l['last']=True
        L.append(l)
    L.append(dict(id='o',say='',hold=1.0,speed=1.1,pitch=.5,cap=None,fx=[['chime',.1],['pop',.5]]))
    tags=a.get('hashtags') or '';tags=' '.join(tags) if isinstance(tags,list) else tags;tags=' '.join(dict.fromkeys('#'+z for z in re.findall(r'#?(\w+)',tags.lower())))
    return natural(dict(slug=slug,voice=voice,mood=QMOOD[th],key=n%3,tail=.55,look='quiz-'+th,quiz=dict(theme=th,title=a['title'].strip().upper(),sub=(a.get('subtitle') or 'THE BOOK QUIZ').upper(),hook=['Only true fans','get number 5'],room=Q[0]['room'],object=a.get('cover_object') if a.get('cover_object') in ALLOB else 'open_book',next='Send this to a real fan',mix=n%6,tone=1+n%5),style=dict(cap='serif',mottle=.6,grain=.12,punch=.05),lines=L,caption=a['caption'].strip()+('\n\n'+tags if tags else ''),request=a))
def create_quiz(**a):
    e,Q=check_quiz(a)
    if e:raise Bad('Not started. Fix these and call create_quiz again with everything:\n- '+'\n- '.join(e))
    did=time.strftime('%Y%m%d-%H%M%S');save(WORK/f'draft-{did}.json',a);PR=proofs_of(a)
    return 'FACT CHECK. Read each one as a strict editor. The sentence must really give this answer, and no other answer may also be right.\n'+'\n'.join(f'{i}. {q["question"]} -> {q["answer"]}\n   SOURCE SAYS: {PR[int(q["proof"])-1]["sentence"]}' for i,q in enumerate(Q,1))+f'\n\nIs each question harder than the one before? If anything is wrong, call create_quiz again. If all is right, show the user the questions and answers and wait for a yes. Only after that yes, call confirm_reel with draft_id {did}.'
# ---------- photo reels: a true story about a real person, told with free photos of them and one narrator
sys.path.insert(0,str(KIT));import photos as PIX
PSC={'name':'their name huge, the cutout rising in front: big, photo (good first picture)','portrait':'cutout on the team colour with big words: big, photo','number':'a giant number or year behind the cutout: big, photo','wall':'spray paint hits a brick wall: big','action':'a real photo in full colour, framed, best for match photos: photo, big, and fx/fy from 0 to 1 for where the person is in it, whole=true to show all of a wide photo','table':'a table of statistics that count up: big (heading), rows [["Games",499],["Goals",107]], tag for the source','crest':'the club badge, large (needs badge): big','place':'a full photo of a town or stadium, not cut out: photo, big','chase':'cutout sprinting after a ball, with speed lines: photo, big','spotlight':'the light moves from one person to another: photo, photo2, big','closeup':'dark close-up with a quiet sentence: photo, big','polaroid':'a taped snapshot: photo, big','counter':'a number counts up to big: big (digits), photo','bars':'bars that compare numbers: rows, big','goal':'a ball flies into the net; flip=true for an overhead kick: big','trophy':'a spinning gold cup: big, and years for up to 3 titles','card':'a red or yellow card: big, color, photo (optional)','fire':'cutout in flames: photo, big','heart':'a beating heart: big','words':'only huge words: big','finale':'last picture: heart, cutout and a closing sentence: photo, big'}
NEEDP={'action','name','portrait','number','place','chase','spotlight','closeup','polaroid','counter','fire','finale'};BALL={'chase','goal','card'};FULLP={'place','action'};PMOOD=['low','deep','hope','wonder','drive','epic','joy','gramophone']
SFX={'counter':'roll','goal':'ball_net','card':'ref_whistle','fire':'fire_catch','polaroid':'polaroid_eject'}   # only pictures that make a noise themselves; the cuts are planned in kit/sounds.py
def find_photos(name,about=''):
    try:R=PIX.find(name,about)
    except PIX.PhotoError as x:raise Bad(str(x))
    G=shown(None,'');old=len(R);R=[(i,s) for i,s in R if i not in G]
    if old and not R:raise Bad(f'Every photo found for "{name}" was already used in an earlier reel. Search for a match, a year, a stadium or a team mate, or use drawn scenes.')
    if not R:raise Bad(f'No free photos are filed under "{name}". Try the exact Wikipedia page title. If there are still none, choose another person.')
    return 'FREE PHOTOS on Wikimedia Commons and Flickr, never used before. The title, date and description say what each one really shows.\n'+'\n'.join(f"- {i}: {s['file'][:80]} | taken {s['date'][:16] or 'date unknown'} | {s['category'][:50]} | {s['w']}x{s['h']} | {s['lic']} by {s['by'][:30] or 'unknown'}"+(f" | {s['about'][:90]}" if s['about'] else '') for i,s in ([z for z in R if z[1]['category']!='Flickr'][:30]+[z for z in R if z[1]['category']=='Flickr'][:40]))+'\nChoose photos that show this person alone, in the right shirt or year. Prefer big sizes. For more, call find_photos again with a match, a year, a home town or a stadium. Then call prepare_photos.'
def color(v):
    v=str(v or '#d8121f').strip().lower();v={'red':'#d8121f','blue':'#1450c8','sky blue':'#4aa3df','green':'#0f8a4a','yellow':'#f2b600','orange':'#ee6a10','purple':'#6b2fb3','claret':'#7a1f3d','black':'#2b2b30','white':'#2b2b30','gold':'#c99318'}.get(v,v)
    if not re.fullmatch(r'#[0-9a-f]{6}',v):raise Bad('color must be a colour name (red, blue, sky blue, green, yellow, orange, purple, claret, black, gold) or a code such as #d8121f.')
    return v
def prepare_photos(ids,color_name='red'):
    ids=[str(i).strip() for i in aslist(ids)];c=color(color_name)
    if not 1<=len(ids)<=6:raise Bad('Send 1 to 6 photo ids at a time.')
    try:R=PIX.prepare(ids,c)
    except PIX.PhotoError as x:raise Bad(str(x))
    good=[i for i,_,_ in R if (PIX.LIB/f'{i}.jpg').exists()];o=PIX.LIB/'last-photos.jpg'
    if good:PIX.sheet(good,c,o)
    I=PIX.index();return '\n'.join(f"- {i}: {'CUT OUT, '+w if k else 'NOT CUT OUT: '+w} | {I.get(i,{}).get('file','')[:70]}" for i,k,w in R)+(f'\nThe user can look at them here: {o}. Ask the user to check that every picture shows the right person.' if good else '')
def shots(b):return [q for q in aslist(b.get('shots') or []) if isinstance(q,dict)]
def intro(sid):   # the opening part of a page: what everybody already knows
    return norm(source(sid).split(' == ')[0][:4000]) if str(sid).startswith('wiki') else ''
def shown(rid,title):
    """photos already seen in earlier reels: a viewer should not meet the same picture again"""
    G=dict(load(LIBR/'photos/used_elsewhere.json',{}))   # optional: photos used in videos made outside this folder
    for m in load(MADE,[]):
        if m.get('id') in(None,rid) or norm(m['title'])==norm(title):continue
        try:P=json.loads((WORK/m['id']/'story.json').read_text()).get('photos') or {}
        except(OSError,ValueError):continue
        for k in P:G.setdefault(k.split('_')[0],m['title'])
    return G
def typo(t,known):
    """a big word that is almost, but not quite, a word of the story is a spelling mistake"""
    W={w for w in re.findall(r"[^\W\d_]+",known.lower()) if len(w)>3}
    for w in re.findall(r"[^\W\d_]+",str(t).lower()):
        if len(w)>4 and w not in W:
            z=difflib.get_close_matches(w,W,1,.8)
            if z and z[0]!=w and not(w.startswith(z[0]) or z[0].startswith(w)):return w,z[0]
BADGES=ROOT/'badges'
def ops(a):return [o for o in aslist(a.get('openings') or []) if isinstance(o,dict)] if a.get('openings')!='none' else []
def variant(a,o):
    """the same reel with another opening in place of its first one or two beats"""
    N=[dict(b) for b in aslist(o.get('beats') or []) if isinstance(b,dict)];k=max(1,min(2,int(o.get('replaces') or len(N) or 1)));return {**a,'openings':None,'beats':N+[dict(b) for b in aslist(a.get('beats') or [])][k:]},N,k
def check_openings(a,B,rid):
    e=[];O=ops(a);want=RULES.get('football_openings',0);ball=bool(a.get('badge')) or any(q.get('scene') in BALL for b in B for q in b['shots'])
    if want>1 and ball and a.get('openings')!='none' and len(O)!=want-1:e.append(f'openings: a football reel is made with {want} different openings, to test which one stops people. Send {want-1} more in openings, each a different kind, and make sure the last line of the reel answers all of them. Only if the user wants a single video, send openings "none".')
    for n,o in enumerate(O,2):
        v,N,k=variant(a,o)
        if not 1<=len(N)<=2:e.append(f'opening {n}: send 1 or 2 beats.');continue
        if norm(str(N[0].get('say')))==norm(str(B[0].get('say'))):e.append(f'opening {n} says the same as opening 1.')
        e+=[f'opening {n}: {x}' for x in check_photo(v,rid or 'opening')[0]]
    if len({norm(str(o.get('family'))) for o in O})<len(O):e.append('openings: use a different kind (family) for each.')
    return e
def check_photo(a,rid=None):
    e=[];B=[b for b in aslist(a.get('beats') or []) if isinstance(b,dict)];PR=proofs_of(a);title=(a.get('title') or '').strip();c=color(a.get('color'));I=PIX.index();short=a.get('length')=='short';lo,hi,n0,n1=(50,92,6,13) if short else (118,152,10,13);used=[];names=[]
    if own(a):lo,hi=(42,100) if short else (96,126)   # a trained voice reads at a natural, slower pace
    gone=shown(rid,title);badge=str(a.get('badge') or '')
    for b in B:b['shots']=shots(b)
    z=a.get('pronounce') or {};z=json.loads(z) if isinstance(z,str) else z
    bad=[v for v in z.values() if own(a) and re.search(r'[A-Z]{2}|-',str(v))]
    if bad:e.append(f'pronounce {bad}: a trained voice spells out capitals and hyphens letter by letter. Write easy whole words instead, like "Tierry Onree" for Thierry Henry.')
    want={q.get(f) for b in B for q in b['shots'] for f in('photo','photo2')};free=[x for x in I if x not in want and x not in gone and (PIX.LIB/f'{x}_{c[1:]}.png').exists()][-14:]
    if badge and not (BADGES/f'{badge}.png').exists():e.append(f'badge "{badge}" is not in the badges folder. There: '+(', '.join(p.stem for p in BADGES.glob('*.png')) or 'none')+'. Leave badge out, or ask the user to add the picture.')
    if not title:e.append('title is missing.')
    if not n0<=len(B)<=n1:e.append(f'beats: you sent {len(B)}. Send {n0} to {n1}.')
    for i,b in enumerate(B,1):
        s=(b.get('say') or '').strip();n=len(s.split());S=shots(b);W=[norm(w) for w in s.split()]
        if not s:e.append(f'beat {i}: say is missing.');continue
        if n>22:e.append(f'beat {i}: {n} words is too long. Use 22 or fewer.')
        if not re.search(r'[.!?]["”]?$',s):e.append(f'beat {i}: say must be full sentences that end with . ! or ?')
        if b.get('music') and b['music'] not in PMOOD:e.append(f'beat {i}: music must be one of {PMOOD}')
        if not 1<=len(S)<=3:e.append(f'beat {i}: give 1 to 3 shots.')
        if n>10 and len(S)<2:e.append(f'beat {i}: {n} words need 2 shots with two different pictures.')
        for j,q in enumerate(S,1):
            w=f'beat {i} shot {j}';k=q.get('scene');names.append(k)
            if k not in PSC:e.append(f'{w}: scene "{k}" does not exist. Closest: {difflib.get_close_matches(str(k),PSC,3,.1)}');continue
            if len(names)>1 and names[-2]==k and k!='action':e.append(f'{w}: same scene as the shot before. Change it.')
            if k not in NEEDP and names.count(k)>(2 if k=='words' else 1):e.append(f'{w}: the drawn picture {k} is already in this reel. Never show the same picture twice.')
            if k=='crest' and not badge:e.append(f'{w}: scene crest needs badge.')
            for f in('photo','photo2'):
                p=q.get(f)
                if not p:
                    if f=='photo' and k in NEEDP or f=='photo2' and k=='spotlight':e.append(f'{w}: scene {k} needs {f}.')
                    continue
                if p not in I or not (PIX.LIB/f'{p}.jpg').exists():e.append(f'{w}: photo "{p}" is not ready. Call prepare_photos first.');continue
                if k not in FULLP and not (PIX.LIB/f'{p}_{c[1:]}.png').exists():e.append(f'{w}: photo {p} has no cutout in this colour. Call prepare_photos with the same color, use another photo, or use the action or place scene.');continue
                if p in used:e.append(f'{w}: photo {p} is already in this reel. Never show a picture twice. Prepared and still free: '+(', '.join(free) or 'none, so prepare another')+'. Or use a drawn scene.');continue
                if p in gone:e.append(f'{w}: photo {p} was already shown in "{gone[p]}". Choose one that has not been used.')
                used.append(p)
            t=str(q.get('big') or '')
            if not t and k not in('polaroid',):e.append(f'{w}: big is missing.')
            if len(t)>(34 if k in('closeup','finale','polaroid') else 18):e.append(f'{w}: big has {len(t)} letters. Use {34 if k in("closeup","finale","polaroid") else 18} or fewer.')
            z=typo(t+' '+str(q.get('tag') or ''),' '.join([title,s]+[str(x.get('say')) for x in B]+[str(p.get('sentence')) for p in PR]))
            if z:e.append(f'{w}: "{z[0]}" on screen looks like a spelling mistake for "{z[1]}".')
            if len(str(q.get('tag') or ''))>(60 if k=='table' else 26):e.append(f'{w}: tag must be 26 letters or fewer.')
            if k=='counter' and not re.search(r'\d',t):e.append(f'{w}: counter needs digits in big.')
            if k in('bars','table'):
                r=q.get('rows');r=json.loads(r) if isinstance(r,str) else r
                if not(isinstance(r,list) and 2<=len(r)<=5 and all(isinstance(z,list) and len(z)==2 and re.fullmatch(r'\d+(\.\d+)?',str(z[1])) for z in r)):e.append(f'{w}: rows must look like [["First",253],["Second",249]].')
                else:q['rows']=r
            if j>1 and not q.get('from_word'):e.append(f'{w}: from_word is missing: the word in say at which this picture appears.')
            for f in('from_word','on_word'):
                if q.get(f):
                    z=re.sub(r"[^\w'-].*",'',str(q[f]).lower().strip()).replace('’',"'")
                    if not any(z in v.lower().replace('’',"'") for v in s.split()):e.append(f'{w}: {f} "{q[f]}" is not a word in say.')
                    q[f]=z
            for z in(str(q.get('big') or ''),str(q.get('tag') or ''),' '.join(str(v) for r in (q.get('rows') or []) for v in (r if isinstance(r,list) else [r])),' '.join(map(str,q.get('years') or []))):
                bad=[v for v in unsupported(z,' '.join(str(p.get('sentence')) for p in PR),s,False) if re.search(r'\d',v) and not(re.fullmatch(r'(19|20)\d\d',v) and re.search(r'\b(19|20)\d\d '+v[2:]+r'\b',norm(' '.join(str(p.get('sentence')) for p in PR))))]   # 1998-99 covers 1999
                if bad:e.append(f'{w}: the number {", ".join(bad)} on screen is not in any proof.')
    if len(set(names))<min(len(names),6 if short else 9):e.append(f'Use at least {6 if short else 9} different scenes.')
    if len(set(used))<(3 if short else 5):e.append(f'Use at least {3 if short else 5} different photos.')
    for x,y in PIX.twins(used):e.append(f"photos {x} and {y} look almost the same. Keep one.")
    for p in ():
        if used.count(p)>5:e.append(f'photo {p} is used {used.count(p)} times. Change some of those shots to scenes without a photo: wall, words, goal, trophy, bars or heart.')
    tot=sum(len((b.get('say') or '').split()) for b in B)
    if not lo<=tot<=hi:e.append(f'The script has {tot} words. It must be {lo} to {hi}. '+('Cut some.' if tot>hi else 'Add a small true fact, or send length "short": a crisp script is better short than padded.' if not short else 'Add a small true fact.'))
    if B:
        n=len((B[0].get('say') or '').split())
        if not 5<=n<=10:e.append(f'beat 1 is the hook: 5 to 10 words, not {n}.')
        if str(B[0].get('proof') or '0')=='0' and not any(str(q.get('proof') or '0')!='0' for q in B[1:4]):e.append('beat 1 is an opinion, so beat 2, 3 or 4 must back it with a proven fact. Or open with a shocking TRUE fact and its proof.')
    if re.search(r'\b(comment|follow|like|share|subscribe|tag)\b',(B[-1].get('say') or '').lower() if B else ''):e.append('The last beat must finish the story, not beg for likes, comments or follows.')
    if len((a.get('caption') or '').strip())<40:e.append('caption is missing or too short: 2 or 3 sentences and a question.')
    if not PR:e.append('proofs is missing: exact sentences copied from read_source.')
    for i,p in enumerate(PR,1):
        try:t=norm(source(p.get('source_id')))
        except Bad as x:e.append(f'proof {i}: {x}');continue
        q=norm(p.get('sentence') or '')
        if len(q.split())<5 or q not in t:e.append(f'proof {i}: copy one full sentence exactly from read_source.')
    allt=norm(' '.join([title,a.get('caption') or '']+[str(b.get('say')) for b in B]))
    for r in RULES['blocked_until']:
        if norm(r['phrase']) in allt and datetime.date.today().isoformat()<r['date']:e.append(f"Do not mention \"{r['phrase']}\" before {r['date']}.")
    if not rid and any(norm(m['title'])==norm(title) for m in load(MADE,[])):e.append('You already made a reel with this title.')
    if not e:
        e+=factcheck({**a,'proofs':PR},B,{})
    if PR and B:
        # little-known facts are the point: the hook and at least two more must come from deep inside the source
        deep=[]
        for b in B:
            k=int(b['proof']) if str(b.get('proof')).isdigit() else 0
            if k and k<=len(PR):
                try:deep.append(norm(PR[k-1].get('sentence') or '') not in intro(PR[k-1].get('source_id')))
                except Bad:pass
        if deep and not deep[0]:e.append('beat 1: this fact is in the opening of the page, so most fans know it. Read deeper (childhood, injuries, rows, habits, a transfer that nearly failed) and open with something people have not heard.')
        if sum(deep)<3:e.append(f'Only {sum(deep)} facts are little known. Use at least 3 from deeper in the source.')
    if not e and a.get('openings')!=None or not e and not rid:e+=check_openings(a,B,rid)
    return e,B
def hundreds(t):
    """a trained voice stumbles over 311: give it the words. Years and long numbers stay"""
    z=lambda n:_U[n-1] if n<20 else _T[n//10-2]+(' '+_U[n%10-1] if n%10 else '')
    return re.sub(r'(?<![\d.,:-])([1-9])(\d\d)(?![\d%:-]|[.,]\d)',lambda m:_U[int(m[1])-1]+' hundred'+(' and '+z(int(m[2])) if int(m[2]) else ''),t)
def photo_story(a,B,keep=None):
    J=photo_story1({**a,'openings':None},B,keep);J['request']=a;O=[]
    for o in ops(a):
        v,N,k=variant(a,o);q=photo_story1(v,check_photo(v,'opening')[1],J)
        for f in('photos','photo_files'):J[f].update(q[f])
        O.append(dict(family=str(o.get('family') or ''),replace=k,lines=[{x:y for x,y in l.items() if x!='id'} for l in q['lines'][:len(N)]]))
    if O:
        J['openings']=O;ids=[x.split('_')[0] for x in J['photos'] if x!='crest'];t=J['caption'][len(a['caption'].strip()):].split('\n\n');t[1]=PIX.credits(ids);J['caption']=a['caption'].strip()+'\n\n'.join(t)   # one caption for all, so only the opening differs
    return J
def photo_story1(a,B,keep=None):
    I=PIX.index();c=color(a.get('color'));slug=re.sub(r'[^a-z0-9]+','-',a['title'].lower()).strip('-')[:44] or 'reel';N=len(B);P={};L=[];mine=MYVOICE.exists() and a.get('voice')!='studio' and not own(a);Y=lambda s:re.sub(r'\b(1[1-9]|20)\d\d\b(?!,)',lambda m:year(m) if int(m[0])<2000 else m[0],s)
    arc=lambda i:'low' if i==0 else 'joy' if i==N-1 else ['drive','deep','epic','drive','wonder','low','hope','epic'][min(7,int((i-1)*8/max(1,N-2)))]
    say_as=a.get('pronounce') or {};say_as={**names_(),**(json.loads(say_as) if isinstance(say_as,str) else say_as)}
    def spoken(t):
        t=Y(aloud(t,say_as));return hundreds(t) if own(a) else t
    for i,b in enumerate(B):
        S=[]
        for q in shots(b):
            q={k:v for k,v in q.items() if v not in(None,'')}
            if q['scene']=='table' and len({I[z[f]].get('subject') for x in B for z in shots(x) for f in('photo','photo2') if z.get(f) in I})>1:q['nocrest']=True   # two people compared: the badge belongs to only one of them
            for f in('photo','photo2'):
                if q.get(f):k=q[f]+('_full' if q['scene'] in FULLP else '');P[k]=(f"{q[f]}.jpg" if q['scene'] in FULLP else f'{q[f]}_{c[1:]}.png');q[f]=k
            S.append(q)
        fx=[[SFX[q['scene']],q.get('on_word') or q.get('from_word') or .1] for q in S if q['scene'] in SFX];m=b.get('music') or arc(i)
        L.append(dict(id=f'b{i+1}',say=b['say'].strip(),speak=spoken(b['say'].strip()),speed=1.1 if own(a) and a.get('length')=='short' else 1.0,pitch=0,gap=.26 if i in(1,N//2) else .16,cap=captions(b['say'],b.get('highlight')),mood=m,music={'low':.4,'deep':.5}.get(m,.6),fx=fx,shots=S))
    used=[k.split('_')[0] for k in P]
    if a.get('badge'):P['crest']=f"../badges/{a['badge']}.png"
    tags=a.get('hashtags') or '';tags=' '.join(tags) if isinstance(tags,list) else tags;tags=' '.join(dict.fromkeys('#'+z for z in re.findall(r'#?(\w+)',tags.lower())))
    return dict(slug=slug,photo_reel=True,one_voice=True,football=any(q['scene'] in BALL for l in L for q in l['shots']),max=35 if a.get('length')=='short' else 48,voice='my own voice' if mine else own(a) or (keep or {}).get('voice') or 'bm_george',mine=mine,mood='low',look='photo '+c,tail=.85,colors=dict(accent=c,key='#ffd23f'),photos={k:'photos/'+v.split('/')[-1] for k,v in P.items()},photo_files={k:v if '/' in v else 'photos/'+v for k,v in P.items()},style=dict(finish=dict(look='film',glow=.3,relief=.06,fringe=.15,pool=.12,warm=.25,vig=.35),cap='seam',punch=.04,ink='#ffffff',key='#ffffff',edge='#000000',y=962,grain=.09,mottle=0),lines=L,caption=a['caption'].strip()+'\n\n'+PIX.credits(used)+('\n\n'+tags if tags else ''),request=a)
def create_photo_reel(**a):
    e,B=check_photo(a)
    if e:raise Bad('Not started. Fix these and call create_photo_reel again with everything:\n- '+'\n- '.join(e))
    did=time.strftime('%Y%m%d-%H%M%S');a['photo_reel']=True;save(WORK/f'draft-{did}.json',a);I=PIX.index();o=['\nPHOTO CHECK. A photo may only stand for what it really shows. Wrong year, wrong shirt or wrong match? Change it, or use a drawn scene.']
    for i,b in enumerate(B,1):o+=[f"{i}. YOU SAY: {b['say']}\n   PHOTO: {I[q[f]]['file'][:80]} | taken {I[q[f]]['date'][:16] or 'date unknown'}" for q in shots(b) for f in('photo','photo2') if q.get(f)]
    for n,z in enumerate(ops(a),2):
        v,N,k=variant(a,z);o.append(f"\nOPENING {n} ({z.get('family','')}), replaces the first {'line' if k==1 else str(k)+' lines'}. Compare with its proof too:");o+=[f"   YOU SAY: {b.get('say')}\n   PROOF: {(proofs_of(a)[int(b['proof'])-1].get('sentence') if str(b.get('proof')).isdigit() and 0<int(b['proof'])<=len(proofs_of(a)) else 'none, so it must state no fact')}" for b in N]
    return review(a,B)+'\n'+'\n'.join(o)+f'\n\nNothing is being made yet. Fix anything that says more than its source. If every line and photo is right, show the user the full script and wait for a yes. Only after that yes, call confirm_reel with draft_id {did}.'
PHOTO_GUIDE=['\nPHOTO REEL (use create_photo_reel when the user asks for a reel about a real person, such as a footballer, singer or actor)',
 'Order: search_facts, then read_source several times with different words (childhood, injury, argument, trial, habit, nearly, refused). Collect 8 to 14 exact sentences. find_photos for the person, and for a home town or stadium. prepare_photos with the team or theme colour. create_photo_reel. Compare. Show the user the script and wait for a yes. confirm_reel. check_reel.',
 'Story of one person: 1 a shocking true fact or a bold opinion (5 to 10 words). 2 the next surprise, never a line about what this video is about. Then where they came from, what made them different, the hurdle, the comeback, the record, most surprising first. The last line closes the circle with the hook. Facts everybody knows are filler: the little-known ones make people stay.',
 'Comparison of two people: 1 the bold claim (5 to 7 words, proof 0). 2 admit that it sounds mad (up to 7 words, proof 0). 3 the strongest number, with both names on screen in a bars or table scene. 4 the doubt the viewer has now. 5 the other player\'s best point, told fairly and with proof. 6 to 9 the answer: numbers, then something numbers miss. Last: the winner the user supports, in one short line. Use photos of both people.',
 'Voice: ONE calm narrator from the first line to the last. Never ask for different voices or emotions. The feeling comes from the words, the pictures and the music. Mostly full, connected sentences, with short thoughts between them ("Fine, goals. But assists?"), so it sounds like the viewer\'s own mind.',
 'Limits: long = 10 to 13 beats, '+('96 to 126 words (short: 42 to 100), because the user\'s own voice reads at a calm pace.' if own({}) else '118 to 152 words.')+' A beat of up to 10 words needs 1 or 2 shots, a longer one 2 or 3, each with its own picture. NEVER show the same photo or drawn picture twice in a reel, or a photo from an earlier reel. At least 5 photos (short: 3), better one new photo for every shot. At least 9 different scenes (short: 6). Every number on screen must be in a proof sentence.',
 'Pictures: from_word says at which spoken word the picture changes, on_word at which word the big text lands. Transitions, sounds and captions are added for you. Text in big: 1 to 3 words.',
 'Best pictures: match photos in colour with the action scene, statistics from an official source with the table scene, and the badge with the crest scene when the user has one in the badges folder.','Sound: transition sounds are planned for you: a different one now and then, never on every cut. Every reel is saved twice: with everything, and with only the voice and transition sounds, for a track added in Instagram.','Photos: only free licences are offered and the credits go into the caption automatically. Use a photo only for what it shows. Be fair to real people: no insults, no rumours, no private life that is not in the source.',
 'PHOTO SCENES: '+'; '.join(f'{k}: {v}' for k,v in PSC.items())+'. These always need a photo: '+', '.join(sorted(NEEDP)),'MUSIC for a beat (optional): '+', '.join(PMOOD)]
EXP=dict(title='The story of (name)',length='long',color='blue',beats=[dict(say='(A shocking true fact in 5 to 10 words.)',highlight='shocking',proof=1,music='low',shots=[dict(scene='name',big='(NAME)',photo='p1'),dict(scene='wall',big='(ONE WORD)',from_word='true',on_word='fact')]),dict(say='(Where they came from, in one sentence.)',highlight='came from',proof=2,shots=[dict(scene='place',big='(HOME TOWN)',photo='p7')])],proofs=[dict(source_id='wiki:(Page title)',sentence='(exact sentence from read_source)')],caption='2 or 3 sentences and a question. The photo credits are added for you.',hashtags='#(topic) #(name)')
EXAMPLE=dict(title='Shakespeare put a clock in ancient Rome',beats=[dict(say='Shakespeare put a clock in ancient Rome.',highlight='clock',scene='spotlight',object='clock',pace='normal',proof=0),dict(say='Oops.',scene='crossed_out',object='pocket_watch',pace='slow',proof=0),dict(say='The killers stop to count the clock.',highlight='count',scene='crowd',object='dagger',object2='bell',pace='fast',proof=1),dict(say='But Rome had no clocks that strike.',highlight='no clocks',scene='room',object='tower',pace='fast',proof=0),dict(say='Real Romans used the sun.',highlight='sun',scene='landscape',object='temple',proof=0),dict(say='It gets better. He gave them hats.',highlight='hats',scene='row',object='hat',object2='top_hat',object3='hat',proof=2),dict(say='In ancient Rome!',scene='stamped',text='REALLY',object='helmet',pace='slow',proof=0)],ending=dict(say_a='So, was it a mistake?',label_a='Mistake',object_a='clock',say_b='Or genius?',label_b='Genius',object_b='quill'),proofs=[dict(source_id='book:1522',sentence='Peace! count the clock. CASSIUS. The clock hath stricken three.'),dict(source_id='book:1522',sentence="No, sir, their hats are pluck'd about their ears")],caption="There's a clock in Shakespeare's Julius Caesar and it strikes three. Mistake or genius? Tell me in the comments 👇",hashtags='#shakespeare #booktrivia #bookstagram')
def lessons():
    p=ROOT/'lessons.json'
    try:return json.loads(p.read_text()) if p.exists() else []
    except ValueError:return []
def save_lessons(opening,lessons_learned,about='',scores=''):
    L=[(str(q.get('weak','')).strip(),str(q.get('fix','')).strip()) for q in lessons_learned if isinstance(q,dict)];L=[q for q in L if all(q)]
    if len(L)<3:return 'NOT SAVED. Name at least 3 weak points, each with a fix. No video is perfect.'
    A=lessons()+[dict(about=about,opening=opening,scores=scores,points=[dict(weak=a,fix=b) for a,b in L])]
    (ROOT/'lessons.json').write_text(json.dumps(A[-12:],indent=1,ensure_ascii=False));return 'SAVED. The next reel must fix these.'
def lesson_text():
    A=lessons()[-3:]
    if not A:return []
    return ['\nLESSONS FROM YOUR LAST REELS. Fix them in this one:']+[f"- {q['weak']} -> {q['fix']}" for a in A for q in a['points']]+['Openings used last, choose another kind: '+', '.join(a['opening'] for a in A)]
def get_started():
    return '\n'.join(['ENGAGEMENT FIRST: the reel must make people stop, stay and send it. If the idea cannot, change the idea.']+lesson_text()+['HOW TO MAKE A REEL','1. Choose ONE surprising, true story about a book or author. 2. search_facts, then read_source, and read the real sentences. 3. create_reel. 4. Compare every line with its source, show the user the script, wait for a yes, then confirm_reel. 5. check_reel until it is finished. 6. Tell the user the file path and caption.',
    '\nSTORY SHAPE (7 to 9 beats, 40 to 62 words in all)','Beat 1 hook: a belief to overturn, a question or a surprise. Beat 2 turn: one to four words. Say "Wrong." only if beat 1 is a false belief. If beat 1 is true, say "True." or "But why?" Beats 3 to 7: one small new fact each, short spoken sentences of about 6 words. Collect the proof sentences first, then write only what they say. Last beat: the payoff. ending: a choice people answer in one word.',
    '\nRULES']+['- '+r for r in RULES['rules']]+['\nSCENES (a new one for every beat)']+[f'- {k}: {v}' for k,v in SCENES.items()]+['\nOBJECTS: '+', '.join(allobj()),'\nLOOKS: use "auto". It picks one not used lately. All: '+', '.join(LOOKS),'MOODS: auto, '+', '.join(MOODS),'pace: fast, normal or slow. Mix them, so the voice is never flat.',
    '\nBOOKS THE USER HAS READ (choose from these): '+(ROOT/'my-books.txt').read_text().replace('\n','; '),'\nPUBLIC DOMAIN TEXTS ALREADY SAVED: '+saved(),'\n'+list_reels(),'\nEXAMPLE of create_reel arguments (this story is already used, copy only the format; proof numbers point to the list in proofs):',json.dumps(EXAMPLE,ensure_ascii=False),'\nBOOK QUIZ (use create_quiz when the user asks for a quiz)','Five questions, each harder than the last. The voice reads the whole question, a 3-second timer runs, then the answer appears. Search and read the source first, and keep one sentence that contains each answer. Ask things with one clear short answer: a name, a number, a colour, a place. If the picture would show the answer, use object "question" and put the picture in reveal.','THEMES: '+'; '.join(f'{k}: {v}' for k,v in THEMES.items()),'ROOMS: '+'; '.join(f'{k}: {v}' for k,v in ROOMS.items()),'EXTRA OBJECTS for quizzes: '+', '.join(o for o in ALLOB if o not in OBJECTS)]+PHOTO_GUIDE+['EXAMPLE of create_photo_reel arguments, shortened to 2 beats:',json.dumps(EXP,ensure_ascii=False)])
# ---------- MCP
s=lambda d,**k:dict(type='string',description=d,**k);O=lambda p,r:dict(type='object',properties=p,required=r)
FEELS=['sad','tender','curious','excited','tense','awe','happy','warm']
beat=O(dict(say=s('What the voice says. 1 to 12 words.'),highlight=s('One or two words from say to colour in the caption.'),scene=s('Scene name.',enum=list(SCENES)),object=s('Object name from get_started.'),object2=s('Second object, for row, split and crowd.'),object3=s('Third object, for row.'),text=s('Short words or number shown in stamped, big_text, number and page.'),pace=s('Voice speed.',enum=['fast','normal','slow']),feel=s('Optional emotion in the voice.',enum=FEELS),proof=dict(type='integer',description='Number of the sentence in proofs that shows this beat is true, from 1. Use 0 only when the beat states no fact, such as Wrong.')),['say','scene','object','proof'])
shot=O(dict(scene=s('Photo scene.',enum=list(PSC)),big=s('1 to 3 huge words on screen, or a number'),tag=s('Small label, optional, such as: HE WAS 16'),photo=s('Photo id from prepare_photos, such as p3'),photo2=s('Second photo id, for spotlight'),from_word=s('Shots 2 and 3: the word in say at which this picture appears'),on_word=s('The word in say at which big lands'),rows=dict(type='array',description='For bars and table: [["First",253],["Second",249]]',items=dict(type='array',items={})),fx=dict(type='number',description='For action: where the person is, 0 = left, 1 = right'),fy=dict(type='number',description='For action: 0 = top, 1 = bottom'),zoom=dict(type='number',description='For action: 1 to 2, closer when the person is small'),whole=dict(type='boolean',description='For action: show all of a wide photo'),years=dict(type='array',description='For trophy: up to 3 years',items=dict(type='string')),color=s('For card',enum=['red','yellow']),flip=dict(type='boolean',description='For goal: overhead kick')),['scene'])
pbeat=O(dict(say=s('Spoken like the viewer\'s own thought. 2 to 22 words.'),highlight=s('One or two words from say to colour in the caption'),shots=dict(type='array',description='1 to 3 pictures',items=shot),music=s('Optional music for this beat',enum=PMOOD),proof=dict(type='integer',description='Number of the sentence in proofs that shows this beat is true, from 1. 0 only for a line that states no fact.')),['say','shots','proof'])
TOOLS=[('get_started','Call this first, once per conversation. Gives the rules, scenes, objects, the books to choose from and the reels already made.',O({},[]),get_started),
('search_facts','Search Wikipedia and free classic books for a story or fact.',O(dict(query=s('A few words, such as: Jane Austen first rejection')),['query']),search_facts),
('read_source','Read the exact sentences in a source. Use this before writing any fact.',O(dict(source_id=s('Copied from search_facts, such as book:1522 or wiki:Jane Austen. saved:NAME reads library/saved_NAME.txt, a page the user saved, such as official statistics'),find=s('A few words to find inside it')),['source_id','find']),read_source),
('create_reel','Submit the script. It is checked and comes back with a fact check and a draft_id. Then call confirm_reel.',O(dict(versions=s('Leave out. Only when the user asks: plain = without music, both = with music and without, music = only with music',enum=['plain','both','music']),title=s('Short title of the story'),voice=s('Leave out for the user\'s usual narrator. studio = a studio voice, only if the user asks',enum=['mine','studio']),beats=dict(type='array',items=beat,description='7 to 9 beats, in order'),ending=O(dict(say_a=s('First choice, spoken as a question'),label_a=s('One word'),object_a=s('Object name'),say_b=s('Second choice, spoken, such as: Or genius?'),label_b=s('One word'),object_b=s('Object name')),['say_a','label_a','object_a','say_b','label_b','object_b']),proofs=dict(type='array',description='2 to 6 exact sentences from read_source. Every fact in the script needs one.',items=O(dict(source_id=s('Source'),sentence=s('Exact sentence')),['source_id','sentence'])),caption=s('Instagram caption: 2 or 3 sentences and a question'),hashtags=s('8 to 12 hashtags in one string'),look=s('auto, or an art style',enum=['auto']+LOOKS),mood=s('auto, or a music mood',enum=['auto']+MOODS)),['title','beats','ending','proofs','caption']),create_reel),
('create_quiz','Submit a book quiz: 5 questions that get harder. It is checked and comes back with a draft_id. Then call confirm_reel.',O(dict(versions=s('Leave out. Only when the user asks: plain = without music, both = with music and without, music = only with music',enum=['plain','both','music']),title=s('Book or author, such as Sherlock Holmes'),voice=s('Leave out for the user\'s usual narrator. studio = a studio voice, only if the user asks',enum=['mine','studio']),subtitle=s('Such as: The Baker Street quiz'),theme=s('Look',enum=list(THEMES)),hard=dict(type='boolean',description='true for a quiz that starts tricky'),cover_object=s('Object for the opening picture'),questions=dict(type='array',description='Exactly 5, easiest first',items=O(dict(question=s('3 to 8 words, ends with ?'),answer=s('Short answer'),room=s('Background',enum=list(ROOMS)),object=s('Object shown while people think. It must not show the answer'),reveal=s('Object it turns into when the answer appears'),proof=dict(type='integer',description='Number of the sentence in proofs that contains the answer')),['question','answer','room','object','proof'])),proofs=dict(type='array',description='Exact sentences from read_source',items=O(dict(source_id=s('Source'),sentence=s('Exact sentence')),['source_id','sentence'])),caption=s('2 or 3 sentences. Ask people to comment their score'),hashtags=s('8 to 12 hashtags in one string')),['title','theme','questions','proofs','caption']),create_quiz),
('find_photos','Find free, legal photos of a real person or place on Wikimedia Commons and Flickr, with date, author and licence.',O(dict(name=s('Exact name, such as Ella Fitzgerald or Carnegie Hall'),about=s('Words that should come first, such as: 1954 concert')),['name']),find_photos),
('prepare_photos','Download up to 6 photos, remove the background and keep only one colour. Use the same color as in create_photo_reel.',O(dict(ids=dict(type='array',items=dict(type='string'),description='Photo ids from find_photos'),color_name=s('Team or theme colour, such as red')),['ids']),prepare_photos),
('create_photo_reel','Submit a reel about a real person, told with photos and one narrator. It is checked and comes back with a fact check, a photo check and a draft_id. Then call confirm_reel.',O(dict(versions=s('Leave out. Only when the user asks: plain = without music, both = with music and without, music = only with music',enum=['plain','both','music']),title=s('Short title'),length=s('long = 40 to 48 seconds, 118 to 152 words (96 to 126 when my-voice.json has a service), 10 to 13 beats. short = 15 to 35 seconds, 50 to 92 words (42 to 100), 6 to 13 beats',enum=['long','short']),color=s('Team or theme colour, the same as in prepare_photos'),badge=s('Optional: name of a club badge in the badges folder. It appears in table, crest, words and finale'),pronounce=dict(type='object',description='Foreign or difficult names and how they sound in plain English letters, such as {"Siobhan":"Shivawn"}. The captions keep the real spelling'),voice=s('Leave out to use my-voice.json when it is set up',enum=['mine','studio']),beats=dict(type='array',items=pbeat),openings=dict(type='array',description='Football reels: 2 extra openings of different kinds, for testing as trial reels. The rest of the reel stays the same. Each replaces the first 1 or 2 beats and must lead naturally into the next beat',items=O(dict(family=s('Kind of opening, such as: blind test'),beats=dict(type='array',items=pbeat,description='1 or 2 beats'),replaces=dict(type='integer',description='How many of the first beats it replaces: 1 or 2')),['family','beats','replaces'])),proofs=dict(type='array',description='Exact sentences from read_source',items=O(dict(source_id=s('Source'),sentence=s('Exact sentence')),['source_id','sentence'])),caption=s('2 or 3 sentences and a question. Photo credits are added for you'),hashtags=s('5 to 12 hashtags in one string')),['title','length','color','beats','proofs','caption']),create_photo_reel),
('confirm_reel','Make the video: voice, pictures, music, saved on this Mac. Only after the user has read the script and said yes.',O(dict(draft_id=s('From create_reel')),['draft_id']),confirm_reel),
('check_reel','See whether a reel is finished. Waits up to 40 seconds. Call again while it is still working.',O(dict(reel_id=s('From create_reel')),['reel_id']),check_reel),
('change_reel','Change one beat, the ending or the caption of a reel and make it again.',O(dict(reel_id=s('The reel'),beat=dict(type='integer',description='Beat number, from 1'),changes=dict(type='object',description='Only the beat fields to change, such as {"scene":"night"}'),ending=dict(type='object',description='Only the ending fields to change'),caption=s('New caption'),pronounce=dict(type='object',description='Photo reels: how a name sounds, such as {"Siobhan":"Shivawn"}')),['reel_id']),change_reel),
('save_lessons','After every finished reel: save what was weak and how to fix it. The next reel starts from these lessons.',O(dict(opening=s('Kind of opening used, such as: head to head'),lessons_learned=dict(type='array',description='At least 3',items=O(dict(weak=s('What was weak, and where'),fix=s('How the next reel fixes it')),['weak','fix'])),about=s('Title of the reel'),scores=s('Such as: stop 7, stay 6, send 5, clear 8')),['opening','lessons_learned']),save_lessons),
('list_reels','List the reels already made.',O({},[]),list_reels),
('add_object','Draw a new object from simple shapes when the list has nothing suitable. Never draw a person or a face.',O(dict(name=s('Short name'),shapes=dict(type='array',description='Drawn in order inside -250..250, y grows downward, standing things rest on y=250. circle{x,y,r} oval{x,y,w,h} box{x,y,w,h: x,y is the top left} shape{points:[[x,y],...]} line{points,width}. color: dark, main, accent, second, light',items=dict(type='object',properties=dict(kind=s('Shape',enum=['circle','oval','box','shape','line']),color=s('Colour',enum=['dark','main','accent','second','light'])),required=['kind']))),['name','shapes']),add_object)]
def handle(m):
    k,P=m.get('method'),m.get('params') or {}
    if k=='initialize':return dict(protocolVersion=P.get('protocolVersion','2025-06-18'),capabilities=dict(tools={}),serverInfo=dict(name='reel-studio',version='1.3.0'),instructions='Call get_started first.')
    if k=='ping':return {}
    if k=='tools/list':return dict(tools=[dict(name=n,description=d,inputSchema=i) for n,d,i,_ in TOOLS])
    if k=='tools/call':
        f=next((f for n,_,_,f in TOOLS if n==P.get('name')),None)
        try:
            if not f:raise Bad('No such tool.')
            return dict(content=[dict(type='text',text=f(**(P.get('arguments') or {})))])
        except Bad as e:return dict(content=[dict(type='text',text=str(e))],isError=True)
        except Exception as e:
            print(repr(e),file=sys.stderr);return dict(content=[dict(type='text',text=f'Wrong arguments: {type(e).__name__}: {e}')],isError=True)
    raise KeyError(k)
if __name__=='__main__':
    for line in sys.stdin:
        try:m=json.loads(line)
        except Exception:continue
        if 'id' not in m:continue
        try:r=dict(jsonrpc='2.0',id=m['id'],result=handle(m))
        except KeyError:r=dict(jsonrpc='2.0',id=m['id'],error=dict(code=-32601,message='Method not found'))
        sys.stdout.write(json.dumps(r,ensure_ascii=False)+'\n');sys.stdout.flush()
