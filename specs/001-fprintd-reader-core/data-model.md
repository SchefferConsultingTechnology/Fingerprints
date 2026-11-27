# Data Model: Comunicação com o leitor (Fase 1)

Todos os tipos ficam em `src/core/` e não dependem de interface. Nada é persistido pelo app: os
dados biométricos ficam só no fprintd.

## Finger (`fingers.py`)

Enum com os 10 dedos.

| Campo | Tipo | Regra |
|---|---|---|
| `id` | str | Um de `left-thumb`, `left-index-finger`, `left-middle-finger`, `left-ring-finger`, `left-little-finger` e os mesmos com `right-`. Igual ao nome usado pelo fprintd. |
| `hand` | `Hand` (`LEFT`/`RIGHT`) | Derivado do id. |
| `label()` | str traduzida | Ex.: "Right index finger" / "Indicador direito". |

- `Finger.from_id(s)` rejeita ids desconhecidos (`ValueError`). `"any"` não é um `Finger`: o teste
  de "qualquer dedo" usa `finger=None`.
- Ordem estável: mão esquerda polegar→mínimo, depois mão direita polegar→mínimo.

## ScanType

`PRESS` (encostar) | `SWIPE` (deslizar) | `UNKNOWN`.

## ReaderInfo

| Campo | Tipo | Regra |
|---|---|---|
| `name` | str | Nome do produto informado pelo fprintd. |
| `scan_type` | `ScanType` | |
| `enroll_stages` | int \| None | Toques exigidos; `None` quando o leitor não informa (≤ 0). |

## ReaderState / ReaderStatus

`ReaderState`: `AVAILABLE` | `NO_READER` | `SERVICE_MISSING` | `ERROR`.

| Campo | Tipo | Regra |
|---|---|---|
| `state` | `ReaderState` | |
| `info` | `ReaderInfo` \| None | Só quando `AVAILABLE`. |
| `enrolled` | `frozenset[Finger]` | Vazio quando não há dedos ou o leitor não está disponível. |
| `result` | `ResultKind` \| None | Motivo quando não `AVAILABLE` (ex.: `NO_READER`). |
| `message` | str | Mensagem orientadora traduzida (vazia quando `AVAILABLE`). |

## ResultKind (`results.py`)

Classificação independente de idioma. `final` = encerra a operação; `advances` = conta um toque.

| ResultKind | Origem (fprintd) | final | advances |
|---|---|---|---|
| `READY` | emitido pelo núcleo quando a autorização foi concedida e o leitor passou a esperar o dedo (antes de qualquer resposta do leitor) | não | não |
| `STAGE_PASSED` | `enroll-stage-passed` | não | sim |
| `ENROLL_COMPLETED` | `enroll-completed` | sim | sim |
| `RETRY_SCAN` | `enroll-retry-scan`, `verify-retry-scan` | não | não |
| `SWIPE_TOO_SHORT` | `*-swipe-too-short` | não | não |
| `TOO_FAST` | `*-too-fast` | não | não |
| `NOT_CENTERED` | `*-finger-not-centered` | não | não |
| `REMOVE_AND_RETRY` | `*-remove-and-retry` | não | não |
| `DATA_FULL` | `enroll-data-full` | sim | não |
| `DUPLICATE` | `enroll-duplicate` | sim | não |
| `ENROLL_FAILED` | `enroll-failed` | sim | não |
| `MATCH` | `verify-match` | sim | não |
| `NO_MATCH` | `verify-no-match` | sim | não |
| `DISCONNECTED` | `*-disconnected` | sim | não |
| `UNKNOWN_ERROR` | `*-unknown-error`, erro `Internal`, `ClaimDevice`, `InvalidFingername`, qualquer resposta não mapeada | sim | não |
| `AUTH_NOT_GRANTED` | erro `PermissionDenied` | sim | não |
| `READER_BUSY` | erro `AlreadyInUse` | sim | não |
| `NO_READER` | erro `NoSuchDevice` | sim | não |
| `SERVICE_MISSING` | `ServiceUnknown`, `NameHasNoOwner`, `SpawnFailed` | sim | não |
| `OPERATION_IN_PROGRESS` | recusado pelo próprio núcleo | sim | não |
| `FINGER_ALREADY_ENROLLED` | checagem prévia do núcleo; erro `FingerAlreadyEnrolled` | sim | não |
| `NO_ENROLLED_PRINTS` | checagem prévia do núcleo; erro `NoEnrolledPrints` | sim | não |
| `FINGER_NOT_ENROLLED` | apagar dedo que não está na lista | sim | não |
| `DELETE_FAILED` | erros `PrintsNotDeleted`, `PrintsNotDeletedFromDevice` | sim | não |
| `DELETED` | exclusão concluída | sim | não |
| `TIMEOUT` | inatividade (R7) | sim | não |
| `CANCELLED` | cancelado por quem chama | sim | não |

