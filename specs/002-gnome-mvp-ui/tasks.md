---

description: "Task list for 002-gnome-mvp-ui"
---

# Tasks: Interface GNOME do MVP (Fase 2)

**Input**: Design documents from `specs/002-gnome-mvp-ui/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: OBRIGATÓRIOS para o que é núcleo (`flows.py`, `handart.py`) — Princípio V. Interface:
teste de fumaça (pulado sem display) + validação manual guiada (quickstart).

**Organization**: tarefas agrupadas por história da spec (US1 abrir/ver mãos, US2 cadastro,
US3 teste, US4 gerenciar, US5 teclado/leitor de tela).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência pendente)
- **[Story]**: história da spec

## Regras válidas para TODAS as tarefas

- Cabeçalho `SPDX-License-Identifier: GPL-3.0-or-later` em todo `.py`, `.blp`, `meson.build`,
  `.css`, `.in` e no `hands.svg` (comentário XML).
- `src/core/` continua sem GTK (o teste `tests/unit/test_conformance.py` vale para os módulos
  novos). `src/gnome/` usa `gi.require_version("Gtk", "4.0")` e `("Adw", "1")`.
- Toda string visível com `_()` (Python: `from ..core.i18n import _`; Blueprint: `_("…")`);
  mensagens de resultado SEMPRE vêm do núcleo (`FlowView.instruction`, `ReaderStatus.message`).
- Cores só por variáveis do tema/libadwaita (`accent_color`, `window_fg_color`…) ou
  `Adw.StyleManager`; nada de cor fixa.
- Nenhuma chamada bloqueante no laço GTK.
- Depois de cada fase: `ruff check . && ruff format --check . && python3 -m pytest`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Meson mínimo, lançador e janela vazia rodando

- [X] T001 Criar `meson.build` na raiz: `project('fingerprints', version: '0.1.0', meson_version: '>= 1.0')`, `i18n = import('i18n')`, `gnome = import('gnome')`, `python = import('python')`, variáveis `application_id = 'io.github.SchefferConsultingTechnology.Fingerprints'`, `pkgdatadir = get_option('datadir') / meson.project_name()`, `localedir`; `dependency('gtk4', version: '>= 4.14')`, `dependency('libadwaita-1', version: '>= 1.6')`, `find_program('blueprint-compiler')`; `subdir('data')`, `subdir('src')`, `subdir('po')`; `test('pytest', python.find_installation(), args: ['-m', 'pytest', meson.project_source_root() / 'tests'], workdir: meson.project_source_root(), timeout: 120)`
- [X] T002 [P] Criar `src/fingerprints.in` (lançador, modelo GNOME Builder): shebang `@PYTHON@`, insere `@pkgdatadir@` no `sys.path`, carrega `Gio.Resource.load('@pkgdatadir@/fingerprints.gresource')` e registra, define `VERSION`/`localedir` e chama `fingerprints.gnome.main.main(VERSION, localedir)`; e `src/meson.build` que gera o lançador com `configure_file` (instalado em `bindir`, modo 0755) e instala `src/__init__.py`, `src/core/*.py` e `src/gnome/*.py` em `pkgdatadir / 'fingerprints'` (preservando subpastas)
- [X] T003 [P] Criar `data/meson.build`: `custom_target` do blueprint-compiler (`batch-compile`) para `data/ui/*.blp` → `.ui`; `gnome.compile_resources('fingerprints', 'fingerprints.gresource.xml', gresource_bundle: true, install: true, install_dir: pkgdatadir, dependencies: blueprints)`; e `data/fingerprints.gresource.xml` com prefixo `/io/github/SchefferConsultingTechnology/Fingerprints/` contendo `ui/window.ui`, `ui/enroll-page.ui`, `ui/verify-page.ui`, `ui/fingers-list.ui`, `style.css`, `hands/hands.svg`
- [X] T004 [P] Criar `po/meson.build` com `i18n.gettext(meson.project_name(), preset: 'glib')` e atualizar `po/POTFILES` acrescentando `data/ui/window.blp`, `data/ui/enroll-page.blp`, `data/ui/verify-page.blp`, `data/ui/fingers-list.blp` e todos os `src/gnome/*.py`
- [X] T005 Criar `src/gnome/__init__.py` e `src/gnome/main.py`: `main(version, localedir)` faz `locale.bindtextdomain`/`locale.textdomain('fingerprints')`, `gettext.bindtextdomain`, `fingerprints.core.i18n.setup(localedir)`, cria `Adw.Application(application_id=…)` com ações `app.quit` (`<Ctrl>q`) e `app.about` (`Adw.AboutDialog`: nome, versão, licença GPL-3.0, site do repositório) e abre `FingerprintsWindow`
- [X] T006 Criar `data/ui/window.blp` mínimo (template `FingerprintsWindow : Adw.ApplicationWindow`, `Adw.NavigationView` com página "main" contendo `Adw.ToolbarView` + `Adw.HeaderBar` com menu principal [Sobre, Sair] e um `Gtk.Stack` `main_stack` vazio), `data/style.css` vazio e `src/gnome/window.py` com a classe `FingerprintsWindow` (`@Gtk.Template(resource_path=…/ui/window.ui)`); conferir `meson setup _build && meson compile -C _build && meson devenv -C _build fingerprints` abrindo a janela
- [X] T007 [P] Ajustar `pyproject.toml` (ruff já cobre `src/gnome`; acrescentar `_build` ao `extend-exclude`), conferir `_build/` no `.gitignore` e criar `tests/ui/__init__.py`

**Checkpoint**: janela vazia abre pelo `meson devenv`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: arte das mãos, leitura do SVG, fluxos de tela e o widget das mãos

**⚠️ CRITICAL**: nenhuma história começa antes desta fase

### Tests (escrever primeiro)

- [X] T008 [P] Testar `load_hand_art` em tests/unit/test_handart.py: o `data/hands/hands.svg` do repositório carrega; tem `palm-left`, `palm-right` e, para os 10 dedos, `outline`, `tip`, ≥ 4 `ridges` em ordem 1..N e `badge`; SVG sem um id → `ValueError` citando o id; path com `transform` → `ValueError`; `viewbox` lido corretamente
- [X] T009 [P] Testar fluxos em tests/service/test_flows.py com `FakeBackend` + `ReaderService(inactivity_timeout=0)`: `EnrollFlow` emite `PREPARING` (assíncrono) → `READY` (fração 0) → `SCANNING` com `pulse=True` e tom `POSITIVE` a cada toque aceito e `pulse=False`/`WARNING` em `not-centered` → `SUCCEEDED` com ações `(TEST_NOW, DONE)` e fração 1.0; `cancel()` → `CANCELLED` com ações `()`; tabela de ações de falha de data-model.md (`AUTH_NOT_GRANTED`→`(RETRY, BACK)`, `DUPLICATE`→`(RETRY, CHOOSE_ANOTHER)`, `DISCONNECTED`→`(BACK,)`…); `VerifyFlow` com `MATCH` → `(DONE, RETRY)` e `NO_MATCH` → `FAILED`/`WARNING`/`(RETRY, BACK)`; `start()` de novo após final reinicia; `view_for_event` é pura (mesma entrada → mesma saída)

### Implementation

- [X] T010 [P] Criar a arte `data/hands/hands.svg` seguindo contracts/hand-art.md e a referência `docs/referencias/maos-palmas-modelo.png`: viewBox ~ `0 0 800 420`, duas mãos vistas pela palma (esquerda à esquerda, polegares para fora), formas planas arredondadas; ids `palm-left`, `palm-right`, `{dedo}`, `{dedo}-tip`, `{dedo}-ridge-1..6` (arcos concêntricos dentro da ponta), `{dedo}-badge` (círculo r≈9 perto da ponta); só `<path>`/`<circle>` convertidos em `<path>` absolutos, sem `transform`; comentário SPDX e "Arte autoral do projeto Fingerprints"
- [X] T011 [P] Implementar src/core/handart.py: dataclasses `HandArt(viewbox, palms, fingers)` e `FingerArt(outline, tip, ridges, badge)` conforme data-model.md; `load_hand_art(path)` com `xml.etree.ElementTree` (namespace SVG), coleta `d` por id, ordena `ridge-N` numericamente, calcula `badge` como centro do bounding box simples do path `{dedo}-badge` (parse de números do `d`), valida ids e `transform` com `ValueError` claro
- [X] T012 Implementar src/core/flows.py (depende de T009): enums `FlowPhase`, `Tone`, `FlowAction`; dataclass imutável `FlowView`; função pura `view_for_event(event, previous)`; classes `EnrollFlow` e `VerifyFlow` conforme contracts/core-flows.md e as regras de transição de data-model.md (emitir `PREPARING` com `GLib.idle_add`; guardar a `Operation` para `cancel()`)
- [X] T013 Implementar `HandsView` e `FingerButton` em src/gnome/hands_view.py: `HandsView(Gtk.Widget)` carrega `HandArt` do GResource (`Gio.resources_lookup_data` → arquivo temporário ou parse de bytes — adaptar `load_hand_art` para aceitar `bytes`), desenha as palmas no `do_snapshot` com `Gsk.Path.parse` escalado ao tamanho (mantendo proporção, centralizado) e posiciona 10 filhos `FingerButton` cobrindo o retângulo do viewBox; `FingerButton(Gtk.Widget)` com `accessible_role=Gtk.AccessibleRole.BUTTON`, `focusable=True`, `do_contains` via `Gsk.Path.in_fill` no sistema de coordenadas escalado, `Gtk.GestureClick` + teclas Enter/Espaço emitindo sinal `activated`, `do_snapshot` desenhando o dedo conforme `FingerVisual` (FREE/ENROLLED/ACTIVE/DISABLED; sulcos parciais por `fraction`; ✓ no `badge`; anel de foco visível); cores de `Adw.StyleManager.get_default().get_accent_color_rgba()` e `self.get_color()`, redesenhando em `notify::accent-color-rgba` e `notify::dark`; método `pulse()` com `Adw.TimedAnimation` (~250 ms) na ponta
- [X] T014 Atualizar data/style.css com classes `.hands-view`, `.finger` (estados `:hover`, `:focus-visible`), `.flow-instruction.positive/.warning/.error` usando variáveis do libadwaita (`var(--accent-color)`, `var(--warning-color)`, `var(--error-color)`) e carregar o CSS no `main.py` (`Gtk.CssProvider.load_from_resource`)

**Checkpoint**: `python3 -m pytest` verde (handart + flows); `HandsView` desenha as mãos numa janela de teste

---

## Phase 3: User Story 1 - Ver o leitor e os dedos cadastrados (Priority: P1) 🎯 MVP

**Goal**: ao abrir, mostrar o estado do leitor e as mãos com os dedos cadastrados

**Independent Test**: `FINGERPRINTS_FAKE_READER=empty|enrolled|no-reader|no-service meson devenv -C _build fingerprints`; no leitor real, indicador direito marcado

- [X] T015 [P] [US1] Criar teste de fumaça em tests/ui/test_window_smoke.py: pula (`pytest.skip`) se `Gdk.Display.get_default()` for `None` ou se `_build` não existir; carrega o GResource de `_build/data/fingerprints.gresource`, cria a janela com `FINGERPRINTS_FAKE_READER=enrolled`, itera o laço até o estado `HANDS` e confere que os indicadores estão `ENROLLED` e os demais `FREE`
- [X] T016 [US1] Completar data/ui/window.blp: páginas do `main_stack` — `loading` (`Adw.Spinner` + "Procurando o leitor…"), `no-service` (`Adw.StatusPage` com descrição, `Gtk.Entry` não editável com o comando de instalação + botão Copiar, botão "Procurar de novo"), `no-reader` (`Adw.StatusPage` + link para https://fprint.freedesktop.org/supported-devices.html + "Procurar de novo"), `error` e `hands` (título "Escolha um dedo", `HandsView`, legenda "Sem digital · Cadastrado")
- [X] T017 [US1] Implementar em src/gnome/window.py: criar o serviço com `create_service()`, chamar `get_status()` ao abrir e em "Procurar de novo", trocar `main_stack` conforme `ReaderStatus.state` usando `status.message` nas páginas de erro, definir o subtítulo do cabeçalho com o nome do leitor, aplicar `FingerVisual` a cada `FingerButton` a partir de `status.enrolled`, copiar o comando para a área de transferência (`Gdk.Clipboard`) com `Adw.Toast` "Comando copiado"
- [X] T018 [US1] Adicionar as strings novas da janela em po/pt_BR.po e validar com `msgfmt --check`

**Checkpoint**: app abre em todos os cenários e mostra as mãos corretas

---

## Phase 4: User Story 2 - Cadastrar um dedo com orientação (Priority: P1)

**Goal**: clique num dedo livre → cadastro guiado com progresso na ponta do dedo

**Independent Test**: cenários `empty`, `flaky`, `swipe`, `auth-denied`, `busy`, `disconnect`; no Synaptics, cadastrar o indicador esquerdo

- [X] T019 [P] [US2] Criar data/ui/enroll-page.blp: template `EnrollPage : Adw.NavigationPage` com `Adw.ToolbarView`/`Adw.HeaderBar`, área do dedo (`HandsView` em modo foco ou mão única conforme breakpoint), rótulo grande "k de M", `Gtk.ProgressBar`, rótulo de instrução (classe `.flow-instruction`), `Adw.Spinner` para `PREPARING`, caixa de botões de ação e botão Cancelar
- [X] T020 [US2] Implementar src/gnome/enroll_page.py: recebe serviço + `Finger` (+ `replace`), cria `EnrollFlow`, renderiza cada `FlowView` (texto "k de M", fração, instrução e classe de tom, sulcos parciais no dedo ativo, `pulse()` quando `view.pulse`), cria botões a partir de `view.actions` (rótulos: Tentar de novo, Testar agora, Concluir, Escolher outro dedo, Voltar; o primeiro com estilo `suggested-action`), sinal `finished(action)`; Cancelar/voltar/`Esc` chama `flow.cancel()`; `CANCELLED` volta direto
- [X] T021 [US2] Ligar em src/gnome/window.py: ativar `FingerButton` FREE empurra `EnrollPage`; durante a operação os outros dedos ficam `DISABLED`; ao terminar (`DONE`, `BACK`, `CHOOSE_ANOTHER`) volta e chama `get_status()` (FR-019); `RETRY` reinicia o fluxo na mesma página
- [X] T022 [US2] Implementar o fechamento seguro em src/gnome/window.py (research R10): `close-request` com operação ativa → esconder, `service.close()`, `app.hold()`, sair no evento final ou após 5 s (`GLib.timeout_add_seconds`)
- [X] T023 [US2] Adicionar strings da página de cadastro em po/pt_BR.po

**Checkpoint**: cadastro completo pelo app com o simulado e com o Synaptics

---

## Phase 5: User Story 3 - Testar uma digital (Priority: P2)

**Goal**: testar logo após o cadastro ou a partir de um dedo cadastrado

**Independent Test**: cenário `enrolled` (match), roteiro com `verify-no-match`; no Synaptics, "Testar agora"

- [X] T024 [P] [US3] Criar data/ui/verify-page.blp: template `VerifyPage : Adw.NavigationPage` com ícone grande (impressão/✓/aviso), instrução, spinner e caixa de ações
- [X] T025 [US3] Implementar src/gnome/verify_page.py com `VerifyFlow` (mesma lógica de renderização de ações de T020; `SUCCEEDED` mostra ✓ grande e "Digital reconhecida!")
- [X] T026 [US3] Ligar `TEST_NOW` da `EnrollPage` para substituir pela `VerifyPage` do mesmo dedo (`Adw.NavigationView.replace`) em src/gnome/window.py
- [X] T027 [US3] Adicionar strings da página de teste em po/pt_BR.po

---

## Phase 6: User Story 4 - Gerenciar: cadastrar de novo e apagar (Priority: P2)

**Goal**: ações em dedo cadastrado e "Apagar todas", com confirmação

**Independent Test**: cenário `enrolled`: popover, recadastrar com aviso, apagar um, apagar todas, cancelar confirmações

- [X] T028 [P] [US4] Implementar src/gnome/dialogs.py: `confirm_reenroll(parent, finger, on_yes)`, `confirm_delete(parent, finger, on_yes)`, `confirm_delete_all(parent, fingers, on_yes)` com `Adw.AlertDialog` (textos de contracts/ui-screens.md; resposta destrutiva com `Adw.ResponseAppearance.DESTRUCTIVE`; padrão = Cancelar)
- [X] T029 [US4] Em src/gnome/window.py: ativar `FingerButton` ENROLLED abre `Gtk.Popover` ancorado no dedo com Testar · Cadastrar de novo · Apagar; Testar → `VerifyPage`; Cadastrar de novo → `confirm_reenroll` → `EnrollPage(replace=True)`; Apagar → `confirm_delete` → `service.delete()` → `Adw.Toast` com `event.message` → `get_status()`
- [X] T030 [US4] Adicionar "Apagar todas as digitais" no menu da página principal (só visível com dedos cadastrados) → `confirm_delete_all` → `service.delete_all()` → toast → `get_status()` em src/gnome/window.py e data/ui/window.blp
- [X] T031 [US4] Adicionar strings de diálogos e popover em po/pt_BR.po

---

## Phase 7: User Story 5 - Teclado e leitor de tela (Priority: P3)

**Goal**: tudo utilizável sem mouse e com leitor de tela; janela estreita; reduzir movimento

**Independent Test**: percorrer quickstart §4 com Orca e só teclado; janela com 360 px

- [X] T032 [P] [US5] Criar data/ui/fingers-list.blp e src/gnome/fingers_list.py: `FingersList` com `Adw.PreferencesGroup` de 10 `Adw.ActionRow` (título = rótulo do dedo, subtítulo = estado, sufixo = botão/menu com as mesmas ações da mão); mesma origem de estado e mesmos sinais que `HandsView`
- [X] T033 [US5] Adicionar `Adw.ToggleGroup` "Mãos | Lista" ao cabeçalho da página principal e atalho `<Ctrl>l` em data/ui/window.blp e src/gnome/window.py
- [X] T034 [US5] Em src/gnome/hands_view.py: rótulos e descrições acessíveis por estado (`update_property LABEL/DESCRIPTION`), ordem de foco esquerda polegar→mínimo, direita polegar→mínimo, setas movem o foco entre dedos
- [X] T035 [US5] Em src/gnome/enroll_page.py e verify_page.py: `self.announce(f"{k} de {M}. {instrução}", Gtk.AccessibleAnnouncementPriority.MEDIUM)` a cada `FlowView` e `HIGH` no final
- [X] T036 [US5] Adicionar `Adw.Breakpoint` (`max-width: 560sp`) em data/ui/window.blp e enroll-page.blp: mãos empilhadas / mão única; tamanho mínimo da janela 360×480; conferir que `pulse()` não anima com `gtk-enable-animations=false`

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T037 [P] Regenerar o `.pot` (`meson compile -C _build fingerprints-pot` ou `xgettext` com POTFILES) e completar po/pt_BR.po até 100% (`tests/i18n/test_translations.py` cobre os `.blp` e `src/gnome`)
- [X] T038 [P] Atualizar README.md: seção "Rodar o app a partir do código" (`meson setup`, `meson compile`, `meson devenv … fingerprints`, `FINGERPRINTS_FAKE_READER`) e captura de tela tirada com o leitor simulado em `docs/screenshots/`
- [X] T039 Rodar `ruff check . && ruff format --check .`, `python3 -m pytest`, `meson test -C _build` e o quickstart §2 (todos os cenários simulados, tema escuro, outra cor de destaque, 360 px, reduzir animação, `LANGUAGE=en`); corrigir o que falhar
- [X] T040 Validar no leitor real (quickstart §3, passos 1–7) e com teclado/Orca (§4) — **requer o autor** — e registrar em Notes (leitor real ok; Orca adiado para T042)
- [X] T041 Legenda "Mão esquerda" / "Mão direita" sob cada mão em src/gnome/hands_view.py (sugestão da validação T040), com teste em tests/ui/test_window_smoke.py e captura `docs/screenshots/maos.png` atualizada

## Adiado

- [ ] T042 Validar com o Orca em português (quickstart §4; `tools/validar-fase2.sh 10`) — **requer o autor**: mudar o idioma do sistema para pt_BR antes (Configurações → Sistema → Região e idioma) e ajustar a voz do Orca para Português (Brasil)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → histórias.
- **US1 (3)** é base visual de todas (página principal e mãos).
- **US2 (4)** depende de US1; **US3 (5)** depende de US2 só para `TEST_NOW` (T026) — o restante só de US1; **US4 (6)** depende de US1 e usa as páginas de US2/US3.
- **US5 (7)** pode começar após US1; T035 depende de T020/T025.
- **Polish (8)** por último.

### Parallel Opportunities

- Setup: T002, T003, T004, T007.
- Foundational: T008 e T009 (testes); T010 e T011.
- US2: T019 em paralelo com o início de T020. US3: T024. US4: T028. US5: T032.
- Polish: T037 e T038.

## Parallel Example: Foundational

```bash
Task: "Testar load_hand_art em tests/unit/test_handart.py"
Task: "Testar fluxos em tests/service/test_flows.py"
Task: "Criar a arte data/hands/hands.svg"
```

## Implementation Strategy

### MVP First

1. Setup + Foundational.
2. US1 (abrir e ver as mãos) → **validar**.
3. US2 (cadastrar) → **validar no Synaptics**. Com isso o app já substitui o diálogo do GNOME
   para o caso principal.

### Incremental Delivery

US3 (testar) → US4 (gerenciar) → US5 (acessibilidade/estreito) → Polish e validação final.

## Notes

- Commit em Conventional Commits ao fim de cada fase.
- Resultados da validação manual (T040) registrados aqui.

### Registro da implementação (2026-11-28)

- Testes: 648 passam (+7 de interface opcionais: `GDK_BACKEND=broadway BROADWAY_DISPLAY=:9
  FINGERPRINTS_UI_TESTS=1 python3 -m pytest tests/ui`, com `gtk4-broadwayd :9` rodando);
  `meson test -C _build` ok; ruff ok; pt_BR 100% (113 mensagens).
- Capturas com o leitor simulado (tema claro/escuro, janela estreita, lista, cadastro, teste)
  conferidas; salvas em `docs/screenshots/`.
- Ajustes em relação ao plano:
  - a página de teste não usa `Adw.StatusPage` (o filho com botões recebia 0×0); usa o mesmo
    layout da página de cadastro;
  - o selo ✓ do SVG é `<circle>` (contrato `hand-art.md` atualizado);
  - `tools/fingerprints-diag` virou um lançador de `tools/fingerprints_diag.py`, para o xgettext
    detectar Python (os `.blp` são extraídos como C);
  - sem `dependency()` do GTK no Meson: app Python usa só as typelibs em tempo de execução;
  - lançador marcado executável no build (`meson devenv`).
- Pendente: **T040** — validação no Synaptics e com Orca, pelo autor.

### Validação manual (T040) — 2026-12-11

Roteiro `tools/validar-fase2.sh`, log em `validacao-manual.log`, leitor Synaptics 06cb:00f0.

- Passos 1–8 e 11 conforme o esperado. A sessão do autor está em inglês (`LANG=en_US.UTF-8`),
  então o app apareceu em inglês, que é o comportamento correto (segue o idioma do sistema). O
  pt_BR está coberto por `tests/i18n` e pelas capturas.
- Passo 9 registrado como "n" por dúvida no texto do roteiro: o app fechou por completo, o leitor
  respondeu logo em seguida e o cadastro interrompido não foi gravado, ou seja, o comportamento
  esperado. O texto do passo foi reescrito.
- Passo 10 (Orca) não avaliado: com a sessão em inglês, a fala em inglês não foi compreendida.
  Adiado para **T042**, com o sistema em pt_BR.
- Sugestão do autor no passo 1: legenda para cada mão. Feito em **T041**.
- O log do app mostrou a página "serviço não instalado" pedindo 375 px (mínimo da janela: 360).
  Corrigido (`width-chars` do campo do comando) e coberto por teste. Os avisos de largura dos
  diálogos de confirmação vêm do `AdwAlertDialog` (ele mede o título grande antes de trocar para
  o compacto) e não afetam o uso.
