# Processo diário: Reel + Story do @meubotzap

Cada execução (manhã e tarde) produz 1 vídeo e publica: 1 Reel e 1 Story no Instagram @meubotzap e o mesmo vídeo no TikTok do MeuBotZap.

## 1. Escolher a pauta
- Leia `conteudo/meubotzap.md` (únicos fatos permitidos) e `conteudo/historico.csv`.
- Escolha uma pauta da lista que não esteja entre as 6 últimas linhas do histórico.

## 2. Roteiro (Reel de 15–30 s)
- 6 a 8 frases curtas, uma por cena. Frase 1 = gancho forte (pergunta ou dor). Última frase = CTA:
  "Teste grátis por um dia, sem cartão. Acesse meubotzap ponto com."
- Escreva números por extenso na narração ("vinte e quatro horas", "meubotzap ponto com").
- Alvo: 55–70 palavras (fica ~25–30 s após acelerar 1,1x).

### Regras de viralidade (valem para Instagram e TikTok)
- Gancho de 0 a 3 s: a primeira frase falada E o texto da primeira cena abrem uma curiosidade ou uma dor. Proibido começar com "Oi gente", "Hoje vou mostrar" ou com o nome do produto.
- Uma ideia por vídeo. Uma virada a cada 3 a 5 s (cena nova, texto novo, número subindo).
- A partir dos 3 s, mostrar o robô funcionando (cenas `chat`, `list`, `qr`), não só falar dele.
- Linguagem de conversa, frases curtas, sem cara de anúncio.
- Gire o formato (anote no histórico, coluna `tema`, entre colchetes, ex.: "[POV] Atendimento com IA"):
  - POV: "POV: você acordou e o robô já tinha divulgado nos seus 30 grupos"
  - Antes x depois: eu copiando e colando em 30 grupos × o robô fazendo sozinho
  - "Olha o que acontece quando…": "Olha o que acontece quando alguém manda link no meu grupo"
  - "Ninguém te conta": "Ninguém te conta por que seu Pix gerado não vira venda"
  - Lista rápida: "3 coisas que eu automatizei no WhatsApp"
  Não repita o formato da execução anterior.
- Antes do CTA, uma pergunta que puxa comentário, ex.: "Comenta EU que eu te mando como funciona."
- Proibido: prometer dinheiro garantido, dizer que "nunca é bloqueado", inventar números de clientes ou depoimentos, incentivar mandar mensagem para quem não pediu.

## 3. Narração (Speko)
- `audio.synthesize` com `{"text": ..., "intent": {"language": "pt-BR", "optimizeFor": "accuracy"}}`.
- Se a conta Speko já tiver recarga, tente antes a voz ElevenLabs "Paulo – Social media":
  `"voice": "o1OFbwdvCgUIEgO4HfqF", "constraints": {"allowedProviders": {"tts": ["elevenlabs"]}}`.
  Se der erro 402, use a chamada sem voz (gratuita). Nunca repita a mesma chamada que falhou.
- O áudio vem salvo num .wav em /tmp/claude-tool-results/…; copie para a pasta de trabalho.
- `ffmpeg -i narr_raw.wav -af "atempo=1.1,loudnorm=I=-14:TP=-1.5" -ar 48000 narr.wav`
- Se passar de 30 s, encurte o roteiro e gere de novo (ou use atempo até 1.2).

## 4. Tempos das cenas
- `ffmpeg -i narr.wav -af silencedetect=n=-35dB:d=0.45 -f null - 2>&1 | grep silence_`
- Cada pausa entre frases é um corte; use o meio da pausa como fim de uma cena e início da próxima.
- Se o número de pausas não bater com as frases, junte/separe cenas para casar com o áudio.

## 5. Vídeo
- Monte um spec JSON (veja `conteudo/exemplo_spec.json`). Tipos de cena: `chat`, `logo`, `list`, `qr`, `big`, `cta`.
  - Use `hl` para destacar palavras exatas (com pontuação) em verde.
  - Varie as transições (`transitions`), ex.: slideleft, circleopen, wipeup, smoothleft, zoomin, slideup, radial, smoothup.
  - Última cena sempre `cta` com `button: "meubotzap.com"`.
- `pip install --break-system-packages cairocffi` (se faltar)
- Prévia: `python3 scripts/reel.py spec.json narr.wav x.mp4 --stills` → confira os PNGs (texto cortado, sobreposição).
- Final: `python3 scripts/reel.py spec.json narr.wav reels/AAAA-MM-DD-manha.mp4` (ou `-tarde`).
- Story: o mesmo vídeo (3–60 s) serve como Story.

## 6. Publicar
- Commit + push do mp4 em `reels/` e da linha nova em `conteudo/historico.csv`.
- URL: `https://raw.githubusercontent.com/deone88/meubotzap-midia/main/reels/<arquivo>.mp4`
- Windsor.ai, conector `instagram`, conta `17841480860669732`:
  - `create_video_post` com `video_url`, `caption` (gancho + 3 benefícios com ✅ + CTA + 6–8 hashtags), `share_to_feed: true`.
  - `create_story` com o mesmo `video_url`.
- Windsor.ai, conector `tiktok_organic`, conta `_000ptzjnsHDi_EbicFtFjCWKgZ-cOWnv-ID` (MeuBotZap):
  - `create_video_post` com o mesmo `video_url` e `caption` própria do TikTok: até 150 caracteres + 3 a 5 hashtags específicas
    (ex.: #whatsappbusiness #automacao #vendasonline #infoprodutor #whatsapp), sem #fyp. Termine a legenda com
    "Teste grátis no link da bio".
  - Publica na hora (o TikTok não agenda). Se der erro, não repita: anote o erro no resumo final.
    Se o erro disser que a URL/domínio não é aceito, avise no resumo: "O TikTok recusou o link do GitHub; precisa de outro jeito de hospedar o vídeo."
- Atualize o histórico com os media ids e faça push.
  Colunas: data, turno, tema, arquivo, reel_id, story_id, tiktok_id (deixe vazio se o TikTok falhar).
