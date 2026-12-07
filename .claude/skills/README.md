# Skills do Claude Code

Ficam em `.claude/skills/` e são carregadas automaticamente pelo Claude Code ao abrir o repositório.

| Skill | Para quê |
|---|---|
| `python-testing` | Testes: TDD, pytest, fixtures, mocks, cobertura |
| `fastapi-patterns` | Desenvolvimento: API do dashboard |
| `architecture-decision-records` | Documentação: decisões em `docs/adr/` |
| `webapp-testing` | Testes: dashboard com Playwright |
| `termux-deploy` | Operação: deploy e diagnóstico no celular |

Para usá-las em **todos** os seus projetos, copie as pastas para `~/.claude/skills/`:
```bash
cp -r .claude/skills/{python-testing,fastapi-patterns,architecture-decision-records,webapp-testing} ~/.claude/skills/
```
