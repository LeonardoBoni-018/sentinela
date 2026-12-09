# ADR-0006: Controlar a TV LG pela rede local (webOS)

**Data**: 2026-12-08
**Status**: accepted

## Contexto
O infravermelho (ADR-0005) exige o celular apontado para a TV. A TV usada é LG webOS e
aceita conexões de controle na porta 3001 da rede local.

## Decisão
Com `TV_HOST` definido, o `/tv` usa o protocolo SSAP por WebSocket; sem ele, continua no
infravermelho. Nova dependência: `websockets`, distribuída como wheel Python puro.

## Alternativas consideradas
- `aiowebostv`: traz `aiohttp` e mais dependências para instalar no Termux.
- Manter só o infravermelho: não resolve a linha de visão.

## Consequências
- O celular pode ficar em qualquer lugar do Wi-Fi.
- É preciso parear uma vez (`/tv parear`); a chave fica em `data/tv.json`, fora do Git.
- O certificado da TV é autoassinado e não é verificado.
- Ligar a TV usa Wake-on-LAN e depende de uma opção ativada nela.
