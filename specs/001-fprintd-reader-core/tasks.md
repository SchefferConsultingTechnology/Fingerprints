---

description: "Task list for 001-fprintd-reader-core"
---

# Tasks: Comunicação com o leitor de digitais (Fase 1)

**Input**: Design documents from `specs/001-fprintd-reader-core/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: OBRIGATÓRIOS. A constituição (Princípio V) exige testes do núcleo com leitor simulado,
escritos antes ou junto da implementação; a spec pede cobertura de todos os cenários (SC-002).
Escreva os testes de cada fase primeiro e confirme que falham.

**Organization**: tarefas agrupadas por história da spec (US1…US5).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa incompleta)
- **[Story]**: história da spec (US1 status, US2 leitor simulado, US3 cadastro, US4 teste,
  US5 exclusão)

## Regras válidas para TODAS as tarefas

- Todo arquivo `.py` e `tools/fingerprints-diag` começa com
  `# SPDX-License-Identifier: GPL-3.0-or-later`.
- `src/` é o pacote `fingerprints`; dentro dele só imports relativos (`from .results import …`).
- `src/core/` importa só a biblioteca padrão e `from gi.repository import Gio, GLib`
  (com `gi.require_version` não necessário para Gio/GLib). Nada de Gtk/Adw/GObject signals.
- Gio/D-Bus apenas em `src/core/fprint.py` (Princípio I).
- Toda string para o usuário com `_()` ou `N_()` de `src/core/i18n.py`; msgids em inglês.
- Callbacks nunca são chamados de forma síncrona dentro da chamada que os registrou
  (use `GLib.idle_add`).
- Testes iteram o `GLib.MainContext.default()` com o helper `run_until()` do `conftest.py`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: esqueleto do projeto e ferramentas

- [X] T001 Criar `pyproject.toml` só com configuração de ferramentas: `[tool.ruff]` (line-length 100, target-version "py311", `lint.select = ["E","F","W","I","UP","B","SIM"]`, incluir `tools/fingerprints-diag` via `extend-include`, `extend-exclude = [".specify"]` para ignorar os scripts do Spec Kit) e `[tool.pytest.ini_options]` (`testpaths = ["tests"]`, `addopts = "-q"`) em pyproject.toml
- [X] T002 [P] Criar `src/__init__.py` (docstring "Fingerprints app package") e `src/core/__init__.py` (vazio por enquanto, só SPDX + docstring); apagar `src/core/.gitkeep` e `tests/.gitkeep`
- [X] T003 [P] Criar `tests/conftest.py`: registrar `src/` como pacote `fingerprints` com `importlib.util.spec_from_file_location("fingerprints", SRC / "__init__.py", submodule_search_locations=[str(SRC)])` + `sys.modules`; helper `run_until(predicate, timeout=2.0)` que itera `GLib.MainContext.default().iteration(False)` até o predicado ser verdadeiro ou estourar (falha o teste); fixture autouse que drena o contexto ao fim de cada teste
- [X] T004 [P] Copiar `/usr/share/dbus-1/interfaces/net.reactivated.Fprint.Device.xml` e `net.reactivated.Fprint.Manager.xml` para `tests/data/` (contrato oficial do fprintd 1.94.5)
- [X] T005 [P] Criar `po/POTFILES` com `src/core/fingers.py`, `src/core/messages.py` e `tools/fingerprints-diag` (um por linha); manter `po/LINGUAS` com `pt_BR`
- [X] T006 [P] Criar esqueleto executável `tools/fingerprints-diag` (shebang `#!/usr/bin/env python3`, `chmod +x`): registra `src/` como `fingerprints` como em T003, `argparse` com opções `--fake`, `--lang`, `--debug` e subcomandos `status`, `fingers`, `enroll`, `verify`, `delete`, `delete-all` ainda imprimindo "not implemented" com código 2, conforme contracts/diag-cli.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: tipos, classificação, mensagens, traduções, backend falso e o executor de operações,
usados por todas as histórias

**⚠️ CRITICAL**: nenhuma história começa antes desta fase

### Tests (escrever primeiro)

