# Contract: API pública do núcleo (`fingerprints.core`)

Consumidores: interface GNOME (Fase 2), futura interface KDE, ferramenta de diagnóstico.
Tipos referenciados: ver [data-model.md](../data-model.md).

## Regras gerais

- Todas as chamadas retornam imediatamente; resultados chegam por callback no
  `GLib.MainContext` padrão da thread que chamou. Quem chama precisa ter um laço GLib rodando
  (GTK já tem; testes iteram o contexto).
- Callbacks nunca são chamados de dentro da própria chamada que os registrou (sempre num ciclo
  posterior do laço), para evitar reentrância.
- Nenhuma exceção atravessa o contrato por falha do leitor/serviço: tudo vira `ResultKind`.
  Exceções só para erro de programação (ex.: `Finger` inválido, callback ausente).

## Fábrica

```python
create_service(*, backend: Backend | None = None,
               inactivity_timeout: float = 60.0) -> ReaderService
```

- `backend=None`: usa `FakeBackend` se a variável de ambiente `FINGERPRINTS_FAKE_READER` estiver
  definida (valor = nome do cenário, ver [backend.md](backend.md)); senão `FprintBackend`.
- `inactivity_timeout=0` desativa o tempo-limite.

## ReaderService

```python
class ReaderService:
    def get_status(self, on_done: Callable[[ReaderStatus], None]) -> None
    def enroll(self, finger: Finger, on_event: Callable[[ProgressEvent], None],
               *, replace: bool = False) -> Operation
    def verify(self, finger: Finger | None, on_event: Callable[[ProgressEvent], None]) -> Operation
    def delete(self, finger: Finger, on_event: Callable[[ProgressEvent], None]) -> Operation
    def delete_all(self, on_event: Callable[[ProgressEvent], None]) -> Operation
    @property
    def busy(self) -> bool
    def close(self) -> None
```

| Método | Comportamento garantido |
|---|---|
| `get_status` | Não reserva o leitor por mais que o necessário para ler `enroll_stages` (Claim/Release curto, sem ação). Sempre entrega um `ReaderStatus` (FR-001..003). Se houver operação ativa, usa os dados já conhecidos sem tocar no leitor. |
| `enroll` | Se `busy` → evento final `OPERATION_IN_PROGRESS`. Se o dedo já está cadastrado e `replace=False` → evento final `FINGER_ALREADY_ENROLLED` sem tocar no leitor (FR-008). Com `replace=True` apaga o dedo e então cadastra. Emite um `ProgressEvent` por resposta do leitor; último evento tem `final=True` (FR-005..007). |
| (cadastro e teste) | Depois da autorização, o primeiro evento é `READY` (não final, progresso 0, mensagem "encoste/deslize o dedo…"): é o momento de pedir o toque. Não é emitido se a operação for recusada antes. |
| `verify` | `finger=None` testa qualquer dedo. Sem dedos cadastrados → `NO_ENROLLED_PRINTS` sem tocar no leitor (FR-011). Respostas de nova leitura geram eventos não finais (FR-010). |
| `delete` | Dedo não cadastrado → `FINGER_NOT_ENROLLED` sem tocar no leitor. Sucesso → `DELETED` (FR-012). |
| `delete_all` | Sucesso → `DELETED`, inclusive quando já não havia dedos. |
| `busy` | `True` enquanto houver operação não finalizada. |
| `close` | Cancela a operação ativa (com `Stop`/`Release`) e impede novas chamadas. Idempotente. |

## Operation

```python
class Operation:
    kind: OperationKind
    state: OperationState
    def cancel(self) -> None
```

- `cancel()` é idempotente; numa operação já finalizada não faz nada.
- Após `cancel()`, o callback recebe exatamente um evento final `CANCELLED` (a menos que um evento
  final já tenha sido entregue).
- Operações recusadas (`OPERATION_IN_PROGRESS`, checagens prévias) retornam um `Operation` já em
  estado final.

## Fingers e mensagens

```python
class Finger(Enum): ...            # ver data-model
    def label(self) -> str
    @classmethod
    def from_id(cls, s: str) -> "Finger"

def message_for(kind: ResultKind, operation: OperationKind | None = None,
                scan_type: ScanType = ScanType.UNKNOWN) -> str
```

- `message_for` sempre retorna texto não vazio, traduzido no idioma ativo, sem códigos técnicos.

## Internacionalização

```python
i18n.setup(localedir: str | None = None, languages: list[str] | None = None) -> None
```

- Configura o domínio `fingerprints`. Sem chamada, mensagens saem em inglês (msgid).
- A interface GNOME chamará isto no início (Fase 2); testes chamam com `po` compilado.

## Logging

- Logger `fingerprints.core`. Nível DEBUG registra códigos crus do fprintd e transições de estado.
  Nunca registra senhas (o núcleo não as vê) nem dados biométricos.
