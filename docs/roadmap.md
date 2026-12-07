# Roadmap

- [x] **v0.1, Alicerce:** estrutura, CI, bot Telegram, monitor de preços (Mercado Livre), análise de promoção falsa, sensor de energia/bateria, API de leitura, docs e ADRs.
- [ ] **v0.2, Gráficos:** `/grafico <id>` envia PNG do histórico (matplotlib) no Telegram.
- [ ] **v0.3, Dashboard:** página estática na Vercel/GitHub Pages lendo a API via Cloudflare Tunnel; testes com Playwright (skill `webapp-testing`).
- [ ] **v0.4, Radar de vagas:** fontes abertas (Gupy, Remotive, Adzuna, e-mails de alerta do LinkedIn via IMAP) + nota de compatibilidade com LLM gratuito (Gemini/Groq).
- [ ] **v0.5, Sensores avançados:** ruído (microfone), vibração (acelerômetro, "a máquina de lavar terminou"), luz.
- [ ] **v0.6, Visão:** câmera + detecção de pessoa (MediaPipe/YOLO-nano) com foto no Telegram.
- [ ] **v1.0:** sincronização opcional com Postgres (Neon) e post de lançamento.