- [X] T007 [P] Testar dedos em tests/unit/test_fingers.py: 10 membros na ordem esquerda polegar→mínimo e depois direita; `id` igual aos nomes do fprintd; `hand` correto; `Finger.from_id("right-index-finger")` funciona; `from_id("any")` e id desconhecido levantam `ValueError`; `label()` não vazio
- [X] T008 [P] Testar classificação em tests/unit/test_results.py: cada string de status da tabela de data-model.md (`enroll-*` e `verify-*`, incluindo `*-too-fast`) mapeia para o `ResultKind` certo com `final`/`advances` da tabela; string desconhecida → `UNKNOWN_ERROR`; nomes de erro D-Bus (`net.reactivated.Fprint.Error.PermissionDenied`→`AUTH_NOT_GRANTED`, `AlreadyInUse`→`READER_BUSY`, `NoSuchDevice`→`NO_READER`, `FingerAlreadyEnrolled`→`FINGER_ALREADY_ENROLLED`, `NoEnrolledPrints`→`NO_ENROLLED_PRINTS`, `PrintsNotDeleted`/`PrintsNotDeletedFromDevice`→`DELETE_FAILED`, `Internal`/`ClaimDevice`/`InvalidFingername`→`UNKNOWN_ERROR`, `org.freedesktop.DBus.Error.ServiceUnknown`/`NameHasNoOwner`/`SpawnFailed`→`SERVICE_MISSING`, desconhecido→`UNKNOWN_ERROR`)
- [X] T009 [P] Testar mensagens em tests/unit/test_messages.py: `message_for` devolve texto não vazio para todo `ResultKind` × (`None` + cada `OperationKind`) × cada `ScanType`; nenhum texto contém `net.reactivated`, `enroll-`, `verify-` ou `_`; mensagens de nova leitura diferem entre `PRESS` ("touch") e `SWIPE` ("swipe"); `MATCH`/`NO_MATCH` só fazem sentido em `VERIFY` e `STAGE_PASSED` em `ENROLL` (ainda assim retornam texto em outros contextos)
- [X] T010 [P] Testar traduções em tests/i18n/test_translations.py: rodar `msgfmt --check -o <tmp>/pt_BR/LC_MESSAGES/fingerprints.mo po/pt_BR.po`; rodar `xgettext --language=Python --keyword=_ --keyword=N_ --files-from=po/POTFILES -o <tmp>/fingerprints.pot`; `msgcmp po/pt_BR.po <tmp>/fingerprints.pot` deve sair com 0 (nenhum msgid faltando); `msgattrib --untranslated po/pt_BR.po` e `msgattrib --only-fuzzy po/pt_BR.po` não devem listar entradas além do cabeçalho; com `i18n.setup(localedir=<tmp>, languages=["pt_BR"])`, `message_for(ResultKind.ENROLL_COMPLETED, OperationKind.ENROLL)` == "Pronto! Sua digital foi cadastrada."; restaurar inglês ao fim (SC-001)

### Implementation

