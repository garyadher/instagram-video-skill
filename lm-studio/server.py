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
FX_S={'sea':'splash','storm':'rumble','fire':'fire','crossed_out':'hit','stamped':'hit','big_text':'hit','number':'tick','falling':'whoosh','page':'pen','mystery':'sting','path':'tick','split':'whoosh','night':'wind'}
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
    m=re.match(r'\s*(book|wiki)\s*:\s*(.+?)\s*$',sid or '')
    if not m:raise Bad('source_id must look like "book:1522" or "wiki:Jane Austen". Copy it from search_facts.')
    kind,k=m[1],m[2]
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
def unsupported(line,proof,extra='',strict_first=True):
    P=norm(proof+' '+extra);W=set(P.split());num,names=claims(line);D=dict(zip('two three four five six seven eight nine ten eleven twelve'.split(),map(str,range(2,13))));first=re.findall(r"[A-Za-z']+",line)[:1]
    bad=[n for n in num if n not in W and D.get(n) not in W and not(n.isdigit() and n in P.replace(' ',''))];starts={re.sub(r"'s?$",'',z).lower() for z in re.findall(r"(?:^|[.!?:]\s+)[\"“]?([A-Z][A-Za-z']+)",line)}
    return bad+[n for n in names if n not in W and n+'s' not in W and n.rstrip('s') not in W and (n not in starts or n in MONTH or (strict_first and len(n)>4 and n not in ENGLISH and n.rstrip('s') not in ENGLISH))]
try:ENGLISH={z.strip() for z in open('/usr/share/dict/words') if z[0].islower()}
except OSError:ENGLISH=set()
def proofs_of(a):return [p for p in aslist(a.get('proofs') or []) if isinstance(p,dict)]
def factcheck(a,good,E):
    e=[];PR=proofs_of(a);every=' '.join(str(p.get('sentence'))+' '+str(p.get('source_id')) for p in PR);LISTED=(ROOT/'my-books.txt').read_text();full=''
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
def story(a,B,E,keep=None):
    look=(keep or {}).get('look') or (a['look'] if a.get('look') in LOOKS else rotate(LOOKS,'look',9));mood=a['mood'] if a.get('mood') in MOODS else (keep or {}).get('mood') or rotate(MOODS,'mood',4);voice=(keep or {}).get('voice') or rotate(VOICES,'voice',5)
    slug=re.sub(r'[^a-z0-9]+','-',a['title'].lower()).strip('-')[:40] or 'reel';L=[];pit=[.3,-.6,.5,-.3,.7,-.8,.2]
    Y=lambda s:re.sub(r'\b(1[1-9]|20)\d\d\b(?!,)',lambda m:year(m) if int(m[0])<2000 else m[0],s)
    for i,b in enumerate(B):
        pace={'fast':1.18,'slow':1.0}.get(b.get('pace'),1.1)+.015*(i%3);sc,ob=b['scene'],b.get('object') or {'sea':'ship','page':'quill','mystery':'question','bookshelf':'book'}[b['scene']]
        fx=[[FX_S.get(sc) or FX_O.get(ob,'whoosh' if i%2 else 'pop'),0]]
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
    return dict(slug=slug,voice=voice,mood=mood,tail=1.4,look=look,style=dict(cap=c,**STYLE[c],mottle=.3 if look=='mosaic' else .7,grain=.12),lines=L,caption=a['caption'].strip()+('\n\n'+tags if tags else ''),request=a)
def start(rid,J):
    D=WORK/rid;D.mkdir(exist_ok=True);save(D/'story.json',J);save(D/'status.json',dict(state='working',stage='starting',at=time.time()))
    env={**os.environ,'HF_HUB_OFFLINE':'1','PATH':'/opt/homebrew/bin:/usr/local/bin:'+os.environ.get('PATH','/usr/bin:/bin')}
    subprocess.Popen([sys.executable,str(ROOT/'make.py'),str(D)],stdin=subprocess.DEVNULL,stdout=open(D/'log.txt','w'),stderr=subprocess.STDOUT,start_new_session=True,env=env)
