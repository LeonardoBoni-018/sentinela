# ADR-0002: Telegram com long polling via httpx

**Data**: 2026-12-07 · **Status**: accepted

## Contexto
O celular fica atrás de NAT doméstico, sem IP público.

## Decisão
Usar `getUpdates` (long polling) com um cliente mínimo em `httpx`.

## Alternativas consideradas
- **Webhook:** exige HTTPS público (túnel sempre ativo). Mais frágil.
- **python-telegram-bot:** biblioteca completa, mas pesada para o que precisamos agora; pode ser adotada se os comandos crescerem.

## Consequências
+ Só conexões de saída, zero configuração de rede.
+ `CommandHandler` puro e fácil de testar.
− Implementamos à mão recursos como teclados inline, se forem necessários.
