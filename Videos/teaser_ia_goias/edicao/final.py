import subprocess as sp, sys, os
S=sys.argv[1]; W=f'{S}/build'; OUT=sys.argv[2]; T=39.8
def ts(t):
    cs=int(round(t*100)); return f'{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}'
YEL='&H0000D4FF&'  # #FFD400
HEAD=f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Top,Inter Black,68,&H00111111&,&H00000000&,&H00FFFFFF&,&H00FFFFFF&,0,0,0,0,100,100,0,0,3,22,0,5,0,0,0,1
Style: Cap,Inter Black,72,&H00FFFFFF&,&H00000000&,&H00000000&,&H96000000&,0,0,0,0,100,100,0,0,1,7,3,5,0,0,0,1
Style: Num,Inter Black,190,{YEL},&H00000000&,&H00000000&,&H96000000&,0,0,0,0,100,100,0,0,1,12,6,5,0,0,0,1
Style: Unit,Inter Black,92,{YEL},&H00000000&,&H00000000&,&H96000000&,0,0,0,0,100,100,0,0,1,9,5,5,0,0,0,1
Style: Q,Inter Black,92,{YEL},&H00000000&,&H00000000&,&H96000000&,0,0,0,0,100,100,0,0,1,10,5,5,0,0,0,1
Style: Badge,Inter Black,52,{YEL},&H00000000&,&H00111111&,&H00111111&,0,0,0,0,100,100,1,0,3,18,0,5,0,0,0,1
Style: End,Inter Black,64,&H00FFFFFF&,&H00000000&,&H00111111&,&H00111111&,0,0,0,0,100,100,2,0,3,20,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
POP=r"{\fscx70\fscy70\t(0,90,\fscx106\fscy106)\t(90,160,\fscx100\fscy100)}"
ZOOM=r"{\fscx260\fscy260\alpha&HFF&\t(0,160,\fscx94\fscy94\alpha&H00&)\t(160,240,\fscx100\fscy100)}"
def ev(a,b,style,x,y,txt,layer=1,extra=''):
    return f"Dialogue: {layer},{ts(a)},{ts(b)},{style},,0,0,0,,{{\\pos({x},{y}){extra}}}{txt}\n"
# ---- cortes (gravação -> vídeo), iguais aos de build.py
SEGS=[(1.55,0.0,3.55),(6.65,3.55,12.15),(16.05,12.15,21.60),(26.90,21.60,24.70),(30.15,24.70,25.70),(32.25,25.70,26.65),(38.55,26.65,36.10)]
def out(t):
    for s0,a,b in SEGS:
        if s0-0.05<=t<=s0+(b-a)+0.05: return a+(t-s0)
    raise ValueError(t)
# palavras com tempos da gravação; "|" separa os blocos da legenda
WORDS="""E 1.65 1.82|se 1.82 1.90|o 1.90 2.04|próximo 2.04 2.40|/Vale 2.40 2.88|do 2.88 3.08|Silício 3.08 3.62|/nascer 3.62 4.14|em 4.14 4.28|Goiás? 4.28 4.95|/
Mais 6.77 7.08|de 7.08 7.36|300 7.36 7.82|milhões 7.82 8.36|/de 8.36 8.60|reais. 8.60 9.40|/91 9.72 10.32|hectares 10.32 10.92|/em 10.92 11.18|Goiânia. 11.18 12.10|/1.400 12.24 13.06|empregos 13.06 14.18|/previstos. 14.18 15.20|/
No 16.16 16.28|centro 16.28 16.74|disso 16.74 17.12|tudo, 17.12 18.20|/o 18.28 18.38|Centro 18.38 18.90|de 18.90 19.06|Excelência 19.06 19.76|/em 19.76 20.02|Inteligência 20.02 20.64|Artificial 20.64 21.32|/da 21.32 21.70|UFG, 21.70 23.10|/com 23.24 23.36|mais 23.36 23.70|de 23.70 23.92|1.000 23.92 24.16|/pesquisadores. 24.16 25.40|/
A 38.97 39.18|Revista 39.18 39.68|REDE360 39.68 40.64|/vai 40.64 41.28|buscar 41.28 41.66|/essas 41.66 41.98|informações. 41.98 43.70|/diretamente 43.90 44.64|na 44.64 44.92|fonte, 44.92 45.55|/uma 45.60 45.74|série 45.74 46.14|especial 46.14 46.76|/em 46.76 47.02|3 47.02 47.26|partes. 47.26 48.00|/"""
CHUNKS=[]; cur=[]
for tok in WORDS.replace('\n','').split('|'):
    if not tok: continue
    brk=tok.startswith('/'); tok=tok.lstrip('/')
    if brk and cur: CHUNKS.append(cur); cur=[]
    if not tok: continue
    w,a,b=tok.split(); cur.append((w,out(float(a)),out(float(b))))
