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
# legendas (fala), posição y conforme o layout de cada trecho
CAPS=[(0.10,0.85,'E se o próximo',1390),(0.85,2.07,'Vale do Silício',1390),(2.07,3.50,'nascer em Goiás?',1390),
 (3.67,5.26,'Mais de 300 milhões',1420),(5.26,6.50,'de reais.',1420),(6.62,7.82,'91 hectares',1420),(7.82,9.00,'em Goiânia.',1420),
 (9.12,11.08,'1.400 empregos',1420),(11.08,12.10,'previstos.',1420),
 (12.15,14.30,'No centro disso tudo,',960),(14.38,15.86,'o Centro de Excelência',960),(15.86,17.42,'em Inteligência Artificial',960),
 (17.42,19.30,'da UFG,',960),(19.34,20.26,'com mais de 1.000',960),(20.26,21.45,'pesquisadores.',960),
 (27.07,28.74,'A Revista REDE360',1390),(28.74,29.76,'vai buscar',1390),(29.76,31.00,'essas informações',1390),
 (31.00,31.95,'essas informações',960),(32.00,33.55,'diretamente na fonte,',960),(33.70,34.86,'uma série especial',960),(34.86,36.10,'em 3 partes.',960)]
def build(with_caps):
    s=HEAD
    s+=ev(0,T,'Top',540,262,'O VALE DO SILÍCIO GOIANO?',layer=5)
    if with_caps:
        for a,b,t,y in CAPS: s+=ev(a,b,'Cap',540,y,POP+t)
    # números
    for a,b,n,u in [(4.26,6.50,'R$ 300','MILHÕES'),(6.62,9.00,'91','HECTARES'),(9.12,12.10,'1,4 MIL','EMPREGOS')]:
        s+=ev(a,b,'Num',540,860,ZOOM+n,2,r'\fad(0,120)')
        s+=ev(a+0.12,b,'Unit',540,1020,ZOOM+u,2,r'\fad(0,120)')
    # selo CEIA-UFG
    s+=ev(14.38,21.60,'Badge',540,600,POP+'CEIA-UFG',3,r'\fad(0,150)')
    s+=ev(19.90,21.60,'Badge',540,690,POP+r'{\1c&H00FFFFFF&}+1.000 PESQUISADORES',3,r'\fad(0,150)')
    # perguntas, uma por vez, ficam empilhadas
    for a,y,q in [(22.15,1200,'SAI DO PAPEL?'),(24.81,1330,'QUEM GANHA?'),(25.86,1460,'E QUANDO?')]:
        s+=ev(a,26.65,'Q',540,y,ZOOM+q,2)
    # cartela final
    s+=ev(36.25,T,'End',540,1520,POP+r'SÉRIE ESPECIAL {\1c'+YEL+r'}|{\1c&H00FFFFFF&} 3 EPISÓDIOS',3,r'\fad(0,0)')
    s+=ev(36.85,T,'Num',540,1680,ZOOM+r'{\fs110}AGUARDEM. VEM AÍ!',3)
    return s
mus,sfx,voice=f'{W}/music.wav',f'{W}/sfx.wav',f'{W}/voice.wav'
for tag,caps in [('',True),('_sem_legenda',False)]:
    ass=f'{W}/over{tag}.ass'; open(ass,'w').write(build(caps))
    out=OUT.replace('.mp4',f'{tag}.mp4')
    fc=(f"[0:v]ass={ass},format=yuv420p[v];"
        f"[2:a]volume=0.16[m];[3:a]volume=0.55[x];"
        f"[1:a]asplit[v1][v2];[m][v2]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=300[md];"
        f"[v1][md][x]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.89[a]")
    sp.run(['ffmpeg','-y','-v','error','-i',f'{W}/base.mp4','-i',voice,'-i',mus,'-i',sfx,'-filter_complex',fc,
            '-map','[v]','-map','[a]','-t',str(T),'-c:v','libx264','-crf','17','-preset','slow','-profile:v','high',
            '-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart',out],check=True)
    print(out)
