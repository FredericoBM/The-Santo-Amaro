# Teaser REDE360 | IA em Goiás — monta o vídeo 1080x1920 a partir das 4 partes gravadas.
import subprocess as sp, json, os, sys
from PIL import Image
S=sys.argv[1]; UP=sys.argv[2]; W=f'{S}/build'; B=f'{S}/broll'; os.makedirs(W,exist_ok=True)
TOOLS=os.path.dirname(os.path.abspath(__file__))
PARTS=[f'{UP}/{p}' for p in ['17b4898c-REDE360_parte_1.mp4','1fc48359-REDE360_parte_2.mp4','c96f3ec6-REDE360_parte_3.mp4','bc02e4da-REDE360_parte_4.mp4']]
ENDIMG=f'{UP}/cdcbe8fc-image.jpg'
FPS=30; T=39.8
def run(c): sp.run(c,check=True,stdout=sp.DEVNULL,stderr=sp.PIPE)
# ---------- cortes da fala: (início na gravação, início no vídeo, fim no vídeo)
SEGS=[(1.55,0.0,3.55),(6.65,3.55,12.15),(16.05,12.15,21.60),(26.90,21.60,24.70),(30.15,24.70,25.70),(32.25,25.70,26.65),(38.55,26.65,36.10)]
def src(o):
    for s,a,b in SEGS:
        if a<=o<b+1e-6: return s+(o-a)
    raise ValueError(o)
# ---------- 1) gravação unida, upscale + cor
pres=f'{W}/pres.mp4'
if not os.path.exists(pres):  # cache
    inp=sum([['-i',p] for p in PARTS],[])
    fc=''.join(f'[{i}:v][{i}:a]' for i in range(4))+'concat=n=4:v=1:a=1[v][a];[v]fps=30,scale=1080:1920:flags=lanczos,unsharp=5:5:0.5,eq=contrast=1.04:saturation=1.08[vo]'
    run(['ffmpeg','-y',*inp,'-filter_complex',fc,'-map','[vo]','-map','[a]','-c:v','libx264','-crf','14','-preset','fast','-c:a','pcm_s16le','-ar','48000',pres])
# ---------- 2) imagens preparadas
def prep(name,w,h,scale=1.12):
    out=f'{W}/img_{os.path.basename(name)}_{w}x{h}.png'
    if os.path.exists(out): return out
    im=Image.open(f'{B}/{name}.jpg' if os.path.exists(f'{B}/{name}.jpg') else name).convert('RGB')
    W2,H2=int(w*scale)//2*2,int(h*scale)//2*2
    r=max(W2/im.width,H2/im.height); im=im.resize((int(im.width*r+1),int(im.height*r+1)),Image.LANCZOS)
    if r>1.6:
        from PIL import ImageFilter; im=im.filter(ImageFilter.UnsharpMask(radius=2,percent=70,threshold=2))
    x=(im.width-W2)//2; y=(im.height-H2)//2; im.crop((x,y,x+W2,y+H2)).save(out); return out
def kb(D,w,h,mode):  # punch-in rápido + movimento lento (zoom ou pan)
    z=f"(1+0.14*exp(-t/0.09))"
    sc=f"scale=w='trunc(iw*{z}*(1+0.05*t/{D})/2)*2':h=-2:eval=frame,"
    if mode%2==0: return sc+f"crop={w}:{h}:x='(iw-{w})*(0.2+0.6*t/{D})':y='(ih-{h})/2'"
    return sc+f"crop={w}:{h}:x='(iw-{w})*(0.8-0.6*t/{D})':y='(ih-{h})*0.5'"
clips=[]; k=[0]
def enc(args,vf_or_fc,D,fc=False):
    out=f'{W}/clip_{len(clips):02d}.mp4'
    flt=['-filter_complex',vf_or_fc,'-map','[o]'] if fc else ['-vf',vf_or_fc]
    run(['ffmpeg','-y',*args,*flt,'-t',f'{D:.3f}','-r','30','-pix_fmt','yuv420p','-c:v','libx264','-crf','15','-preset','fast','-an',out]); clips.append(out)
def P(a,b,z0,z1,ay=0.35):
    D=b-a
    vf=f"scale=w='trunc(1080*({z0}+({z1-z0})*t/{D})/2)*2':h=-2:eval=frame:flags=bicubic,crop=1080:1920:'(iw-1080)/2':'(ih-1920)*{ay}',setsar=1"
    enc(['-ss',f'{src(a):.3f}','-i',pres],vf,D)
