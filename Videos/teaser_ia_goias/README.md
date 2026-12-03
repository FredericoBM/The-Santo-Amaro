# Teaser REDE360 | IA em Goiás

- `teaser_rede360_ia_goias.mp4`: 1080×1920, 30 fps, 39,8 s, H.264 + AAC, com legenda.
- `teaser_rede360_ia_goias_sem_legenda.mp4`: mesma edição, sem a legenda da fala. Frase do topo, números, selo CEIA-UFG, perguntas e cartela continuam.

Áudio: voz a −14 LUFS. A trilha eletrônica foi sintetizada pelo script `edicao/trilha.py`, sem direitos de terceiros.

## Créditos das imagens (Wikimedia Commons)

As licenças CC BY e CC BY-SA exigem crédito. Sugestão para a legenda do post: "Imagens: Wikimedia Commons (CC BY / CC BY-SA)".

| Uso | Arquivo no Commons | Licença |
|---|---|---|
| Gancho e cena final (satélite de Goiânia) | Capitais do Brasil - Capital Cities of Brazil - Goiânia-GO (36163987972).jpg | CC BY-SA 2.0 |
| R$ 300 milhões | Guindaste em Goiânia no ano de 2023.jpg | CC BY-SA 4.0 |
| 91 hectares (terras) e no centro disso tudo | Landing in Goânia (15403519875).jpg | CC BY 2.0 |
| 1,4 mil empregos | De La Salle University – Dasmariñas (DLSU–D) ICTC laboratory room 203 (ICT203) — normal view.jpg | CC0 |
| Diretamente na fonte | Setor Leste Universitário, Goiânia - GO, Brazil - panoramio.jpg | CC BY-SA 3.0 |
| CEIA-UFG | Racks Amravati Data Center.jpg | CC BY-SA 4.0 |
| +1.000 pesquisadores | Rear of rack at NERSC data center - closeup.jpg | CC0 |
| A Revista REDE360 vai buscar | Cenas Urbanas de Goiânia.jpg | CC BY-SA 4.0 |

As imagens de servidores e de laboratório são genéricas: não são do CEIA nem da UFG. Para trocar por fotos reais, basta colocar os .jpg na pasta de imagens e mudar os nomes em `edicao/broll.json`.

## Para gerar de novo

    python3 edicao/build.py <pasta_trabalho> <pasta_com_as_4_partes_e_a_imagem_da_logo>
    python3 edicao/final.py <pasta_trabalho> teaser_rede360_ia_goias.mp4

Os cortes da fala ficam em `SEGS`, no topo de `build.py`. As legendas, os números e as perguntas ficam em `final.py`.
