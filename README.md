# 🛰️ Sentinela

> Um Xiaomi Redmi Note 11 que estava parado virou servidor 24h de **automação + IoT**, com **custo zero**.

O Sentinela é um agente que roda dentro do celular (via [Termux](https://termux.dev)) e:

- 🛒 **Monitora preços** de produtos (API oficial do Mercado Livre), guarda o histórico e avisa no Telegram quando há **queda real**, quando o **preço-alvo** é atingido ou quando detecta uma **promoção falsa** (preço inflado antes da "oferta").
- 📡 **Lê sensores do próprio aparelho** (bateria, temperatura, energia) e avisa quando **a luz cai** (carregador desconectado).
- 💼 **(roadmap)** Radar de vagas com nota de compatibilidade por IA.
- 📊 **(roadmap)** Dashboard público com dados ao vivo.

![status](https://img.shields.io/badge/status-em%20desenvolvimento-yellow)
![python](https://img.shields.io/badge/python-3.11%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

## Arquitetura

```mermaid
flowchart LR
    U[👤 Você no Telegram] <-->|comandos/alertas| BOT
    subgraph Celular["📱 Redmi Note 11 · Termux"]
        BOT[Bot Telegram<br/>long polling] --> CMD[CommandHandler]
        CMD --> PS[PriceService]
        SCHED[Agendador asyncio] --> PS
        SCHED --> SM[SensorMonitor]
        PS --> AN[Análise de preço<br/>queda real / promo falsa]
        PS --> DB[(SQLite)]
        SM --> DB
        SM -->|termux-api| HW[Bateria · Energia · Sensores]
        API[FastAPI /health /products /sensors] --> DB
    end
    PS -->|HTTPS| ML[API Mercado Livre]
    API -. Cloudflare Tunnel .-> DASH[Dashboard na Vercel]
```

Detalhes em [`docs/arquitetura.md`](docs/arquitetura.md) e decisões em [`docs/adr/`](docs/adr/README.md).

## Comandos do bot

| Comando | O que faz |
|---|---|
| `/ping` | Health check |
| `/monitorar <link> [alvo]` | Passa a acompanhar um produto do Mercado Livre |
| `/produtos` | Lista produtos e último preço |
| `/remover <id>` | Para de monitorar |
| `/status` | Leituras dos sensores do celular |

## Rodando

### No PC (desenvolvimento)
```bash
python -m venv .venv && source .venv/bin/activate
make install          # pip install -e ".[dev,api]"
cp .env.example .env  # coloque o TELEGRAM_BOT_TOKEN
make check            # lint + typecheck + testes
make run
```

### No celular (produção)
Siga o guia passo a passo: [`docs/setup-celular.md`](docs/setup-celular.md).
Resumo: instalar Termux + Termux:API + Termux:Boot (F-Droid) → `scripts/termux-setup.sh` → `.env` → pronto, inicia sozinho no boot.

## Stack (100% gratuita)

| Camada | Escolha |
|---|---|
| Runtime | Python 3.11+ no Termux (Android) |
| Bot | Telegram Bot API via `httpx` (sem SDK pesado) |
| Banco | SQLite local |
| API | FastAPI (opcional) |
| Exposição | Cloudflare Tunnel |
| Qualidade | pytest + respx, ruff, mypy `--strict`, GitHub Actions |

## Estrutura

```
src/sentinela/
├── bot/        # cliente Telegram + interpretação de comandos
├── prices/     # fontes de preço, análise e serviço
├── sensors/    # Termux:API + monitor de eventos
├── storage/    # repositório SQLite
├── api/        # FastAPI de leitura (dashboard)
└── main.py     # orquestração asyncio
tests/          # unit + integration (sem rede real)
docs/           # arquitetura, setup, roadmap, ADRs
scripts/        # setup do Termux e deploy via ADB
.claude/skills/ # skills do Claude Code usadas no desenvolvimento
```

## Desenvolvendo com Claude Code
O repositório traz skills em `.claude/skills/` que o Claude Code carrega automaticamente.
Veja [`CLAUDE.md`](CLAUDE.md) e [`.claude/skills/README.md`](.claude/skills/README.md).

## Roadmap
Veja [`docs/roadmap.md`](docs/roadmap.md).

## Licença
MIT. Skills de terceiros mantêm suas licenças (ver `.claude/skills/THIRD_PARTY_NOTICES.md`).
