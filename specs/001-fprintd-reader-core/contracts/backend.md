# Contract: Backend (interno ao núcleo)

Camada fina entre `ReaderService` e o fprintd. Duas implementações com o mesmo contrato:
`FprintBackend` (`src/core/fprint.py`, D-Bus) e `FakeBackend` (`src/core/fake.py`).

## Interface

```python
class Backend(Protocol):
    # consulta
    def get_device(self, cb: Callable[[DeviceHandle | BackendError], None]) -> None
    def list_enrolled(self, dev, cb: Callable[[list[str] | BackendError], None]) -> None
    # reserva
    def claim(self, dev, cb: Callable[[None | BackendError], None]) -> None
    def release(self, dev, cb: Callable[[None | BackendError], None]) -> None
    def get_info(self, dev, cb: Callable[[ReaderInfo | BackendError], None]) -> None
        # assíncrono (o backend real lê propriedades via D-Bus); enroll_stages só após claim
    # ações
    def enroll_start(self, dev, finger_id: str, cb) -> None
    def enroll_stop(self, dev, cb) -> None
    def verify_start(self, dev, finger_id: str, cb) -> None   # "any" permitido
    def verify_stop(self, dev, cb) -> None
    def delete_finger(self, dev, finger_id: str, cb) -> None
    def delete_all(self, dev, cb) -> None
    # sinais
    def connect_status(self, dev, on_status: Callable[[str, str, bool], None]) -> Disconnect
        # on_status(signal, result, done); signal ∈ {"enroll", "verify"}
```

- `BackendError` carrega `kind: ResultKind` já classificado (tabela em data-model) e `raw: str`
  (nome do erro D-Bus).
- `FprintBackend`: usuário `""` em `claim`/`list_enrolled`; `NoEnrolledPrints` em
  `list_enrolled` vira lista vazia; tempo-limite infinito nas chamadas que podem acionar polkit
  (research R2).
- `FprintBackend` aceita uma `Gio.DBusConnection` injetada (testes com `Gio.TestDBus`); padrão é
  o barramento do sistema.

## FakeBackend

Configurável por código ou por cenário nomeado:

```python
FakeBackend(
    name="Fake Reader",
    scan_type="press",
    enroll_stages=9,
    enrolled={"right-index-finger"},
    service_missing=False,
    no_reader=False,
    errors={"claim": "AUTH_NOT_GRANTED"},  # erro por método
    enroll_script=["enroll-stage-passed", ...],  # respostas em ordem
    verify_script=["verify-retry-scan", "verify-match"],
    step_delay=0.0,  # atraso entre respostas (s)
)
```

- Sem script, o cadastro emite `enroll_stages-1` × `enroll-stage-passed` + `enroll-completed`, e o
  teste emite `verify-match` se o dedo estiver cadastrado, senão `verify-no-match`.
- Mantém estado coerente: cadastro concluído adiciona o dedo; exclusão remove; reserva dupla
  devolve `READER_BUSY`; ação sem reserva devolve `UNKNOWN_ERROR` (`ClaimDevice`).
- Registra cada chamada (`fake.calls`) para os testes verificarem `Stop`/`Release`.

### Cenários nomeados (`FINGERPRINTS_FAKE_READER=<nome>`)

| Nome | Situação |
|---|---|
| `empty` | Leitor de encostar, 9 toques, nenhum dedo |
| `enrolled` | Igual, com indicador direito e esquerdo cadastrados |
| `swipe` | Leitor de deslizar, 5 toques, com erros `swipe-too-short` no roteiro |
| `no-reader` | Serviço presente, sem leitor |
| `no-service` | Serviço ausente |
| `busy` | `claim` devolve `READER_BUSY` |
| `auth-denied` | `enroll_start`/`delete_*` devolvem `AUTH_NOT_GRANTED` |
| `flaky` | Cadastro com `not-centered`, `retry-scan` e `remove-and-retry` intercalados |
| `disconnect` | Desconecta no 4º toque |

Nos cenários interativos (uso pela ferramenta de diagnóstico ou pela interface), `step_delay`
padrão é 0,8 s para simular toques humanos.