def create_reel(**a):
    e,B,E=check(a)
    if e:raise Bad('Not started. Fix these and call create_reel again with the full script:\n- '+'\n- '.join(e))
    did=time.strftime('%Y%m%d-%H%M%S');save(WORK/f'draft-{did}.json',a)
    return review(a,B)+f'\n\nNothing is being made yet. If any line says more than its source, call create_reel again with it corrected. Only if every line is right, call confirm_reel with draft_id {did}.'
def confirm_reel(draft_id):
    p=WORK/f'draft-{re.sub(r"[^0-9-]","",str(draft_id))}.json'
    if not p.exists():raise Bad('No such draft_id, or it was already used. Call create_reel first.')
    a=load(p,{});quiz=bool(a.get('questions'))
    if quiz:e,B=check_quiz(a)
    else:e,B,E=check(a)
    if e:raise Bad('Not started:\n- '+'\n- '.join(e))
    J=quiz_story(a,B) if quiz else story(a,B,E);rid=time.strftime('%Y%m%d-%H%M%S-')+J['slug'];start(rid,J);p.unlink()
    return f"Started. reel_id: {rid}\nLook: {J['look']}, music: {J['mood']}, voice: {J['voice']}. It takes about 1 to 3 minutes. Now call check_reel with this reel_id."
def change_reel(reel_id,beat=None,changes=None,ending=None,caption=None):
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
    voice=(keep or {}).get('voice') or rotate(['bm_george','bf_emma','bm_fable','bf_isabella','bm_lewis'],'voice',4);slug=re.sub(r'[^a-z0-9]+','-',(a['title']+' quiz '+(a.get('subtitle') or '')).lower()).strip('-')[:44];th=a['theme'];n=len(load(MADE,[]));lv=HARD if a.get('hard') in(True,'true') else LEVELS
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
    return dict(slug=slug,voice=voice,mood=QMOOD[th],key=n%3,tail=.55,look='quiz-'+th,quiz=dict(theme=th,title=a['title'].strip().upper(),sub=(a.get('subtitle') or 'THE BOOK QUIZ').upper(),hook=['Only true fans','get number 5'],room=Q[0]['room'],object=a.get('cover_object') if a.get('cover_object') in ALLOB else 'open_book',next='Send this to a real fan',mix=n%6,tone=1+n%5),style=dict(cap='serif',mottle=.6,grain=.12,punch=.05),lines=L,caption=a['caption'].strip()+('\n\n'+tags if tags else ''),request=a)
def create_quiz(**a):
    e,Q=check_quiz(a)
    if e:raise Bad('Not started. Fix these and call create_quiz again with everything:\n- '+'\n- '.join(e))
    did=time.strftime('%Y%m%d-%H%M%S');save(WORK/f'draft-{did}.json',a);PR=proofs_of(a)
    return 'FACT CHECK. Read each one as a strict editor. The sentence must really give this answer, and no other answer may also be right.\n'+'\n'.join(f'{i}. {q["question"]} -> {q["answer"]}\n   SOURCE SAYS: {PR[int(q["proof"])-1]["sentence"]}' for i,q in enumerate(Q,1))+f'\n\nIs each question harder than the one before? If anything is wrong, call create_quiz again. If all is right, call confirm_reel with draft_id {did}.'