- [X] T011 Implementar src/core/i18n.py: `DOMAIN = "fingerprints"`; `N_(s) = s`; `_()` que delega a um objeto de tradução de módulo (padrão `gettext.NullTranslations()`); `setup(localedir=None, languages=None)` que troca esse objeto por `gettext.translation(DOMAIN, localedir, languages, fallback=True)`
- [X] T012 [P] Implementar src/core/fingers.py: `Hand` (`LEFT`, `RIGHT`), `Finger` (`Enum` com valor = id do fprintd, propriedade `hand`, `label()` traduzida a partir de tabela `N_()`: "Left thumb"…"Right little finger"), `Finger.from_id()`
- [X] T013 [P] Implementar src/core/results.py: `ScanType` (`PRESS`, `SWIPE`, `UNKNOWN`, `from_fprintd(str)`), `ResultKind` (todos os membros de data-model.md com propriedades `final` e `advances`), `classify_status(s: str) -> ResultKind`, `classify_dbus_error(name: str) -> ResultKind` e constantes com os nomes de erro do fprintd
- [X] T014 Implementar src/core/models.py (depende de T012, T013): dataclasses `frozen=True` `ReaderInfo(name, scan_type, enroll_stages: int | None)`, `ReaderStatus(state, info, enrolled: frozenset[Finger], result, message)`, `ProgressEvent(operation, kind, final, succeeded, progress, total, message, raw)`; enums `ReaderState`, `OperationKind`, `OperationState` conforme data-model.md
- [X] T015 Implementar src/core/messages.py (depende de T011, T013): `message_for(kind, operation=None, scan_type=ScanType.UNKNOWN)` com textos em inglês equivalentes à tabela do PDF em docs/ (ex.: STAGE_PASSED "Great! Lift your finger and touch the reader again.", NOT_CENTERED "Center your finger on the reader.", AUTH_NOT_GRANTED "The action was not authorized. Try again and enter your password when the system asks. If no password is requested, ask an administrator for permission.", SERVICE_MISSING "The fingerprint service is not installed. Install the fprintd package (on Debian or Ubuntu: sudo apt install fprintd libpam-fprintd).", NO_READER "No fingerprint reader was found. Check that it is connected and supported.", READER_BUSY "The reader is being used by another program. Close it and try again.", TIMEOUT, CANCELLED, DELETED, FINGER_ALREADY_ENROLLED, NO_ENROLLED_PRINTS etc.); variações PRESS/SWIPE e ENROLL/VERIFY; fallback genérico "Something went wrong. Let's try again."
- [X] T016 Criar po/pt_BR.po (depende de T012, T015): gerar com `xgettext --language=Python --keyword=_ --keyword=N_ --files-from=po/POTFILES --from-code=UTF-8 --package-name=fingerprints -o po/fingerprints.pot` e `msginit --no-translator -l pt_BR -i po/fingerprints.pot -o po/pt_BR.po`; traduzir todas as entradas usando os textos em português do PDF em docs/ (ex.: "Ótimo! Levante o dedo e encoste de novo.", "Centralize o dedo no leitor.", "Pronto! Sua digital foi cadastrada.", rótulos "Polegar esquerdo"…"Mínimo direito"); adicionar `po/fingerprints.pot` ao `.gitignore`
- [X] T017 Implementar src/core/backend.py: `BackendError(kind: ResultKind, raw: str)` (exceção/valor), `DeviceHandle` (opaco), `Backend` (`typing.Protocol`) com os métodos de contracts/backend.md e `connect_status(dev, on_status) -> Callable[[], None]`
- [X] T018 Implementar src/core/fake.py (depende de T013, T017): `FakeBackend` com os parâmetros de contracts/backend.md; estado coerente (cadastro concluído adiciona dedo; exclusão remove; `claim` duplo → `READER_BUSY`; ação sem `claim` → `BackendError(UNKNOWN_ERROR, "…ClaimDevice")`); erros por método via `errors={"claim": ResultKind.X, …}`; roteiros padrão (N-1 × `enroll-stage-passed` + `enroll-completed`; `verify-match` se dedo cadastrado ou "any" com algum cadastrado, senão `verify-no-match`); respostas entregues por `GLib.timeout_add(step_delay)`/`idle_add`; `calls: list[str]` com o nome de cada método chamado; após `*-disconnected` o dispositivo passa a recusar tudo
- [X] T019 Testar o executor de operações em tests/service/test_lifecycle.py (usar `ScanOperation` de src/core/service.py diretamente com `FakeBackend` e as funções verify_start/verify_stop do fake): segunda operação enquanto `busy` → evento final `OPERATION_IN_PROGRESS` sem novas chamadas ao backend; `cancel()` em CLAIMING, WAITING_AUTH (resposta do start chega depois e é ignorada) e RUNNING → exatamente um evento final `CANCELLED`, e `*_stop` (se a ação iniciou) e `release` chamados exatamente uma vez; `cancel()` idempotente; inatividade (`inactivity_timeout=0.05`) → `TIMEOUT` + stop + release; `inactivity_timeout=0` nunca expira; erro no `claim` → evento final com o `ResultKind` do erro e **sem** `release`; `DISCONNECTED` → final sem `stop`/`release`; `close()` cancela a ativa e faz chamadas seguintes terminarem com `CANCELLED`; nenhum callback chamado de forma síncrona; SC-003
- [X] T020 Implementar src/core/service.py (depende de T014, T015, T017, T018): `Operation` (kind, state, `cancel()`), `ScanOperation` (máquina de estados de data-model.md: CLAIMING → WAITING_AUTH → RUNNING → SUCCEEDED/FAILED/CANCELLED; `Stop` e `Release` exatamente uma vez; cancelamento durante chamada pendente; tempo-limite de inatividade com `GLib.timeout_add`, reiniciado a cada status), `ReaderService(backend, inactivity_timeout)` com `busy`, `close()` e trava de uma operação por vez; `create_service(*, backend=None, inactivity_timeout=60.0)` (por enquanto exige `backend` ou usa `FprintBackend`); logging em `logging.getLogger("fingerprints.core")` com códigos crus em DEBUG

