# CLAUDE.md: guia para o Claude Code neste repositório

## O projeto
Sentinela: agente Python que roda 24h num Android (Termux). Bot do Telegram + monitor de preços + sensores.
Leia `docs/arquitetura.md` antes de mudanças estruturais.

## Comandos
- `make install`: instala com extras dev/api
- `make check`: ruff + mypy --strict + pytest (rode antes de cada commit)
- `make run`: executa localmente (precisa de `.env`)

## Regras
- **TDD**: escreva/ajuste o teste antes da implementação (skill `python-testing`).
- Testes **nunca** acessam rede real: use `respx` para HTTP e fakes (`tests/conftest.py`).
- Código que depende do celular fica em `sensors/termux.py` e deve degradar para `None` fora do Termux.
- Dependências: mínimo possível; tudo precisa instalar no Termux (ARM64, sem compilador pesado). Justifique novas deps num ADR.
- Decisões de arquitetura → ADR em `docs/adr/` (skill `architecture-decision-records`).
- Mensagens ao usuário em **português**; código e nomes em inglês.
- Nunca versionar `.env`, tokens ou o banco `data/*.db`.
- Commits no padrão Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).

## Skills disponíveis (`.claude/skills/`)
- `python-testing`: pytest, fixtures, mocks, cobertura
- `fastapi-patterns`: camada de API
- `architecture-decision-records`: registrar decisões
- `webapp-testing`: testar o dashboard com Playwright
- `termux-deploy`: (do projeto) deploy e operação no celular via ADB/SSH
