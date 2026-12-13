# Processo diário: Reel + Story do @meubotzap

Cada execução (manhã e tarde) produz e publica 1 Reel e 1 Story.

## 1. Escolher a pauta
- Leia `conteudo/meubotzap.md` (únicos fatos permitidos) e `conteudo/historico.csv`.
- Escolha uma pauta da lista que não esteja entre as 6 últimas linhas do histórico.

## 2. Roteiro (Reel de 15–30 s)
- 6 a 8 frases curtas, uma por cena. Frase 1 = gancho forte (pergunta ou dor). Última frase = CTA:
  "Teste grátis por um dia, sem cartão. Acesse meubotzap ponto com."
- Escreva números por extenso na narração ("vinte e quatro horas", "meubotzap ponto com").
- Alvo: 55–70 palavras (fica ~25–30 s após acelerar 1,1x).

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
- Atualize o histórico com os media ids e faça push.
