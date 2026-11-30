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

- `reels_dezembro_rede360.mp4`: 1080×1920, 30 fps, H.264 + AAC, 58,6 s. Voz em −14 LUFS, trilha ~17 dB abaixo, subindo na tela final.
- `capa_reels_dezembro.jpg`: imagem de capa do Reels (1080×1920).
- `paginas/`: páginas da edição usadas como imagem de apoio. Se adicionar `paginas/janeiro.jpg`, ela entra sozinha na fala sobre janeiro.
- `edicao/build_reels.py`: monta o Reels a partir de `video_completo.mp4` (cortes, páginas, cor, legendas, CTA, tela final, áudio e capa). Os tempos estão no topo do script.
- `edicao/trilha.py` e `edicao/piano.py`: trilha original (suspense + emoção, piano e cordas), composta e sintetizada pelo script, sem direitos de terceiros.
- `edicao/transcricao.json`: transcrição da fala com tempos.

Para gerar de novo (precisa de `pip install pyloudnorm` e das fontes Crimson Text e Playfair Display, do Google Fonts, numa pasta):

    python3 edicao/build_reels.py video_completo.mp4 paginas <pasta_fontes> <pasta_trabalho> reels_dezembro_rede360.mp4 capa_reels_dezembro.jpg
