# Implementation Plan: Comunicação com o leitor de digitais (Fase 1)

**Branch**: `001-fprintd-reader-core` | **Date**: 2026-11-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-fprintd-reader-core/spec.md`

## Summary

Construir o núcleo `fingerprints.core`, sem interface gráfica: detecta o fprintd e o leitor, lista,
cadastra, testa e apaga digitais do usuário atual, classificando cada resposta num `ResultKind`
com mensagem orientadora em en/pt_BR. A lógica (uma operação por vez, contagem "N de N",
tempo-limite, garantia de `Stop`/`Release`) fica num `ReaderService` único, que fala com um
`Backend` trocável: `FprintBackend` (D-Bus assíncrono via Gio) ou `FakeBackend` (roteirizado).
Uma ferramenta de terminal só para desenvolvimento (`tools/fingerprints-diag`) exercita o núcleo
no leitor real. Decisões técnicas em [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 (Debian 13); manter compatível com 3.11+ (runtime GNOME do Flatpak)

**Primary Dependencies**: PyGObject 3.50 (`gi.repository.Gio`, `GLib`) — nada além da stack da constituição

**Storage**: N/A (dados biométricos ficam só no fprintd)

**Testing**: pytest (`python3-pytest`), `Gio.TestDBus` para o backend D-Bus, `msgfmt` para checar traduções

**Target Platform**: Linux com fprintd ≥ 1.94 no barramento do sistema; referência Debian 13 + Synaptics 06cb:00f0

**Project Type**: biblioteca interna (núcleo de app desktop) + ferramenta CLI de desenvolvimento

**Performance Goals**: estado do leitor (ou ausência) em < 2 s (SC-005); suíte de testes < 30 s (SC-002)

**Constraints**: nunca bloquear o laço de eventos; nunca root; nunca ver senhas; chamadas com polkit sem tempo-limite (R2)

**Scale/Scope**: 1 leitor (padrão), 1 usuário (atual), 10 dedos; ~10 módulos pequenos

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Verificação | Pré-design | Pós-design |
|---|---|---|---|
| I. Núcleo independente | Tudo em `src/core/`; só `Gio`/`GLib`; D-Bus só em `fprint.py`; callbacks simples, sem GObject/GTK (R9) | ✅ | ✅ |
| II. Sem root, sem senhas | Polkit acionado pelo fprintd; usuário `""` (R6); `Stop`/`Release` garantidos (R5); sem PAM | ✅ | ✅ |
| III. Mensagens que orientam, 2 idiomas | `ResultKind` → `message_for()` com `N_()` e tradução tardia; teste de cobertura en/pt_BR (R11, SC-001); `raw` só no log | ✅ | ✅ |
| IV. Experiência nativa | Sem telas nesta fase; núcleo já entrega progresso "N de N", tipo de leitor e não bloqueia (FR-018) | ✅ (N/A parcial) | ✅ |
| V. Testável sem leitor | `FakeBackend` na camada mais baixa + cenários nomeados; backend D-Bus testado com `Gio.TestDBus`; validação manual no Synaptics (quickstart §3) | ✅ | ✅ |
| VI. Livre e universal | SPDX em todo arquivo; nenhuma dependência nova; nenhum código do Enroll; nada de rede | ✅ | ✅ |
| VII. Simplicidade e fases | Sem Meson/telas nesta fase (R12); duas camadas justificadas pelo Princípio V; `pyproject.toml` só para ferramentas | ✅ | ✅ |

Portões de qualidade aplicáveis: `ruff check`, `ruff format --check`, `pytest`, strings com `_()`/`N_()`, `pt_BR.po` atualizado. `meson test`/appstream ainda não se aplicam.

Desvio da spec resolvido na pesquisa: "senha cancelada" e "autorização negada" viraram um único
resultado (R1); spec atualizada.

## Project Structure

### Documentation (this feature)

```text
specs/001-fprintd-reader-core/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── core-api.md      # API pública do núcleo
│   ├── backend.md       # Backend interno + FakeBackend e cenários
│   └── diag-cli.md      # ferramenta de diagnóstico
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
src/                         # pacote Python "fingerprints" (R13)
├── __init__.py
└── core/
    ├── __init__.py          # exporta a API pública (create_service, Finger, ResultKind…)
    ├── i18n.py              # domínio gettext, _(), N_(), setup()
    ├── fingers.py           # Finger, Hand, rótulos
    ├── results.py           # ResultKind, ScanType, classificação de respostas e erros D-Bus
    ├── messages.py          # message_for(): ResultKind → texto orientador
    ├── models.py            # ReaderInfo, ReaderState, ReaderStatus, ProgressEvent, OperationKind/State
    ├── backend.py           # Protocol Backend, BackendError, DeviceHandle
    ├── fprint.py            # FprintBackend (único módulo com D-Bus)
    ├── fake.py              # FakeBackend + cenários nomeados
    └── service.py           # ReaderService, Operation, create_service()

tools/
└── fingerprints-diag        # CLI de desenvolvimento (não instalada)

po/
├── LINGUAS                  # pt_BR
├── POTFILES                 # src/core/fingers.py, src/core/messages.py
└── pt_BR.po

tests/
├── conftest.py              # registra src/ como "fingerprints"; contexto GLib; fixtures do fake
├── data/
│   └── net.reactivated.Fprint.Device.xml   # cópia da interface oficial (contrato)
├── unit/
│   ├── test_fingers.py
│   ├── test_results.py
│   └── test_messages.py
├── service/
│   ├── test_status.py       # US1
│   ├── test_enroll.py       # US3
│   ├── test_verify.py       # US4
│   ├── test_delete.py       # US5
│   └── test_lifecycle.py    # uma operação por vez, cancel, timeout, close, Release garantido
├── contract/
│   └── test_fprint_dbus.py  # FprintBackend × fprintd falso em Gio.TestDBus
└── i18n/
    └── test_translations.py # SC-001

pyproject.toml               # configuração de ruff e pytest apenas
```

**Structure Decision**: projeto único. `src/` é o pacote `fingerprints`, com `core/` agora e
`gnome/` na Fase 2, como define a constituição. Testes separados por camada: unidade (tabelas
puras), serviço (lógica com `FakeBackend`), contrato (`FprintBackend` com D-Bus de teste) e i18n.

## Ordem de implementação sugerida

1. Base: `pyproject.toml`, `conftest.py`, `i18n.py`, `fingers.py`, `results.py`, `models.py`.
2. `messages.py` + `po/pt_BR.po` + teste de traduções.
3. `backend.py` + `fake.py`.
4. `service.py` por história: status (US1) → ciclo de vida/garantias → enroll (US3) → verify
   (US4) → delete (US5).
5. `fprint.py` + teste de contrato com `Gio.TestDBus`.
6. `tools/fingerprints-diag` e validação manual no Synaptics (quickstart §3).

## Complexity Tracking

> Nenhuma violação da constituição. A divisão Backend/Service é exigida pelo Princípio V e não
> conta como abstração especulativa.