if cur: CHUNKS.append(cur)
SPLIT=[(12.15,21.60),(31.0,36.1)]
def capy(t): return 960 if any(a<=t<b for a,b in SPLIT) else 1400
def captions():
    r=''
    for ch in CHUNKS:
        c0=ch[0][1]; c1=ch[-1][2]
        for i,(w,a,b) in enumerate(ch):
            a0=c0 if i==0 else a; b0=c1 if i==len(ch)-1 else ch[i+1][1]
            txt=' '.join((r'{\1c'+YEL+r'\fscx112\fscy112}'+x+r'{\1c&H00FFFFFF&\fscx100\fscy100}') if j==i else x for j,(x,_,_) in enumerate(ch))
            r+=ev(a0,b0,'Cap',540,capy(c0),(POP if i==0 else '')+txt)
    return r
def countup(a,b,fmt,v1,unit,y=860):
    r=''; n=14; dt=1/30
    for f in range(n):
        p=f/(n-1); e=1-(1-p)**3; v=v1*e
        sc=100+70*(1-p)**2; al=int(255*max(0,1-p*3))
        r+=ev(a+f*dt,a+(f+1)*dt,'Num',540,y,fmt(v),2,rf'\fscx{sc:.0f}\fscy{sc:.0f}\alpha&H{al:02X}&')
    r+=ev(a+n*dt,b,'Num',540,y,fmt(v1),2,r'\fad(0,120)\t(0,120,\fscx108\fscy108)\t(120,260,\fscx100\fscy100)')
    r+=ev(a+0.15,b,'Unit',540,y+165,ZOOM+unit,2,r'\fad(0,120)')
    return r
def flash(t,a=0xA8,d=160):
    return f"Dialogue: 9,{ts(t)},{ts(t+d/1000)},Cap,,0,0,0,,{{\\pos(0,0)\\an7\\1c&HFFFFFF&\\1a&H{a:02X}&\\bord0\\shad0\\fad(0,{d})\\p1}}m 0 0 l 1080 0 1080 1920 0 1920{{\\p0}}\n"
def build(with_caps):
    s=HEAD
    s+=ev(0,T,'Top',540,262,r'{\fscx40\fscy40\t(0,140,\fscx104\fscy104)\t(140,220,\fscx100\fscy100)}O VALE DO SILÍCIO GOIANO?',layer=5)
    if with_caps: s+=captions()
    s+=countup(4.26,6.50,lambda v:f'R$ {v:.0f}',300,'MILHÕES')
    s+=countup(6.62,9.00,lambda v:f'{v:.0f}',91,'HECTARES')
    s+=countup(9.12,12.10,lambda v:f'{v:.1f}'.replace('.',',')+' MIL',1.4,'EMPREGOS')
    for t in [2.73,4.26,6.62,9.12]: s+=flash(t)
    s+=flash(36.1,0x30,300)
    s+=ev(14.38,21.60,'Badge',540,600,POP+'CEIA-UFG',3,r'\fad(0,150)')
    s+=ev(19.90,21.60,'Badge',540,690,POP+r'{\1c&H00FFFFFF&}+1.000 PESQUISADORES',3,r'\fad(0,150)')
    for a,y,q in [(22.15,1200,'SAI DO PAPEL?'),(24.81,1330,'QUEM GANHA?'),(25.86,1460,'E QUANDO?')]:
        s+=ev(a,26.65,'Q',540,y,ZOOM+q,2)
    s+=ev(36.25,T,'End',540,1520,POP+r'SÉRIE ESPECIAL {\1c'+YEL+r'}|{\1c&H00FFFFFF&} 3 EPISÓDIOS',3)
    s+=ev(36.85,T,'Num',540,1680,ZOOM+r'{\fs110}AGUARDEM. VEM AÍ!',3)
    return s
mus,sfx,voice=f'{W}/music.wav',f'{W}/sfx.wav',f'{W}/voice.wav'
for tag,caps in [('',True),('_sem_legenda',False)]:
    ass=f'{W}/over{tag}.ass'; open(ass,'w').write(build(caps))
    out=OUT.replace('.mp4',f'{tag}.mp4')
    fc=(f"[4:v]format=rgba,fade=t=in:st=14.38:d=0.25:alpha=1,fade=t=out:st=21.35:d=0.25:alpha=1[lg];"
        f"[0:v]vignette=angle=PI/5,noise=alls=3:allf=t[bv];[bv][lg]overlay=x=440:y=345:enable='between(t,14.38,21.6)',ass={ass},format=yuv420p[v];"
        f"[2:a]volume=0.16[m];[3:a]volume=0.32[x];"
        f"[1:a]asplit[v1][v2];[m][v2]sidechaincompress=threshold=0.04:ratio=5:attack=20:release=300[md];"
        f"[v1][md][x]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.89[a]")
    sp.run(['ffmpeg','-y','-v','error','-i',f'{W}/base.mp4','-i',voice,'-i',mus,'-i',sfx,'-loop','1','-t',str(T),'-i',f'{S}/assets/ceia_logo_card.png','-filter_complex',fc,
            '-map','[v]','-map','[a]','-t',str(T),'-c:v','libx264','-crf','17','-preset','slow','-profile:v','high',
            '-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart',out],check=True)
    print(out)
