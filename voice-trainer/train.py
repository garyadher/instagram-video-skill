"""train.py <voice folder> [rounds] : trains the voice in lines.json. Runs on its own; writes progress to training.json
Based on the fine-tuning example of Qwen3-TTS (Copyright 2026 The Alibaba Qwen team, Apache License 2.0), changed: the text goes through text_projection
as it does when speaking; each step learns the next sound, not the one after; the fine-detail part sees the state that comes before its sound."""
import json,os,random,shutil,sys,time
from pathlib import Path
import librosa,torch,torch.nn.functional as F
from qwen_tts import Qwen3TTSModel
from qwen_tts.core.models.modeling_qwen3_tts import mel_spectrogram
from safetensors.torch import save_file
HOME=Path(sys.argv[1]);ROUNDS=int(sys.argv[2]) if len(sys.argv)>2 else 5;SRC=Path(os.environ['VOICE_MODEL']);LR=1e-5;T0=time.time()
def tell(**k):t=HOME/'training.tmp';t.write_text(json.dumps(dict(pid=os.getpid(),seconds=round(time.time()-T0),**k)));os.replace(t,HOME/'training.json')
def main():
    tell(state='loading',done=0);torch.manual_seed(0);random.seed(0);dev='cuda:0' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu'
    q=Qwen3TTSModel.from_pretrained(str(SRC),torch_dtype=torch.float32,attn_implementation='sdpa',device_map=dev);m=q.model;tk=m.talker;C=m.config;tc=C.talker_config
    L=json.load(open(HOME/'lines.json'));wav=lambda l:librosa.load(str(HOME/'lines'/l['file']),sr=24000,mono=True)[0]
    for i in range(0,len(L),16):
        for l,c in zip(L[i:i+16],m.speech_tokenizer.encode([wav(l) for l in L[i:i+16]],sr=24000).audio_codes):l['codes']=c.cpu().long()
        tell(state='listening',done=round(.1*(i+16)/len(L),3))
    for l in L:l['ids']=q.processor(text=f"<|im_start|>assistant\n{l['text']}<|im_end|>\n<|im_start|>assistant\n",return_tensors='pt')['input_ids'].reshape(-1)[:-5]
    held=[l for l in L if l.get('held')];tr=[l for l in L if not l.get('held')];refs=sorted(tr,key=lambda l:abs(l['seconds']-7))[:8]
    with torch.no_grad():
        mel=lambda a:mel_spectrogram(torch.from_numpy(a).unsqueeze(0),n_fft=1024,num_mels=128,sampling_rate=24000,hop_size=256,win_size=1024,fmin=0,fmax=12000).transpose(1,2)
        SPK=torch.cat([m.speaker_encoder(mel(wav(l)).to(dev)) for l in refs]).mean(0,keepdim=True)
    def batch(B):
        n=max(len(l['ids'])+len(l['codes']) for l in B)+8;b=len(B);tx=torch.zeros(b,n,dtype=torch.long);au=tx.clone();cd=torch.zeros(b,n,16,dtype=torch.long);y=torch.full((b,n),-100);tm=torch.zeros(b,n,dtype=torch.bool);am=tm.clone();cm=tm.clone()
        for i,l in enumerate(B):
            t,c=l['ids'],l['codes'];a,z=len(t),len(c);s=8+a-1;e=s+z
            tx[i,:3]=t[:3];tx[i,3:7]=C.tts_pad_token_id;tx[i,7]=C.tts_bos_token_id;tx[i,8:s-2]=t[3:];tx[i,s-2]=C.tts_eos_token_id;tx[i,s-1:e+1]=C.tts_pad_token_id;tm[i,:e+1]=True
            au[i,3:8]=torch.tensor([tc.codec_nothink_id,tc.codec_think_bos_id,tc.codec_think_eos_id,0,tc.codec_pad_id]);au[i,8:s-1]=tc.codec_pad_id;au[i,s-1]=tc.codec_bos_id;au[i,s:e]=c[:,0];au[i,e]=tc.codec_eos_token_id
            am[i,3:e+1]=True;am[i,6]=False;y[i,s:e]=c[:,0];y[i,e]=tc.codec_eos_token_id;cd[i,s:e]=c;cm[i,s:e]=True
        return [v.to(dev) for v in(tx,au,cd,y,tm,am,cm)]
    def loss(B):
        tx,au,cd,y,tm,am,cm=batch(B);e=tk.text_projection(tk.model.text_embedding(tx))*tm[...,None];ce=tk.model.codec_embedding(au)*am[...,None];e=e+torch.cat([ce[:,:6],SPK.expand(len(tx),1,-1),ce[:,7:]],1)
        for i in range(1,16):e=e+tk.code_predictor.get_input_embeddings()[i-1](cd[:,:,i])*cm[...,None]
        o=tk(inputs_embeds=e[:,:-1],attention_mask=tm[:,:-1].long(),output_hidden_states=True);g=o.logits.float();a=F.cross_entropy(g.reshape(-1,g.shape[-1]),y[:,1:].reshape(-1),ignore_index=-100)
        s,_=tk.forward_sub_talker_finetune(cd[cm],o.hidden_states[0][-1][cm[:,1:]]);return a+.3*F.cross_entropy(s.float().reshape(-1,s.shape[-1]),cd[cm][:,1:].reshape(-1))
    for n,p in m.named_parameters():p.requires_grad=n.startswith('talker.') and 'text_embedding' not in n
    P=[p for p in m.parameters() if p.requires_grad];opt=torch.optim.AdamW(P,lr=LR,weight_decay=.01);spe=(len(tr)+1)//2;N=max(1,ROUNDS*spe//2);st=0;H=[];cuda=dev.startswith('cuda')
    for e in range(ROUNDS):
        m.train();random.shuffle(tr);S=[]
        for s in range(spe):
            with torch.autocast('cuda',torch.bfloat16,enabled=cuda):l=loss(tr[s*2:s*2+2])/2
            if not torch.isfinite(l):sys.exit('The training became unstable and was stopped.')
            l.backward();S.append(float(l)*2)
            if (s+1)%2==0 or s==spe-1:
                st+=1
                for g in opt.param_groups:g['lr']=LR*min(1,st/5)*max(.1,1-st/(N+1))
                torch.nn.utils.clip_grad_norm_(P,1.);opt.step();opt.zero_grad(set_to_none=True)
            if s%4==0:tell(state='training',round=e+1,rounds=ROUNDS,done=round(.1+.85*(e+(s+1)/spe)/ROUNDS,3))
        m.eval()
        with torch.no_grad():h=sum(float(loss([l])) for l in held)/max(1,len(held))
        H.append(dict(round=e+1,training=round(sum(S)/len(S),3),held_back=round(h,3)));print(H[-1],flush=True)
    tell(state='saving',done=.96);out=HOME/'trained.new';shutil.rmtree(out,ignore_errors=True)
    def link(a,b):
        try:os.link(os.path.realpath(a),b)   # no second copy on disk where that is possible
        except OSError:shutil.copyfile(a,b)
    shutil.copytree(SRC,out,ignore=lambda d,f:[x for x in f if x.startswith('.') or (Path(d)==SRC and x.endswith('.safetensors'))],copy_function=lambda a,b:link(a,b) if a.endswith('.safetensors') else shutil.copyfile(a,b))
    j=json.load(open(out/'config.json'));j['tts_model_type']='custom_voice';j['talker_config']['spk_id']={'my_voice':3000};j['talker_config']['spk_is_dialect']={'my_voice':False};(out/'config.json').write_text(json.dumps(j,indent=2))
    sd={k:v.detach().to('cpu',torch.bfloat16).contiguous().clone() for k,v in m.state_dict().items() if not k.startswith('speaker_encoder')};sd['talker.model.codec_embedding.weight'][3000]=SPK[0].to('cpu',torch.bfloat16);save_file(sd,str(out/'model.safetensors'),metadata={'format':'pt'})
    old=HOME/'trained';shutil.rmtree(old,ignore_errors=True);out.rename(old);tell(state='finished',done=1,history=H,lines=len(tr))
if __name__=='__main__':
    try:main()
    except SystemExit as x:tell(state='failed',why=str(x));raise
    except BaseException as x:
        s=str(x);tell(state='failed',why='There was not enough memory. Close other programs and try again, or use the quick copy.' if 'memory' in s.lower() else s[:300]);raise