**Checkpoint**: `python3 -m pytest tests/unit tests/i18n tests/service/test_lifecycle.py` verde

---

## Phase 3: User Story 1 - Saber se há leitor e quais dedos já estão cadastrados (Priority: P1) 🎯 MVP

**Goal**: `get_status()` informa leitor (nome, tipo, toques), dedos cadastrados ou o motivo da
ausência, com o leitor real e o simulado

**Independent Test**: tests/service/test_status.py verde com `FakeBackend`; no Synaptics,
`tools/fingerprints-diag --lang pt_BR status` mostra "Synaptics Sensors", encostar, 9 toques e o
indicador direito

### Tests for User Story 1

- [X] T021 [P] [US1] Testar status em tests/service/test_status.py: leitor com indicador direito → `AVAILABLE`, `info` (nome, `PRESS`, 9) e `enrolled == {Finger.RIGHT_INDEX_FINGER}`; sem dedos → `enrolled` vazio, sem erro; `no_reader` → `NO_READER` com `message` não vazia; `service_missing` → `SERVICE_MISSING`; `enroll_stages` lido após `claim` e seguido de `release` (verificar `fake.calls`); `get_status` com operação ativa não chama o backend e usa dados conhecidos; `enroll_stages` ≤ 0 → `None`
- [X] T022 [P] [US1] Criar fprintd falso em tests/contract/fake_fprintd.py: usando `Gio.TestDBus` (barramento privado), exportar `/net/reactivated/Fprint/Manager` e `/net/reactivated/Fprint/Device/0` com as interfaces de tests/data/*.xml (`Gio.DBusNodeInfo.new_for_xml`), adquirir o nome `net.reactivated.Fprint`, responder métodos a partir de um dicionário configurável (retornos, erros D-Bus por método, propriedades `name`/`scan-type`/`num-enroll-stages`), registrar chamadas com argumentos e permitir emitir `EnrollStatus`/`VerifyStatus`; fixture pytest que devolve `(server, connection)`
- [X] T023 [P] [US1] Testar FprintBackend (consulta) em tests/contract/test_fprint_dbus.py: `get_device` ok; `NoSuchDevice` → `BackendError(NO_READER)`; nome `net.reactivated.Fprint` sem dono → `SERVICE_MISSING`; `list_enrolled` envia usuário `""` e converte `NoEnrolledPrints` em `[]`; `claim("")`/`release`; `get_info` após `claim` devolve nome, `ScanType.PRESS` e 9

### Implementation for User Story 1

- [X] T024 [US1] Implementar consulta e reserva em src/core/fprint.py: `FprintBackend(connection: Gio.DBusConnection | None = None)` com conexão preguiçosa ao barramento do sistema (`Gio.bus_get` assíncrono só na primeira chamada); `get_device` (`Manager.GetDefaultDevice` com autostart; proxy do dispositivo), `list_enrolled` (`ListEnrolledFingers("")`), `claim` (`Claim("")`, timeout `GLib.MAXINT` — research R2), `release`, `get_info` (após claim, ler propriedades via `org.freedesktop.DBus.Properties.GetAll`); erros via `classify_dbus_error(Gio.DBusError.get_remote_error(err))`
- [X] T025 [US1] Implementar `ReaderService.get_status(on_done)` em src/core/service.py conforme contracts/core-api.md (get_device → list_enrolled → claim → get_info → release; mapear erros para `ReaderStatus` com `message_for`)
- [X] T026 [US1] Implementar subcomandos `status` e `fingers` em tools/fingerprints-diag (saída traduzível com `_()`: "Reader: {name} ({type}, {n} touches)", "Enrolled fingers:" + rótulos; motivo da ausência; códigos de saída de contracts/diag-cli.md); adicionar as novas strings em po/pt_BR.po
- [X] T027 [US1] Validar no leitor real: `tools/fingerprints-diag --lang pt_BR status` (quickstart.md §3, passo 1) e registrar o resultado na seção Notes deste arquivo

**Checkpoint**: US1 funciona com o simulado e com o Synaptics

---

## Phase 4: User Story 2 - Desenvolver e testar sem o leitor físico (Priority: P1)

**Goal**: cenários nomeados do leitor simulado, seleção por variável de ambiente e uso na
ferramenta de diagnóstico

**Independent Test**: `python3 -m pytest` verde numa máquina sem leitor e sem fprintd;
`tools/fingerprints-diag --fake no-service --lang pt_BR status` explica como instalar o fprintd

### Tests for User Story 2

- [X] T028 [P] [US2] Testar o FakeBackend em tests/unit/test_fake_backend.py: cadastro concluído adiciona o dedo; exclusão remove; `claim` duplo → `READER_BUSY`; ação sem claim → `UNKNOWN_ERROR` com `raw` terminando em `ClaimDevice`; `calls` registra a ordem; após desconexão tudo falha com `DISCONNECTED`
- [X] T029 [P] [US2] Testar cenários e fábrica em tests/service/test_fake_scenarios.py: cada cenário de contracts/backend.md (`empty`, `enrolled`, `swipe`, `no-reader`, `no-service`, `busy`, `auth-denied`, `flaky`, `disconnect`) tem o comportamento documentado via `get_status` e o roteiro esperado; `create_service()` com `FINGERPRINTS_FAKE_READER=empty` (monkeypatch) usa `FakeBackend`; nome desconhecido → `ValueError` listando os nomes válidos; sem a variável → `FprintBackend` criado sem conectar ao barramento

### Implementation for User Story 2

- [X] T030 [US2] Adicionar `SCENARIOS` e `FakeBackend.from_scenario(name, *, interactive=False)` em src/core/fake.py (`interactive=True` usa `step_delay=0.8`)
- [X] T031 [US2] Fazer `create_service()` ler `FINGERPRINTS_FAKE_READER` em src/core/service.py (`interactive=True` quando a variável vier de uso manual; testes passam `backend=` explicitamente)
- [X] T032 [US2] Implementar `--fake` (define o cenário interativo), `--lang` (compila `po/<lang>.po` com `msgfmt` num `tempfile.TemporaryDirectory` e chama `i18n.setup`) e `--debug` (mostra `raw` entre colchetes e ativa logging DEBUG) em tools/fingerprints-diag

**Checkpoint**: todo o desenvolvimento seguinte pode ser feito sem o sensor

---

## Phase 5: User Story 3 - Cadastrar uma digital com progresso e orientação (Priority: P2)

**Goal**: `enroll()` com progresso "N de N", mensagens orientadoras, cancelamento, substituição
confirmada e todos os erros

**Independent Test**: tests/service/test_enroll.py verde; no Synaptics,
`tools/fingerprints-diag --lang pt_BR enroll left-index-finger` vai de [1/9] a [9/9]

### Tests for User Story 3

- [X] T033 [P] [US3] Testar cadastro em tests/service/test_enroll.py: 8 × stage-passed + completed → eventos com progresso 1…9, total 9, último `final=True`, `succeeded=True`, mensagem de conclusão, dedo passa a constar; `not-centered` não avança progresso e usa a mensagem de centralizar; `AUTH_NOT_GRANTED` no `enroll_start` → final sem dedo gravado, `release` chamado; `cancel()` no meio → `CANCELLED`, `enroll_stop` + `release`, dedo não gravado; dedo já cadastrado com `replace=False` → `FINGER_ALREADY_ENROLLED` sem `claim`; `replace=True` → `delete_finger` antes de `enroll_start`; `DATA_FULL`, `DUPLICATE`, `ENROLL_FAILED`, `UNKNOWN_ERROR` (status desconhecido com `raw` preservado); `DISCONNECTED` sem `enroll_stop`/`release`; `READER_BUSY` no claim; total `None` → progresso sem total; `completed` antes do total → `progress == total`
- [X] T034 [P] [US3] Testar FprintBackend (cadastro) em tests/contract/test_fprint_dbus.py: `enroll_start(finger)`/`enroll_stop`; sinal `EnrollStatus` emitido pelo servidor chega ao `connect_status` como `("enroll", result, done)`; desconectar o callback para de receber; `FingerAlreadyEnrolled` → `FINGER_ALREADY_ENROLLED`; `PermissionDenied` → `AUTH_NOT_GRANTED`; resposta atrasada 1 s do servidor não gera erro

### Implementation for User Story 3

- [X] T035 [US3] Implementar `enroll_start`, `enroll_stop` e `connect_status` (assinatura de `EnrollStatus` e `VerifyStatus` no objeto do dispositivo via `connection.signal_subscribe`, devolvendo função que cancela a assinatura) em src/core/fprint.py; `EnrollStart` com timeout `GLib.MAXINT`
- [X] T036 [US3] Implementar `ReaderService.enroll(finger, on_event, *, replace=False)` em src/core/service.py conforme contracts/core-api.md e research R3/R4 (checagem prévia da lista; substituição = `delete_finger` dentro da mesma reserva; contagem com `advances`)
- [X] T037 [US3] Implementar `enroll DEDO [--replace]` em tools/fingerprints-diag: imprime cabeçalho do leitor e "The system may ask for your password." antes de começar; uma linha `[n/total] mensagem` por evento; Ctrl+C (`signal.SIGINT` via `GLib.unix_signal_add`) chama `cancel()` e espera o evento final, saindo com 130; strings novas em po/pt_BR.po
- [X] T038 [US3] Validar no leitor real os passos 2, 4, 5, 6 e 9 do quickstart.md §3 e registrar em Notes

**Checkpoint**: cadastro completo pelo núcleo, sem `fprintd-enroll`

---

## Phase 6: User Story 4 - Testar uma digital cadastrada (Priority: P3)

**Goal**: `verify()` de um dedo ou de qualquer dedo, aguardando novas leituras até o resultado final

**Independent Test**: tests/service/test_verify.py verde; no Synaptics,
`tools/fingerprints-diag --lang pt_BR verify left-index-finger` reconhece

### Tests for User Story 4

- [X] T039 [P] [US4] Testar teste de digital em tests/service/test_verify.py: `verify-retry-scan` + `verify-match` → evento não final com mensagem de encostar de novo e depois `MATCH` final `succeeded=True`; `verify-no-match` → `NO_MATCH` final com orientação; `finger=None` chama `verify_start("any")`; sem dedos cadastrados → `NO_ENROLLED_PRINTS` sem `claim`; `verify_stop` + `release` em todos os términos exceto `DISCONNECTED`; `READER_BUSY`
- [X] T040 [P] [US4] Testar FprintBackend (verificação) em tests/contract/test_fprint_dbus.py: `verify_start("any")`/`verify_stop`; `VerifyStatus` chega como `("verify", result, done)`; `NoEnrolledPrints` no `VerifyStart` → `NO_ENROLLED_PRINTS`

### Implementation for User Story 4

- [X] T041 [US4] Implementar `verify_start` (timeout `GLib.MAXINT`) e `verify_stop` em src/core/fprint.py
- [X] T042 [US4] Implementar `ReaderService.verify(finger, on_event)` em src/core/service.py conforme contracts/core-api.md
- [X] T043 [US4] Implementar `verify [DEDO]` em tools/fingerprints-diag (uma linha por evento; Ctrl+C como em T037); strings novas em po/pt_BR.po
- [X] T044 [US4] Validar no leitor real os passos 3 e 7 do quickstart.md §3 e registrar em Notes

**Checkpoint**: teste de digital funcionando

---

## Phase 7: User Story 5 - Apagar digitais (Priority: P3)

**Goal**: `delete()` e `delete_all()` com confirmação do resultado e autorização tratada

**Independent Test**: tests/service/test_delete.py verde; no Synaptics,
`tools/fingerprints-diag --lang pt_BR delete left-index-finger` e `status` mostra só o indicador
direito

### Tests for User Story 5

- [X] T045 [P] [US5] Testar exclusão em tests/service/test_delete.py: três dedos, apagar um → `DELETED` e lista com dois; `delete_all` → lista vazia (também `DELETED` quando já vazia); `AUTH_NOT_GRANTED` → nada apagado, `release` chamado; dedo não cadastrado → `FINGER_NOT_ENROLLED` sem `claim`; `DELETE_FAILED`; `READER_BUSY`
- [X] T046 [P] [US5] Testar FprintBackend (exclusão) em tests/contract/test_fprint_dbus.py: `delete_finger` chama `DeleteEnrolledFinger(finger)` e `delete_all` chama `DeleteEnrolledFingers2()` com o dispositivo reservado; `PrintsNotDeleted` → `DELETE_FAILED`

### Implementation for User Story 5

- [X] T047 [US5] Implementar `delete_finger` e `delete_all` (timeout `GLib.MAXINT`) em src/core/fprint.py
- [X] T048 [US5] Implementar `ReaderService.delete(finger, on_event)` e `delete_all(on_event)` em src/core/service.py (claim → delete → release; evento final único)
- [X] T049 [US5] Implementar `delete DEDO` e `delete-all` em tools/fingerprints-diag; strings novas em po/pt_BR.po
- [X] T050 [US5] Validar no leitor real o passo 8 do quickstart.md §3 e registrar em Notes

**Checkpoint**: todas as histórias funcionando de forma independente

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T051 [P] Exportar a API pública em src/core/__init__.py com `__all__` (`create_service`, `ReaderService`, `Operation`, `Finger`, `Hand`, `ResultKind`, `ScanType`, `ReaderInfo`, `ReaderState`, `ReaderStatus`, `ProgressEvent`, `OperationKind`, `OperationState`, `message_for`, `i18n`) conforme contracts/core-api.md
- [X] T052 [P] Criar tests/unit/test_conformance.py: varrer `src/core/*.py` com `ast` e falhar se importar `Gtk`, `Adw`, `Gdk`, `PySide6` ou `PyQt*`; falhar se `Gio.DBus`/`Gio.bus_get` aparecer fora de `src/core/fprint.py`; todo `.py` em src/, tests/ e `tools/fingerprints-diag` tem o cabeçalho SPDX (Princípios I e VI)
- [X] T053 Regenerar `po/fingerprints.pot` e conferir que po/pt_BR.po está 100% traduzido (`msgfmt --statistics po/pt_BR.po`)
- [X] T054 [P] Atualizar a seção "Desenvolvimento" do README.md com `sudo apt install python3-pytest ruff`, `python3 -m pytest` e exemplos de `tools/fingerprints-diag --fake …`
- [X] T055 Rodar `ruff check . && ruff format --check .` e `python3 -m pytest` (medir tempo < 30 s, SC-002) e executar quickstart.md §1, §2 e §4; corrigir o que falhar

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sem dependências
- **Foundational (Phase 2)**: depende do Setup — BLOQUEIA todas as histórias
- **US1 (Phase 3)**: depende da Foundational; cria o fprintd falso (T022) usado pelos testes de contrato de US3–US5
- **US2 (Phase 4)**: depende da Foundational; T032 depende de T026 (mesmo arquivo da CLI)
- **US3, US4, US5 (Phases 5–7)**: dependem da Foundational e de T022/T024 (FprintBackend base); entre si são independentes, mas tocam os mesmos arquivos (`fprint.py`, `service.py`, CLI, `test_fprint_dbus.py`), então execute-as em sequência
- **Polish (Phase 8)**: depois das histórias desejadas

### Within Each User Story

- Testes primeiro, falhando → backend D-Bus → serviço → CLI → validação manual

### Parallel Opportunities

- Setup: T002–T006 em paralelo
- Foundational: T007–T010 (testes) em paralelo; T012 e T013 em paralelo
- US1: T021, T022, T023 em paralelo
- US2: T028 e T029 em paralelo
- US3/US4/US5: os dois testes de cada fase em paralelo
- Polish: T051, T052, T054 em paralelo

---

## Parallel Example: User Story 1

```bash
Task: "Testar status em tests/service/test_status.py"
Task: "Criar fprintd falso em tests/contract/fake_fprintd.py"
Task: "Testar FprintBackend (consulta) em tests/contract/test_fprint_dbus.py"
```

## Parallel Example: Foundational

```bash
Task: "Testar dedos em tests/unit/test_fingers.py"
Task: "Testar classificação em tests/unit/test_results.py"
Task: "Testar mensagens em tests/unit/test_messages.py"
Task: "Testar traduções em tests/i18n/test_translations.py"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 + Phase 2
2. Phase 3 (US1): `status` funcionando no Synaptics
3. **PARAR e VALIDAR**: o núcleo já detecta leitor, serviço e dedos

### Incremental Delivery

1. Setup + Foundational → base testada
2. US1 → status real · US2 → desenvolvimento sem sensor
3. US3 → cadastro · US4 → teste · US5 → exclusão
4. Polish → conformidade e quickstart completo; Fase 1 do roteiro concluída

---

## Notes

- [P] = arquivos diferentes, sem dependências pendentes
- Commit em formato Conventional Commits ao fim de cada tarefa ou grupo lógico
- Resultados das validações manuais no Synaptics (T027, T038, T044, T050) são registrados aqui

### Validações no leitor real (Synaptics 06cb:00f0)

- **T027 (2026-11-27)**: `tools/fingerprints-diag --lang pt_BR status` →
  "Leitor: Synaptics Sensors (encostar, 9 toques) / Dedos cadastrados: Indicador direito",
  código de saída 0. ✅
- **T038 parcial (2026-11-27)**: `enroll left-index-finger` → [1/9]…[9/9] "Pronto!", com duas
  leituras falhas no 3º toque que não avançaram o contador ("Não deu para ler. Encoste o dedo de
  novo.") ✅. Ao encostar um dedo já cadastrado em outra posição, o Synaptics respondeu
  `enroll-duplicate` já no 1º toque → "Esse dedo já está cadastrado. Escolha outro dedo…" ✅
  (o leitor detecta o dedo errado; vale como dica de UX para a Fase 2).
  Pendentes: cancelar a janela de senha (passo 4), aviso de dedo já cadastrado sem `--replace`
  (passo 5), Ctrl+C (passo 6), inatividade de 60 s (passo 9).
- **T044 parcial**: `verify left-index-finger` sem digital → "Esse dedo ainda não tem digital…"
  sem acionar o leitor ✅. Pendentes: reconhecimento (passo 3) e leitor em uso (passo 7).
- **T050 (2026-11-27)**: `delete left-index-finger` → "Digital apagada."; `status` voltou a só o
  indicador direito ✅.
- **Rodada 2 (2026-11-27)**: segundo cadastro do indicador esquerdo e cadastro do polegar
  esquerdo → [1/9]…[9/9] com leituras falhas que não avançaram ✅; `delete` ✅. Duas vezes o leitor
  respondeu `enroll-duplicate` no 1º toque (dedo já cadastrado encostado no lugar do escolhido):
  a mensagem foi reescrita para "Essa digital já está cadastrada, talvez como outro dedo. Use o
  dedo que você escolheu…". `enroll right-index-finger` sem `--replace` → "Esse dedo já tem uma
  digital…" sem acionar o leitor nem pedir senha ✅ (passo 5).
  Ainda pendentes: reconhecimento no `verify` (passo 3), cancelar a janela de senha (passo 4),
  Ctrl+C (passo 6), leitor em uso (passo 7), inatividade (passo 9).
- **Roteiro guiado `tools/validar-fase1.sh` (2026-11-27 14:08)** — log em
  `validacao-manual.log`: 10 de 12 passos ✅ (apagar tudo, status vazio, reconhecer, não
  reconhecer, dedo já cadastrado, **cancelar a janela de senha → "não foi autorizada"**, Ctrl+C →
  "[3/9] Cancelado" e código 130, digital duplicada, tempo esgotado de 60 s, status final).
  Passo 3: resultado correto, mas a ferramenta pedia "Encoste…" antes da checagem; passo 4: o
  fprintd reportou `[1/9]` sem a pessoa perceber o toque. Causa comum: o núcleo não avisava
  quando o leitor estava pronto. **Correção**: novo evento `READY` ("Encoste no leitor o dedo
  escolhido.") emitido após a autorização; ferramenta não pede toque antes disso.
- **Reteste do passo 4 com `READY` (2026-11-27)**: `[0/9] Encoste no leitor o dedo escolhido.`
  apareceu antes do primeiro toque; contagem [1/9]…[9/9] acompanhou os toques, leituras falhas
  em [8/9] não avançaram ✅. **Fase 1 validada no leitor real.** Fica para a Fase 2: conferir
  "leitor em uso" com as Configurações do GNOME abertas (coberto por testes automáticos).