def I(a,b,name):
    D=b-a; img=prep(name,1080,1920); k[0]+=1
    enc(['-loop','1','-framerate','30','-i',img],kb(D,1080,1920,k[0])+',setsar=1',D)
def SPL(a,b,name):
    D=b-a; img=prep(name,1080,960); k[0]+=1
    fc=(f"[0:v]{kb(D,1080,960,k[0])},setsar=1[t];[1:v]crop=1080:960:0:370,setsar=1[p];"
        f"[t][p]vstack,drawbox=x=0:y=955:w=1080:h=10:color=0xFFD400:t=fill[o]")
    enc(['-loop','1','-framerate','30','-i',img,'-ss',f'{src(a):.3f}','-i',pres],fc,D,True)
def END(a,b):
    D=b-a; img=prep(ENDIMG,1080,1920,1.0)
    vf=f"scale=w='trunc(1080*(1.10-0.10*t/{D})*(1+0.12*exp(-t/0.1))/2)*2':h=-2:eval=frame,crop=1080:1920:'(iw-1080)/2':'(ih-1920)/2',setsar=1"
    enc(['-loop','1','-framerate','30','-i',img],vf,D)
BR=json.load(open(f'{TOOLS}/broll.json'))
P(0.0,2.73,1.0,1.05)
I(2.73,3.55,BR['gancho'])
I(3.55,6.55,BR['milhoes']); I(6.55,9.05,BR['hectares']); I(9.05,12.15,BR['empregos'])
SPL(12.15,15.30,BR['ufg1']); SPL(15.30,18.45,BR['ufg2']); SPL(18.45,21.60,BR['ufg3'])
for a,b in [(21.60,24.70),(24.70,25.70),(25.70,26.65)]:  # zoom lento contínuo nas perguntas
    f=lambda x:1.0+0.15*(x-21.6)/5.05
    P(a,b,round(f(a),4),round(f(b),4))
P(26.65,27.6,1.04,1.05)
I(27.6,31.0,BR['busca'])
SPL(31.0,33.6,BR['fonte1']); SPL(33.6,36.1,BR['fonte2'])
END(36.1,T)
with open(f'{W}/list.txt','w') as f: f.writelines(f"file '{c}'\n" for c in clips)
run(['ffmpeg','-y','-f','concat','-safe','0','-i',f'{W}/list.txt','-c','copy',f'{W}/base.mp4'])
# ---------- 3) voz (sem redução de ruído agressiva; o último trecho inclui "Aguardem")
VSEGS=[(s0,a,b) for s0,a,b in SEGS[:-1]]+[(SEGS[-1][0],SEGS[-1][1],SEGS[-1][1]+(48.95-SEGS[-1][0]))]
vf=';'.join(f"[0:a]atrim={s0:.3f}:{s0+(b-a):.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={b-a-0.04:.3f}:d=0.04,adelay={int(a*1000)}:all=1[s{i}]" for i,(s0,a,b) in enumerate(VSEGS))
vf+=';'+''.join(f'[s{i}]' for i in range(len(VSEGS)))+f'amix=inputs={len(VSEGS)}:normalize=0,highpass=f=70,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=150:makeup=2,apad=whole_dur={T},atrim=0:{T}[v]'
run(['ffmpeg','-y','-i',pres,'-filter_complex',vf,'-map','[v]','-ar','48000','-ac','1',f'{W}/voice_raw.wav'])
import re
m=sp.run(['ffmpeg','-i',f'{W}/voice_raw.wav','-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr
I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',m)[-1])
run(['ffmpeg','-y','-i',f'{W}/voice_raw.wav','-af',f'volume={-14-I:.2f}dB,alimiter=limit=0.89:level=false','-ar','48000',f'{W}/voice.wav'])
print('voz LUFS antes',I)
# ---------- 4) trilha e efeitos
cfg=dict(total=T,drop=[21.15,22.15],riser=[34.6,36.1],
    auto=[[0,0.7],[0.6,0.42],[21.0,0.42],[22.15,0.32],[26.6,0.42],[35.8,0.5],[36.1,1.0],[39.0,1.0],[T,0.0]],
    whoosh=[0.25,2.73,3.55,12.15,27.6,31.0],hits=[4.26,6.62,9.12],bighits=[0.05,36.1],ticks=[22.15,24.81,25.86])
run(['python3',f'{TOOLS}/trilha.py',W,json.dumps(cfg)])
print('clips ok')
