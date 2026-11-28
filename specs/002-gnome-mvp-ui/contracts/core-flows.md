# Contract: fluxos de tela no núcleo (`fingerprints.core.flows`, `handart`)

Adições ao núcleo, sem GTK (Princípio I). Não mudam o comportamento da API da Fase 1.

```python
class EnrollFlow:
    def __init__(self, service: ReaderService, finger: Finger,
                 on_view: Callable[[FlowView], None], *, replace: bool = False)
    def start(self) -> None          # emite FlowView(PREPARING) e chama service.enroll()
    def cancel(self) -> None         # idempotente
    @property
    def view(self) -> FlowView       # último FlowView emitido

class VerifyFlow:
    def __init__(self, service: ReaderService, finger: Finger | None,
                 on_view: Callable[[FlowView], None])
    def start(self) -> None
    def cancel(self) -> None
    @property
    def view(self) -> FlowView

def view_for_event(event: ProgressEvent, previous: FlowView) -> FlowView   # pura, testável

def load_hand_art(path: str | Path) -> HandArt
```

Garantias:
- `on_view` recebe `PREPARING` de forma assíncrona (próximo ciclo do laço) após `start()`, um
  `FlowView` por `ProgressEvent` e exatamente um `FlowView` final (`SUCCEEDED`, `FAILED` ou
  `CANCELLED`).
- `FlowView.instruction` é sempre a mensagem traduzida do núcleo (Princípio III).
- `start()` de novo após final reinicia o fluxo (usado por `RETRY`).
