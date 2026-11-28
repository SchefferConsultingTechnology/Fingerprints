# Data Model: Interface GNOME do MVP (Fase 2)

Tipos novos. Os do núcleo da Fase 1 (`Finger`, `ReaderStatus`, `ProgressEvent`, `ResultKind`…)
continuam valendo — ver `specs/001-fprintd-reader-core/data-model.md`.

## Núcleo (sem GTK) — `src/core/flows.py`

### FlowPhase

| Valor | Significado | Tela |
|---|---|---|
| `PREPARING` | pedido enviado; pode estar esperando a senha | spinner + "O sistema pode pedir sua senha" |
| `READY` | leitor esperando o dedo (`ResultKind.READY`) | "Encoste no leitor o dedo escolhido" |
| `SCANNING` | ao menos um toque recebido, não terminou | progresso + instrução do último evento |
| `SUCCEEDED` | `ENROLL_COMPLETED` / `MATCH` | confirmação + ações |
| `FAILED` | final sem sucesso (exceto cancelado) | explicação + ações |
| `CANCELLED` | cancelado por quem usa | volta para as mãos (sem tela própria) |

### Tone

`NEUTRAL` (instrução), `POSITIVE` (toque aceito, sucesso), `WARNING` (ler de novo, centralizar,
não reconhecido), `ERROR` (falhas finais).

### FlowAction

`CANCEL`, `RETRY`, `TEST_NOW`, `CHOOSE_ANOTHER`, `BACK`, `DONE`.

### FlowView (imutável)

| Campo | Tipo | Regra |
|---|---|---|
| `operation` | `OperationKind` | ENROLL ou VERIFY |
| `finger` | `Finger \| None` | `None` = qualquer dedo (teste) |
| `phase` | `FlowPhase` | |
| `progress` / `total` | int / int \| None | do último `ProgressEvent` |
| `fraction` | float 0–1 | `progress/total`; 0 se total desconhecido |
| `instruction` | str | `ProgressEvent.message` (já traduzida) |
| `tone` | `Tone` | ver tabela abaixo |
| `pulse` | bool | `True` só no `FlowView` gerado por um toque aceito (`advances`) |
| `actions` | tuple[`FlowAction`, …] | ordem = ordem dos botões; o primeiro é o sugerido |
| `result` | `ResultKind \| None` | último resultado |

### Regras de transição (`EnrollFlow` / `VerifyFlow`)

- Início: `PREPARING`, ações `(CANCEL,)`.
- `READY` → fase `READY`, ações `(CANCEL,)`.
- Evento não final → `SCANNING`; tom `POSITIVE` se `advances`, senão `WARNING`; `pulse` = `advances`.
- Final com sucesso:
  - cadastro → `SUCCEEDED`, ações `(TEST_NOW, DONE)`;
  - teste (`MATCH`) → `SUCCEEDED`, ações `(DONE, RETRY)`.
- `CANCELLED` → `CANCELLED`, ações `()`.
- Demais finais → `FAILED`, tom `ERROR` (exceto `NO_MATCH`: `WARNING`), ações por resultado:

| Resultado | Ações |
|---|---|
| `AUTH_NOT_GRANTED`, `READER_BUSY`, `TIMEOUT`, `ENROLL_FAILED`, `UNKNOWN_ERROR`, `NO_MATCH` | `(RETRY, BACK)` |
| `DUPLICATE` | `(RETRY, CHOOSE_ANOTHER)` |
| `DATA_FULL`, `DISCONNECTED`, `NO_READER`, `SERVICE_MISSING`, `NO_ENROLLED_PRINTS`, `FINGER_NOT_ENROLLED`, `FINGER_ALREADY_ENROLLED`, `OPERATION_IN_PROGRESS` | `(BACK,)` |

- `EnrollFlow` com `replace=True` repassa ao núcleo; a confirmação é da interface (FR-018).

## Núcleo (sem GTK) — `src/core/handart.py`

### HandArt

| Campo | Tipo | Regra |
|---|---|---|
| `viewbox` | (x, y, w, h) | do `<svg viewBox>` |
| `palms` | dict[`Hand`, str] | path `d` da palma de cada mão |
| `fingers` | dict[`Finger`, `FingerArt`] | os 10 obrigatórios |

### FingerArt

| Campo | Tipo | Regra |
|---|---|---|
| `outline` | str | path `d` do dedo inteiro (também área de clique) |
| `tip` | str | path `d` da ponta (recorte da digital) |
| `ridges` | tuple[str, …] | sulcos da digital, do centro para fora; ≥ 4 |
| `badge` | (x, y) | centro do selo ✓ |

Validação: `load_hand_art()` falha com `ValueError` claro se faltar algum id obrigatório
(teste garante que o `hands.svg` do repositório é válido).

## Interface (GTK) — `src/gnome/`

### FingerVisual (estado de desenho de um dedo)

| Estado | Desenho | Rótulo acessível |
|---|---|---|
| `FREE` | contorno + preenchimento neutro, ponta lisa | "{dedo}, sem digital" |
| `ENROLLED` | sulcos completos na cor de destaque + ✓ | "{dedo}, cadastrado" |
| `ACTIVE` | dedo em destaque; sulcos parciais = `fraction` | "{dedo}, cadastrando, {k} de {M}" |
| `DISABLED` | atenuado, não clicável (há operação em andamento) | "{dedo}, indisponível" |

### MainState (pilha da página principal)

`LOADING` → (`HANDS` \| `NO_READER` \| `NO_SERVICE` \| `ERROR`). "Procurar de novo" volta a
`LOADING`. Após cadastro/exclusão, `get_status()` é chamado e as mãos são atualizadas (FR-019).