EXAMPLE=dict(title='Shakespeare put a clock in ancient Rome',beats=[dict(say='Shakespeare put a clock in ancient Rome.',highlight='clock',scene='spotlight',object='clock',pace='normal',proof=0),dict(say='Oops.',scene='crossed_out',object='pocket_watch',pace='slow',proof=0),dict(say='The killers stop to count the clock.',highlight='count',scene='crowd',object='dagger',object2='bell',pace='fast',proof=1),dict(say='But Rome had no clocks that strike.',highlight='no clocks',scene='room',object='tower',pace='fast',proof=0),dict(say='Real Romans used the sun.',highlight='sun',scene='landscape',object='temple',proof=0),dict(say='It gets better. He gave them hats.',highlight='hats',scene='row',object='hat',object2='top_hat',object3='hat',proof=2),dict(say='In ancient Rome!',scene='stamped',text='REALLY',object='helmet',pace='slow',proof=0)],ending=dict(say_a='So, was it a mistake?',label_a='Mistake',object_a='clock',say_b='Or genius?',label_b='Genius',object_b='quill'),proofs=[dict(source_id='book:1522',sentence='Peace! count the clock. CASSIUS. The clock hath stricken three.'),dict(source_id='book:1522',sentence="No, sir, their hats are pluck'd about their ears")],caption="There's a clock in Shakespeare's Julius Caesar and it strikes three. Mistake or genius? Tell me in the comments 👇",hashtags='#shakespeare #booktrivia #bookstagram')
def get_started():
    return '\n'.join(['HOW TO MAKE A REEL','1. Choose ONE surprising, true story about a book or author. 2. search_facts, then read_source, and read the real sentences. 3. create_reel. 4. Compare every line with its source, then confirm_reel. 5. check_reel until it is finished. 6. Tell the user the file path and caption.',
    '\nSTORY SHAPE (7 to 9 beats, 40 to 62 words in all)','Beat 1 hook: a belief to overturn, a question or a surprise. Beat 2 turn: one to four words. Say "Wrong." only if beat 1 is a false belief. If beat 1 is true, say "True." or "But why?" Beats 3 to 7: one small new fact each, short spoken sentences of about 6 words. Collect the proof sentences first, then write only what they say. Last beat: the payoff. ending: a choice people answer in one word.',
    '\nRULES']+['- '+r for r in RULES['rules']]+['\nSCENES (a new one for every beat)']+[f'- {k}: {v}' for k,v in SCENES.items()]+['\nOBJECTS: '+', '.join(allobj()),'\nLOOKS: use "auto". It picks one not used lately. All: '+', '.join(LOOKS),'MOODS: auto, '+', '.join(MOODS),'pace: fast, normal or slow. Mix them, so the voice is never flat.',
    '\nBOOKS THE USER HAS READ (choose from these): '+(ROOT/'my-books.txt').read_text().replace('\n','; '),'\nPUBLIC DOMAIN TEXTS ALREADY SAVED: '+saved(),'\n'+list_reels(),'\nEXAMPLE of create_reel arguments (this story is already used, copy only the format; proof numbers point to the list in proofs):',json.dumps(EXAMPLE,ensure_ascii=False),'\nBOOK QUIZ (use create_quiz when the user asks for a quiz)','Five questions, each harder than the last. The voice reads the whole question, a 3-second timer runs, then the answer appears. Search and read the source first, and keep one sentence that contains each answer. Ask things with one clear short answer: a name, a number, a colour, a place. If the picture would show the answer, use object "question" and put the picture in reveal.','THEMES: '+'; '.join(f'{k}: {v}' for k,v in THEMES.items()),'ROOMS: '+'; '.join(f'{k}: {v}' for k,v in ROOMS.items()),'EXTRA OBJECTS for quizzes: '+', '.join(o for o in ALLOB if o not in OBJECTS)])
