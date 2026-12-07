# Arquitetura

## Visão geral
Processo único Python, `asyncio`, com três tarefas concorrentes (`main.py`):

1. **bot_loop**: long polling na Bot API do Telegram; cada mensagem vai para o `CommandHandler`.
2. **price_job**: a cada `PRICE_CHECK_INTERVAL_MIN`, `PriceService.check_all()` consulta preços, grava histórico e envia alertas.
3. **sensor_job**: a cada `SENSOR_INTERVAL_MIN`, `SensorMonitor.collect()` lê o `termux-battery-status`, grava e detecta eventos (queda/retorno de energia).

Long polling (em vez de webhook) dispensa IP público/HTTPS: o celular só faz conexões de saída. Ver ADR-0002.

## Camadas
| Módulo | Responsabilidade | Depende de |
|---|---|---|
| `bot/telegram.py` | I/O com Telegram | httpx |
| `bot/commands.py` | Regras dos comandos (puro, testável) | services, repo |
| `prices/mercadolivre.py` | Fonte de preço (API oficial) | httpx |
| `prices/analysis.py` | Regras de negócio puras | — |
| `prices/service.py` | Orquestração preço→histórico→alerta | `PriceSource` (Protocol), repo |
| `sensors/termux.py` | Acesso ao hardware | termux-api |
| `sensors/monitor.py` | Eventos dos sensores | reader injetável |
| `storage/db.py` | SQLite | sqlite3 (stdlib) |
| `api/app.py` | Leitura HTTP p/ dashboard | FastAPI (opcional) |

Novas lojas: implemente o `Protocol` `PriceSource` (`source: str` + `async fetch(url) -> Quote`).

## Algoritmo de análise de preço (`prices/analysis.py`)
- Janela de 30 dias; *baseline* = média dos preços com mais de 7 dias.
- **Queda real**: preço atual ≤ baseline − 10%.
- **Promoção falsa**: nos últimos 7 dias o preço subiu ≥ 15% acima do baseline e agora "caiu", mas continua ≥ baseline − 5%.
- **Preço-alvo**: atual ≤ alvo definido pelo usuário.

## Modelo de dados
```mermaid
erDiagram
    products ||--o{ price_history : tem
    products { int id PK; text source; text external_id; text url; text title; real target_price; int chat_id }
    price_history { int id PK; int product_id FK; real price; text checked_at }
    sensor_readings { int id PK; text sensor; real value; text unit; text read_at }
```

## Segurança
- `TELEGRAM_ALLOWED_CHAT_IDS` restringe quem usa o bot.
- API sobe em `127.0.0.1`; exposição só via Cloudflare Tunnel, somente leitura.
- Segredos apenas no `.env` do celular.
