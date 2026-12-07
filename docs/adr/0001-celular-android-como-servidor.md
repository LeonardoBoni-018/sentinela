# ADR-0001: Celular Android (Termux) como servidor

**Data**: 2026-12-07 · **Status**: accepted

## Contexto
O projeto precisa rodar 24h, com custo zero, e ter acesso a sensores físicos. Há um Redmi Note 11 sem uso.

## Decisão
Rodar o Sentinela em Python dentro do Termux, iniciado pelo Termux:Boot.

## Alternativas consideradas
- **Render/Railway free:** os serviços "dormem" e não acessam sensores. Rejeitado.
- **Raspberry Pi:** tem custo de compra; o celular já tem bateria (nobreak natural), câmera e sensores.
- **Oracle Cloud Free Tier:** gratuito, mas sem hardware/sensores e mais distante do objetivo de IoT.

## Consequências
+ Custo zero, nobreak embutido, sensores e câmera disponíveis.
− A MIUI pode matar processos (mitigado: sem restrição de bateria + Termux:Boot + `termux-wake-lock`).
− Arquitetura ARM64: dependências com extensões nativas podem precisar compilar.
