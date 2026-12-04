# REDE360 – Dia Mundial da Propaganda (Reels/Shorts 9:16)

Final: `REDE360_dia_mundial_propaganda_9x16.mp4` (1080x1920, 30 fps, 44,9 s, H.264 + AAC, ~-14,5 LUFS).

## Para refazer
```bash
# 1) juntar as 3 partes
ffmpeg -i parte1.mp4 -i parte2.mp4 -i parte3.mp4 -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]" -map "[v]" -map "[a]" full.mp4
# 2) trilha original
python3 trilha.py trilha.wav 44.9
# 3) vídeo (logo.png opcional = logo oficial; sem ele usa a marca tipográfica)
python3 render.py full.mp4 transcricao_words.json video_noaudio.mp4 logo.png
# 4) mixagem (voz normalizada + trilha com ducking)
ffmpeg -i video_noaudio.mp4 -i full.mp4 -i trilha.wav -filter_complex "[1:a]highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=44100,asplit=2[v1][v2];[2:a]volume=-18dB[m];[m][v2]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=400[md];[v1][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -movflags +faststart -t 44.9 REDE360_dia_mundial_propaganda_9x16.mp4
```