Regras:
- Todo `ResultKind` tem mensagem em en e pt_BR (`messages.py`, SC-001).
- Respostas desconhecidas do fprintd → `UNKNOWN_ERROR`, com o código original preservado em
  `ProgressEvent.raw` e no log.
- Mensagens de `RETRY_SCAN`, `NOT_CENTERED` etc. podem variar por tipo de leitor (encostar ×
  deslizar) e por operação (cadastro × teste); `message_for(kind, operation, scan_type)` resolve.

## OperationKind / OperationState

`OperationKind`: `ENROLL` | `VERIFY` | `DELETE` | `DELETE_ALL`.

```text
             start()
 IDLE ──────────────────► CLAIMING ──ok──► WAITING_AUTH ──ok──► RUNNING
                             │                 │                  │  │
                             │erro             │erro              │  │ evento não final → RUNNING
                             ▼                 ▼                  │  ▼
                          FAILED ◄──────────────────────── final de erro
                                                                  │
                                       final de sucesso ──────────┴──► SUCCEEDED
 cancel() em CLAIMING / WAITING_AUTH / RUNNING ───────────────────────► CANCELLED
 inatividade em RUNNING ──────────────────────────────────────────────► FAILED (TIMEOUT)
```

- Ao entrar em `SUCCEEDED`, `FAILED` ou `CANCELLED`: `Stop` (se havia ação iniciada e o leitor
  não foi desconectado) e `Release` (se reservado) são chamados exatamente uma vez; depois disso
  o evento final é entregue e a operação não emite mais nada.
- `cancel()` durante `WAITING_AUTH`: a chamada pendente ao fprintd não pode ser abortada; o núcleo
  marca a operação como cancelada, ignora a resposta quando ela chegar e faz `Stop`/`Release`.
- `DELETE`/`DELETE_ALL` não têm `RUNNING` com eventos: `WAITING_AUTH` → `SUCCEEDED`/`FAILED`.
- Só uma operação ativa por `ReaderService`; outra chamada recebe `OPERATION_IN_PROGRESS`
  imediatamente, sem tocar no leitor.

## ProgressEvent

Entregue ao callback `on_event` de cadastro e teste (e o evento final de exclusão).

| Campo | Tipo | Regra |
|---|---|---|
| `operation` | `OperationKind` | |
| `kind` | `ResultKind` | |
| `final` | bool | `True` apenas no último evento da operação. |
| `succeeded` | bool | `True` só em `ENROLL_COMPLETED`, `MATCH`, `DELETED`. |
| `progress` | int | Toques aceitos até agora (cadastro); 0 no teste. |
| `total` | int \| None | `ReaderInfo.enroll_stages`. |
| `message` | str | Mensagem orientadora traduzida. |
| `raw` | str \| None | Código técnico original (somente diagnóstico; nunca exibido). |

Invariantes: `0 ≤ progress ≤ total` quando `total` é conhecido; `progress == total` em
`ENROLL_COMPLETED` quando o leitor informou um total consistente (se o leitor concluir antes, o
núcleo ajusta `progress = total`).
