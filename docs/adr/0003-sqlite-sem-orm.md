# ADR-0003: SQLite sem ORM

**Data**: 2026-12-07 · **Status**: accepted

## Contexto
O volume de dados é pequeno (centenas de produtos, leituras a cada 10 min) e o ambiente é um celular.

## Decisão
Usar `sqlite3` da stdlib atrás de uma classe `Repository`.

## Alternativas consideradas
- **SQLAlchemy:** dependência extra, mais complexa para o volume atual.
- **Postgres (Neon free):** depende de rede; fica no roadmap como réplica para o dashboard.

## Consequências
+ Zero dependência, funciona offline, backup é copiar um arquivo.
− Migrações manuais (`CREATE TABLE IF NOT EXISTS`); revisar ao crescer.
