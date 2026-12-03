# Trilha eletrônica/tech com tensão crescente + whoosh e impactos. Saída: music.wav, sfx.wav (48 kHz mono)
import numpy as np, wave, sys, json
SR=48000
out=sys.argv[1]; cfg=json.loads(sys.argv[2])
T=cfg['total']; n=int(T*SR); t=np.arange(n)/SR
BPM=120; beat=60/BPM; rng=np.random.default_rng(7)
def env_exp(L,d): return np.exp(-np.arange(L)/SR/d)
def add(buf,start,sig,g=1.0):
    i=int(start*SR)
    if i<0: sig=sig[-i:]; i=0
    if i>=len(buf): return
    j=min(len(buf),i+len(sig)); buf[i:j]+=g*sig[:j-i]
def lp(x,a):  # one-pole lowpass, a in (0,1)
    y=np.empty_like(x); s=0.0
    for k in range(len(x)): s+= a*(x[k]-s); y[k]=s
    return y
mus=np.zeros(n)
# progressão em Lá menor: Am F C G (raízes)
roots=[55.0,43.65,65.41,49.0]
bar=4*beat
drop=cfg['drop']   # (início silêncio, volta)
# pad + baixo pulsante em colcheias
for bi in range(int(T/bar)+1):
    r=roots[bi%4]; t0=bi*bar
    L=int(bar*SR); tt=np.arange(L)/SR
    pad=sum(np.sin(2*np.pi*r*4*m*tt+ph) for m,ph in [(1,0),(1.5,1),(2,2),(1.003,3)])*0.05
    pad*=np.minimum(1,tt/0.3)*np.minimum(1,(bar-tt)/0.3)
    add(mus,t0,pad)
    for k in range(8):
        Lb=int(beat/2*SR); tb=np.arange(Lb)/SR
        saw=2*((r*2*tb)%1)-1
        add(mus,t0+k*beat/2, saw*env_exp(Lb,0.12)*0.18)
# arpejo (entra após 3.5 s), intensidade cresce
arp_notes=[1,1.5,2,3,2,1.5]
step=beat/4; k=0; tt0=3.5
while tt0<T:
    bi=int(tt0/bar); r=roots[bi%4]*8
    f=r*arp_notes[k%6]; L=int(step*SR); tb=np.arange(L)/SR
    sq=np.sign(np.sin(2*np.pi*f*tb))*0.5+np.sin(2*np.pi*f*tb)*0.5
    g=0.03+0.05*min(1,tt0/T)
    add(mus,tt0,sq*env_exp(L,0.05)*g); tt0+=step; k+=1
# bumbo 4x4 a partir de 3.5 s, hats
def kick():
    L=int(0.35*SR); tb=np.arange(L)/SR
    f=50+120*np.exp(-tb/0.04); return np.sin(2*np.pi*np.cumsum(f)/SR)*env_exp(L,0.12)
def hat():
    L=int(0.05*SR); x=rng.standard_normal(L); x=x-lp(x,0.5); return x*env_exp(L,0.012)
K=kick(); H=hat()
b=3.5
while b<T:
    add(mus,b,K,0.55); add(mus,b+beat/2,H,0.12); b+=beat
# riser antes do fim
rs,re_=cfg['riser']
L=int((re_-rs)*SR); tb=np.arange(L)/SR
x=rng.standard_normal(L); x=x-lp(x,0.1)
add(mus,rs,x*(tb/(re_-rs))**2*0.25)
# silêncio dramático
a,bk=drop; fade=int(0.15*SR)
gain=np.ones(n); ia,ib=int(a*SR),int(bk*SR)
gain[ia:ib]=0; gain[max(0,ia-fade):ia]=np.linspace(1,0,min(fade,ia))
# depois da volta: só pad + pulso suave até a chamada
mus*=gain
# volume dinâmico (automação): baixo sob a voz, forte no fim
auto=np.interp(t,[p[0] for p in cfg['auto']],[p[1] for p in cfg['auto']])
mus*=auto
# sfx
sfx=np.zeros(n)
def whoosh(d=0.6):
    L=int(d*SR); x=rng.standard_normal(L); tb=np.arange(L)/SR
    a=np.clip(0.02+0.5*(tb/d)**2,0,0.9); y=np.empty(L); s=0
    for k_ in range(L): s+=a[k_]*(x[k_]-s); y[k_]=s
    return y*np.sin(np.pi*tb/d)**1.5*0.6
def impact(big=False):
    L=int((1.6 if big else 0.8)*SR); tb=np.arange(L)/SR
    f=40+90*np.exp(-tb/0.05); boom=np.sin(2*np.pi*np.cumsum(f)/SR)*env_exp(L,0.35 if big else 0.18)
    nz=rng.standard_normal(L); nz=lp(nz,0.25)*env_exp(L,0.06)
    return boom*0.9+nz*0.5
for w in cfg['whoosh']: add(sfx,w-0.45,whoosh(),0.45)
def boom():  # impacto grave, sem ruído agudo, para não cobrir a palavra
    L=int(0.7*SR); tb=np.arange(L)/SR; f=38+70*np.exp(-tb/0.06)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*env_exp(L,0.22)
for h in cfg['hits']: add(sfx,h,boom(),0.6)
for h in cfg['bighits']: add(sfx,h,impact(True),1.0)
def tick():
    L=int(0.25*SR); tb=np.arange(L)/SR
    return (np.sin(2*np.pi*1400*tb)*0.5+np.sin(2*np.pi*2100*tb)*0.3)*env_exp(L,0.03)+impact()[:L]*0.4
for h in cfg.get('ticks',[]): add(sfx,h,tick(),0.5)
for name,sig in [('music',mus),('sfx',sfx)]:
    sig=sig/ (np.max(np.abs(sig))+1e-9)*0.9
    with wave.open(f'{out}/{name}.wav','w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((sig*32767).astype(np.int16).tobytes())
print('ok')
