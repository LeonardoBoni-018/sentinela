# ADR-0005: Controlar a TV pelo infravermelho do celular

**Data**: 2026-12-08
**Status**: accepted

## Contexto
O Redmi Note 11 tem emissor infravermelho, acessível pelo `termux-infrared-transmit`.
A TV (LG UK6520PSA) respondeu ao comando de mudo enviado por ele.

## Decisão
O comando `/tv` envia códigos NEC por infravermelho. A montagem do código é pura
(`sentinela/ir/`) e o acesso ao hardware fica em `sensors/termux.py`.

## Alternativas consideradas
- Controle pela rede (webOS): confirma o estado e dispensa linha de visão, mas exige
  pareamento e não foi testado nesta TV.

## Consequências
- Nenhuma dependência nova; o mesmo caminho serve para outros aparelhos com controle remoto.
- O celular precisa ficar apontado para a TV.
- É só de ida: o bot não sabe se a TV recebeu o comando, e `energia` alterna liga/desliga.
