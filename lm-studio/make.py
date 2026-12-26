#!/usr/bin/env python3
"""Runs one reel from story.json to a finished folder in My Reels. Started by server.py; can be run by hand: make.py work/<reel_id>"""
import datetime,json,os,re,shutil,subprocess as sp,sys,time
from pathlib import Path
D=Path(sys.argv[1]).resolve();ROOT=Path(__file__).resolve().parent;LIB=os.environ.setdefault('LIB',os.path.expanduser('~/lemo-opuscar'));PY=LIB+'/.venv/bin/python';ST=ROOT/'kit/story.py'
def status(state,stage='',message=''):
    q=D/'status.tmp';q.write_text(json.dumps(dict(state=state,stage=stage,message=message,at=time.time())));q.replace(D/'status.json')
def voice():
    if any(l.get('answer') for l in J['lines']):   # a quiz: story.py fits the reading speed, so the full 3 seconds always stay
        r=sp.run([sys.executable,str(ST),'voice',str(D)],capture_output=True,text=True);print(r.stdout,r.stderr[-800:],flush=True)
        if r.returncode:raise RuntimeError('The voice step failed: '+(r.stderr or r.stdout)[-300:])
        J.update(json.load(open(D/'story.json')));return json.load(open(D/'vo/words.json'))[-1]['end']+J['tail']
    r=sp.run([PY,str(ROOT/'kit/voice.py'),str(D)],cwd=LIB,capture_output=True,text=True);print(r.stdout,r.stderr[-800:],flush=True)
    if r.returncode:raise RuntimeError('The voice step failed: '+r.stderr[-300:])
    return json.load(open(D/'vo/words.json'))[-1]['end']+J['tail']
try:
    J=json.load(open(D/'story.json'));status('working','recording the voice');d=voice()
    quiz=any(l.get('answer') for l in J['lines'])
    if quiz and d>30:status('failed',message='The questions are too long to read aloud in 30 seconds. Shorten each one to 7 words or fewer and call create_quiz again.');sys.exit()
    if not quiz and (d>29.8 or d<15.2):
        k=min(1.1,d/29) if d>29.8 else max(.93,d/15.8)
        for l in J['lines']:l['speed']=round(l['speed']*k,3);l['gap']=round(l['gap']/k**3,3)
        json.dump(J,open(D/'story.json','w'),indent=1,ensure_ascii=False);d=voice()
    if d>30:status('failed',message=f'The narration is {d:.0f} seconds and the limit is 30. Remove about {int((d-28)*2.4)+2} words and call create_reel again.');sys.exit()
    if d<15:status('failed',message=f'The narration is only {d:.0f} seconds. Add one or two beats and call create_reel again.');sys.exit()
    # join captions that would flash by too quickly to read
    W=json.load(open(D/'vo/words.json'));changed=False
    for l,w in zip(J['lines'],W):
        if not l.get('cap'):continue
        C=l['cap'].split('|');i=0
        while len(C)>1 and i<len(C):
            k=sum(len(c.split()) for c in C[:i]);n=len(C[i].split());T=w['words']
            if sum(len(c.split()) for c in C)!=len(T):break
            t=(T[k+n][1] if k+n<len(T) else T[-1][2])-T[k][1]
            if t<.34:
                j=i+1 if i+1<len(C) else i-1;a,b=min(i,j),max(i,j)
                if len((C[a]+C[b]).replace('*',''))<=30:C[a:b+1]=[C[a]+' '+C[b]];changed=True;i=a;continue
            i+=1
        l['cap']=w['cap']='|'.join(C)
    if changed:json.dump(J,open(D/'story.json','w'),indent=1,ensure_ascii=False);json.dump(W,open(D/'vo/words.json','w'),ensure_ascii=False)
    status('working','drawing the pictures and mixing the music')
    r=sp.run([sys.executable,str(ST),'build',str(D),'--keep-voice'],capture_output=True,text=True);print(r.stdout,r.stderr,flush=True);mp4=D/(J['slug']+'.mp4')
    if r.returncode or not mp4.exists():raise RuntimeError('The drawing step failed: '+(r.stderr or r.stdout)[-300:])
    checks=re.findall(r'^(PASS|FAIL) ([^:]+): (.*)$',r.stdout,re.M);bad=[f'{n}: {x}' for v,n,x in checks if v=='FAIL']
    A=J['request'];F=ROOT/'My Reels'/f"{datetime.date.today()} {re.sub(r'[^\w ,-]','',A['title'])[:60].strip()}";F.mkdir(parents=True,exist_ok=True);out=F/(J['slug']+'.mp4');shutil.move(mp4,out)
    (F/'caption.txt').write_text(J['caption']+'\n');(F/'script and sources.txt').write_text('SCRIPT\n'+'\n'.join(l['say']+(' -> '+l['answer'] if l.get('answer') else '') for l in J['lines'])+'\n\nPROOF\n'+'\n'.join(f"{p['source_id']}: \"{p['sentence']}\"" for p in A['proofs'])+'\n\nCHECKS\n'+'\n'.join(' '.join((v,n+':',x)) for v,n,x in checks)+'\n')
    sp.run(['ffmpeg','-v','error','-y','-ss','1.5','-i',str(out),'-frames:v','1','-q:v','2',str(F/'cover.jpg')])
    p=ROOT/'made.json';M=[m for m in (json.load(open(p)) if p.exists() else []) if m.get('id')!=D.name];M.append(dict(title=A['title'],id=D.name,look=J['look'],mood=J['mood'],voice=J['voice'],file=str(out),made=str(datetime.date.today()),**({'questions':[q['question'] for q in A['questions']]} if A.get('questions') else {})));p.write_text(json.dumps(M,indent=1,ensure_ascii=False))
    status('done',message=f"FINISHED ({d:.0f} seconds). Saved on this Mac:\n{out}\nThe caption is in caption.txt beside it.\n"+('All checks passed.' if not bad else 'Checks that need attention:\n- '+'\n- '.join(bad))+'\nTell the user the file path, the caption, and to watch it once before posting.')
except SystemExit:raise
except Exception as e:status('failed',message=f'{e}\nFull log: {D/"log.txt"}')
