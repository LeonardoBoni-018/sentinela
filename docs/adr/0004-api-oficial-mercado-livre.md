# ADR-0004: API oficial do Mercado Livre em vez de scraping

**Data**: 2026-12-07 · **Status**: accepted

## Contexto
Precisamos de preços confiáveis sem violar termos de uso nem quebrar a cada mudança de HTML.

## Decisão
Consultar `GET https://api.mercadolibre.com/items/{id}`, com token OAuth opcional (`MELI_ACCESS_TOKEN`).
Outras lojas entram como novas implementações de `PriceSource`.

## Alternativas consideradas
- **Scraping do HTML:** frágil e sujeito a bloqueio.
- **Scraping do LinkedIn (para vagas):** proibido pelos termos; usaremos fontes abertas (ver roadmap).

## Consequências
+ Dados estruturados e estáveis.
− O Mercado Livre pode exigir autenticação em alguns endpoints; nesse caso, gerar um app gratuito em developers.mercadolivre.com.br e preencher o token.