# ---------- MCP
s=lambda d,**k:dict(type='string',description=d,**k);O=lambda p,r:dict(type='object',properties=p,required=r)
FEELS=['sad','tender','curious','excited','tense','awe','happy','warm']
beat=O(dict(say=s('What the voice says. 1 to 12 words.'),highlight=s('One or two words from say to colour in the caption.'),scene=s('Scene name.',enum=list(SCENES)),object=s('Object name from get_started.'),object2=s('Second object, for row, split and crowd.'),object3=s('Third object, for row.'),text=s('Short words or number shown in stamped, big_text, number and page.'),pace=s('Voice speed.',enum=['fast','normal','slow']),feel=s('Optional emotion in the voice.',enum=FEELS),proof=dict(type='integer',description='Number of the sentence in proofs that shows this beat is true, from 1. Use 0 only when the beat states no fact, such as Wrong.')),['say','scene','object','proof'])
TOOLS=[('get_started','Call this first, once per conversation. Gives the rules, scenes, objects, the books to choose from and the reels already made.',O({},[]),get_started),
('search_facts','Search Wikipedia and free classic books for a story or fact.',O(dict(query=s('A few words, such as: Jane Austen first rejection')),['query']),search_facts),
('read_source','Read the exact sentences in a source. Use this before writing any fact.',O(dict(source_id=s('Copied from search_facts, such as book:1522 or wiki:Jane Austen'),find=s('A few words to find inside it')),['source_id','find']),read_source),
('create_reel','Submit the script. It is checked and comes back with a fact check and a draft_id. Then call confirm_reel.',O(dict(title=s('Short title of the story'),beats=dict(type='array',items=beat,description='7 to 9 beats, in order'),ending=O(dict(say_a=s('First choice, spoken as a question'),label_a=s('One word'),object_a=s('Object name'),say_b=s('Second choice, spoken, such as: Or genius?'),label_b=s('One word'),object_b=s('Object name')),['say_a','label_a','object_a','say_b','label_b','object_b']),proofs=dict(type='array',description='2 to 6 exact sentences from read_source. Every fact in the script needs one.',items=O(dict(source_id=s('Source'),sentence=s('Exact sentence')),['source_id','sentence'])),caption=s('Instagram caption: 2 or 3 sentences and a question'),hashtags=s('8 to 12 hashtags in one string'),look=s('auto, or an art style',enum=['auto']+LOOKS),mood=s('auto, or a music mood',enum=['auto']+MOODS)),['title','beats','ending','proofs','caption']),create_reel),
('create_quiz','Submit a book quiz: 5 questions that get harder. It is checked and comes back with a draft_id. Then call confirm_reel.',O(dict(title=s('Book or author, such as Sherlock Holmes'),subtitle=s('Such as: The Baker Street quiz'),theme=s('Look',enum=list(THEMES)),hard=dict(type='boolean',description='true for a quiz that starts tricky'),cover_object=s('Object for the opening picture'),questions=dict(type='array',description='Exactly 5, easiest first',items=O(dict(question=s('3 to 8 words, ends with ?'),answer=s('Short answer'),room=s('Background',enum=list(ROOMS)),object=s('Object shown while people think. It must not show the answer'),reveal=s('Object it turns into when the answer appears'),proof=dict(type='integer',description='Number of the sentence in proofs that contains the answer')),['question','answer','room','object','proof'])),proofs=dict(type='array',description='Exact sentences from read_source',items=O(dict(source_id=s('Source'),sentence=s('Exact sentence')),['source_id','sentence'])),caption=s('2 or 3 sentences. Ask people to comment their score'),hashtags=s('8 to 12 hashtags in one string')),['title','theme','questions','proofs','caption']),create_quiz),
('confirm_reel','Make the video: voice, pictures, music, saved on this Mac. Only after you have compared every line with its source.',O(dict(draft_id=s('From create_reel')),['draft_id']),confirm_reel),
('check_reel','See whether a reel is finished. Waits up to 40 seconds. Call again while it is still working.',O(dict(reel_id=s('From create_reel')),['reel_id']),check_reel),
('change_reel','Change one beat, the ending or the caption of a reel and make it again.',O(dict(reel_id=s('The reel'),beat=dict(type='integer',description='Beat number, from 1'),changes=dict(type='object',description='Only the beat fields to change, such as {"scene":"night"}'),ending=dict(type='object',description='Only the ending fields to change'),caption=s('New caption')),['reel_id']),change_reel),
('list_reels','List the reels already made.',O({},[]),list_reels),
('add_object','Draw a new object from simple shapes when the list has nothing suitable. Never draw a person or a face.',O(dict(name=s('Short name'),shapes=dict(type='array',description='Drawn in order inside -250..250, y grows downward, standing things rest on y=250. circle{x,y,r} oval{x,y,w,h} box{x,y,w,h: x,y is the top left} shape{points:[[x,y],...]} line{points,width}. color: dark, main, accent, second, light',items=dict(type='object',properties=dict(kind=s('Shape',enum=['circle','oval','box','shape','line']),color=s('Colour',enum=['dark','main','accent','second','light'])),required=['kind']))),['name','shapes']),add_object)]
def handle(m):
    k,P=m.get('method'),m.get('params') or {}
    if k=='initialize':return dict(protocolVersion=P.get('protocolVersion','2025-06-18'),capabilities=dict(tools={}),serverInfo=dict(name='reel-studio',version='1.1.0'),instructions='Call get_started first.')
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
