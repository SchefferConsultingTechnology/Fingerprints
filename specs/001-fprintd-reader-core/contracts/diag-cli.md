# Contract: Ferramenta de diagnóstico (`tools/fingerprints-diag`)

Somente desenvolvimento (FR-023); não é instalada nem empacotada. Usa apenas a API pública do
núcleo ([core-api.md](core-api.md)).

```text
tools/fingerprints-diag [--fake CENÁRIO] [--lang pt_BR|en] [--debug] COMANDO

COMANDOS
  status                  leitor, tipo, nº de toques, dedos cadastrados
  enroll DEDO [--replace] cadastra; mostra "N de M" e a mensagem de cada toque
  verify [DEDO]           testa um dedo ou qualquer dedo
  delete DEDO             apaga um dedo
  delete-all              apaga todos os dedos do usuário atual
  fingers                 lista os ids e rótulos dos 10 dedos
```

- `DEDO` = id do fprintd (`right-index-finger`).
- `--fake` equivale a `FINGERPRINTS_FAKE_READER=CENÁRIO`.
- `--lang` escolhe o idioma (compila `po/` em diretório temporário quando necessário).
- `--debug` mostra o código técnico (`raw`) entre colchetes e ativa o log DEBUG.
- `Ctrl+C` cancela a operação; a ferramenta só sai depois do evento final (leitor liberado).

## Saída (exemplo, `--lang pt_BR`)

```text
$ tools/fingerprints-diag enroll right-index-finger
Leitor: Synaptics Sensors (encostar, 9 toques)
O sistema pode pedir sua senha.
[1/9] Ótimo! Levante o dedo e encoste de novo.
[1/9] Centralize o dedo no leitor.
...
[9/9] Pronto! Sua digital foi cadastrada.
```

## Códigos de saída

| Código | Significado |
|---|---|
| 0 | Operação concluída com sucesso (`ENROLL_COMPLETED`, `MATCH`, `DELETED`, `status` com leitor) |
| 1 | Operação terminou sem sucesso (qualquer outro `ResultKind` final) |
| 2 | Uso incorreto (argumentos) |
| 130 | Cancelado com Ctrl+C |
