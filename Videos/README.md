# Vídeos

Gravação vertical (512×910, 30 fps, áudio AAC 44,1 kHz) dividida em 8 partes sequenciais.

| Arquivo | Duração |
|---|---|
| `video_completo.mp4` | 1:50 — todas as partes unidas em ordem |
| `partes/video_parte_01.mov` | 0:15 |
| `partes/video_parte_02.mp4` | 0:15 |
| `partes/video_parte_03.mov` | 0:15 |
| `partes/video_parte_04.mp4` | 0:15 |
| `partes/video_parte_05.mov` | 0:15 |
| `partes/video_parte_06.mp4` | 0:15 |
| `partes/video_parte_07.mp4` | 0:15 |
| `partes/video_parte_08.mov` | 0:05 |

Os arquivos originais estão em `partes/`, sem alteração.

## Reels — lançamento da edição de dezembro

`reels_dezembro_rede360.mp4`: 1080×1920, 30 fps, H.264 + AAC, 57,9 s, −14 LUFS.

- `paginas/`: páginas da edição usadas como imagem de apoio.
- `edicao/build_reels.py`: script que monta o Reels a partir de `video_completo.mp4`
  (cortes, páginas, cor, legendas, tela final e trilha). Os tempos dos cortes e das legendas estão no topo do script.
- `edicao/transcricao.json`: transcrição da fala com tempos.

Para gerar de novo, é preciso a fonte Crimson Text (Google Fonts) numa pasta:

    python3 edicao/build_reels.py video_completo.mp4 paginas <pasta_fontes> <pasta_trabalho> reels_dezembro_rede360.mp4
