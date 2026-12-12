---

description: "Task list for 003-packaging-flatpak"
---

# Tasks: Empacotamento (Fase 3)

**Input**: Design documents from `specs/003-packaging-flatpak/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: OBRIGATÓRIOS para o núcleo novo (`src/core/distro.py`, Princípio V), escritos antes da
implementação. Atalho e metainfo: validação automática no `meson test`. Interface: testes de UI
opcionais (Broadway). Flatpak e VMs: validação manual guiada (quickstart).

**Organization**: tarefas agrupadas pelas histórias da spec (US1 instalar/abrir pelo menu,
US2 Flatpak no leitor real, US3 comando por distribuição, US4 página da loja, US5 outras
distribuições).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência pendente)
- **[Story]**: história da spec

## Regras válidas para TODAS as tarefas

- ID do app: `io.github.SchefferConsultingTechnology.Fingerprints` (abaixo, `<ID>`); usar a
  variável `application_id` do `meson.build` em vez de repetir o texto nos arquivos Meson.
- Cabeçalho `SPDX-License-Identifier: GPL-3.0-or-later` em todo `.py`, `meson.build`, `.in` de
  código e script; nos `.desktop.in` (comentário `#`), no `.metainfo.xml.in` e nos SVGs (comentário
  XML). O manifesto JSON não aceita comentários: a licença fica no metainfo.
- `src/core/` continua sem GTK (`tests/unit/test_conformance.py` vale para `distro.py`).
- Toda string visível com `_()`; `po/POTFILES` atualizado junto com cada arquivo traduzível novo;
  `po/pt_BR.po` 100% (`tests/i18n/test_translations.py`).
- Permissões do Flatpak são exatamente as de [contracts/packaging.md](contracts/packaging.md);
  qualquer mudança é destacada na mensagem do commit.
- Depois de cada fase: `ruff check . && ruff format --check . && python3 -m pytest &&
  meson test -C _build`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: arquivos ignorados e dados de teste

- [X] T001 Acrescentar ao `.gitignore`: `_flatpak/`, `.flatpak-builder/`, `*.flatpak`, `_inst/`
- [X] T002 [P] Criar `tests/data/os-release/` com um arquivo por linha da tabela de [contracts/distro.md](contracts/distro.md) (`debian-13`, `ubuntu-24.04`, `linuxmint-22`, `pop-24.04`, `fedora-43-workstation`, `fedora-43-silverblue`, `bazzite`, `rocky-10`, `arch`, `manjaro`, `opensuse-tumbleweed`, `opensuse-leap-16`, `geckolinux`, `flatpak-runtime`, `empty`, `no-id`, `quoting` com aspas simples/duplas, comentários e linhas inválidas), copiando o formato real de cada distribuição (`NAME`, `PRETTY_NAME`, `ID`, `ID_LIKE`, `VARIANT_ID`, `VERSION_ID`)

**Checkpoint**: dados de teste prontos

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: o Meson passa a instalar dados do sistema (atalho, metainfo, ícones) e o app se
identifica pelo ID

**⚠️ CRITICAL**: US1, US2 e US4 dependem desta fase; US3 só depende da Phase 1

- [X] T003 Em `meson.build` (raiz): `gnome.post_install(gtk_update_icon_cache: true, update_desktop_database: true)`; em `data/meson.build`: `desktop_file_validate = find_program('desktop-file-validate', required: false)` e `appstreamcli = find_program('appstreamcli', required: false)` (testes só quando o programa existir); a instalação dos ícones foi para T006, depois de a pasta existir (análise F1)
- [X] T004 Em `src/gnome/main.py`: chamar `Gtk.Window.set_default_icon_name(APPLICATION_ID)` antes de criar a janela (R10)

**Checkpoint**: `meson setup _build --wipe && meson compile -C _build` sem erros

---

## Phase 3: User Story 1 - Instalar o app e abri-lo pelo menu de aplicativos (Priority: P1) 🎯 MVP

**Goal**: atalho traduzido, ícone colorido e simbólico, instalação e remoção completas pelo Meson

**Independent Test**: [quickstart.md §2](quickstart.md#2-instalação-a-partir-do-código) —
instalar em `~/.local`, buscar "digital"/"fingerprint", abrir, conferir o dock, desinstalar

- [X] T005 [P] [US1] Criar `tools/gen-app-icon.py` (SPDX, só biblioteca padrão): lê `data/hands/hands.svg` (palma esquerda + cinco dedos) e gera `data/icons/hicolor/scalable/apps/<ID>.svg` em 128×128 no estilo GNOME (R11): mão clara com contorno, base com leve volume, ponta do indicador com sulcos de digital na cor de destaque `#3584e4`; comentário XML com SPDX e "gerado por tools/gen-app-icon.py, ajustado à mão"
- [X] T006 [P] [US1] Criar `data/icons/hicolor/symbolic/apps/<ID>-symbolic.svg` (16×16, uma cor `#2e3436`, só contornos: mão e ponta do indicador marcada; sem traços < 1 px), com SPDX; em `data/meson.build`, `install_subdir('icons/hicolor', install_dir: get_option('datadir') / 'icons')`; em `src/meson.build`, `devenv.prepend('XDG_DATA_DIRS', meson.project_source_root() / 'data')` para o ícone aparecer também no `meson devenv`
- [X] T007 [US1] Conferir os ícones renderizados em 16, 32, 64 e 128 px, nos temas claro, escuro e de contraste alto (análise C6) (ex.: `rsvg-convert -w N` ou pelo script de capturas), e ajustar o SVG até ficar legível; registrar a conferência nas Notes
- [X] T008 [US1] Criar `data/<ID>.desktop.in` conforme [contracts/packaging.md](contracts/packaging.md) (Name, GenericName, Comment, Keywords, Exec, Icon, Terminal, Type, Categories, StartupNotify), com `Keywords` marcadas para tradução e comentário de tradutor explicando que são termos de busca separados por `;`
- [X] T009 [US1] Em `data/meson.build`: `i18n.merge_file(input: '<ID>.desktop.in', output: '<ID>.desktop', type: 'desktop', po_dir: '../po', install: true, install_dir: get_option('datadir') / 'applications')` e `test('validate-desktop', desktop_file_validate, args: [desktop_file])` quando o programa existir
- [X] T010 [US1] Acrescentar `data/<ID>.desktop.in` ao `po/POTFILES`, regenerar `po/fingerprints.pot` (`meson compile -C _build fingerprints-pot`) e traduzir em `po/pt_BR.po` (Comment "Configure o login por digital"; Keywords `digital;impressão digital;biometria;login;fingerprint;`)
- [X] T011 [US1] Rodar [quickstart.md §2](quickstart.md#2-instalação-a-partir-do-código): `meson setup _inst --prefix="$HOME/.local" && meson install -C _inst`; conferir que o `.desktop`, o metainfo (quando existir), os ícones, o lançador e as traduções ficam instalados, que o app abre pelo lançador instalado (sem `meson devenv`), com ícone e nome certos no dock e no alternador de janelas (Alt+Tab), e que `ninja -C _inst uninstall` remove tudo; corrigir caminhos em `src/meson.build`/`data/meson.build` se algo faltar

**Checkpoint**: app instalável a partir do código, encontrado no menu com ícone próprio

---

## Phase 4: User Story 2 - Usar o app como Flatpak no leitor real (Priority: P1)

**Goal**: manifesto Flatpak com as quatro permissões, construído e validado no leitor real

**Independent Test**: [quickstart.md §3](quickstart.md#3-flatpak-local) — construir, conferir
permissões, rodar o roteiro da Fase 2 dentro do Flatpak

- [X] T012 [US2] Criar `<ID>.json` na raiz exatamente como em [contracts/packaging.md](contracts/packaging.md) (runtime/sdk 51, `command: fingerprints`, quatro `finish-args`, módulo `blueprint-compiler` tag `v0.16.0` com `cleanup: ["*"]`, módulo `fingerprints` com fonte `dir` `.`)
- [X] T013 [US2] Construir e instalar: `flatpak-builder --user --install --force-clean --repo=_flatpak/repo _flatpak/build <ID>.json` (requer `org.gnome.Platform//51` e `org.gnome.Sdk//51`, ver [quickstart.md §0](quickstart.md#0-pré-requisitos-uma-vez)); corrigir o que falhar no build (Meson dentro do sandbox, caminhos do lançador, GResource, traduções); `flatpak info --show-permissions <ID>` deve listar só as quatro permissões (SC-002); com `flatpak override --user --system-no-talk-name=net.reactivated.Fprint <ID>` o app mostra a página "serviço não instalado" sem travar (depois `--reset`)
- [X] T014 [US2] Conferir que o leitor simulado funciona no Flatpak: `flatpak run --env=FINGERPRINTS_FAKE_READER=enrolled <ID>` e `…=no-service`; conferir também a §3.6 do quickstart (instalação do código e Flatpak lado a lado); ajustar `src/fingerprints.in` se o lançador instalado não achar recursos ou traduções em `/app`
- [X] T015 [US2] Em `tools/validar-fase2.sh`: opção `--flatpak` (antes dos números de passo) que troca `meson devenv -C "$ROOT/_build" fingerprints` por `flatpak run <ID>`, não roda `meson compile`, grava em `specs/003-packaging-flatpak/validacao-flatpak.log` e escreve no cabeçalho "modo: Flatpak"; manter o comportamento atual sem a opção (R15)
- [X] T016 [US2] Acrescentar ao `README.md` a seção "Instalar como Flatpak (teste local)" com os comandos de [quickstart.md §0 e §3](quickstart.md#3-flatpak-local) (instalar runtime, construir, rodar, gerar bundle) e uma linha explicando por que o app pede acesso ao serviço de digitais do sistema
- [X] T017 [US2] Validar no leitor real com `tools/validar-fase2.sh --flatpak` (passos 1–9 e 11; o 10, Orca, segue adiado na T042 da Fase 2) — **requer o autor** — e registrar o resultado em Notes (FR-018, SC-003)

**Checkpoint**: Flatpak local funcionando no leitor real com permissões mínimas

---

## Phase 5: User Story 3 - Saber como instalar o serviço de digitais na minha distribuição (Priority: P2)

**Goal**: comando de instalação do `fprintd` da distribuição detectada (também no Flatpak)

**Independent Test**: [quickstart.md §4](quickstart.md#4-comando-por-distribuição-sem-vm) —
`FINGERPRINTS_OS_RELEASE` + `FINGERPRINTS_FAKE_READER=no-service` para cada arquivo de exemplo

### Tests for User Story 3 (escrever antes da implementação) ⚠️

- [X] T018 [P] [US3] Criar `tests/unit/test_distro.py` cobrindo todos os casos de [contracts/distro.md](contracts/distro.md) com os arquivos de `tests/data/os-release/`: família esperada por arquivo; `command` exato por família (tabela de [research.md R7](research.md#r7-comandos-por-família)); `UNKNOWN` sem comando; `FEDORA_ATOMIC` com nota de reinício; ordem de leitura (`FINGERPRINTS_OS_RELEASE` → `/run/host/os-release` → `/etc/os-release` → `/usr/lib/os-release`, usando `tmp_path` e o parâmetro `paths`); arquivo ilegível não levanta exceção; toda `note` traduzida em pt_BR (com `fingerprints.core.i18n.setup` apontando para `_build/po`, pulado se não houver build)

### Implementation for User Story 3

- [X] T019 [US3] Criar `src/core/distro.py` conforme [data-model.md](data-model.md) e [contracts/distro.md](contracts/distro.md): `OsRelease` (dataclass frozen), `DistroFamily` (Enum), `InstallGuidance` (dataclass frozen), `parse_os_release`, `read_os_release`, `detect_family`, `install_guidance`, `current_install_guidance`; notas com `N_()`/`_()` de `fingerprints.core.i18n`; até T018 passar
- [X] T020 [US3] Em `src/core/messages.py`: mensagem de `R.SERVICE_MISSING` sem comando de distribuição ("The fingerprint service is not installed. Install it and select Search Again.", R8); atualizar testes que citem o texto antigo (`grep -rn "apt install" tests src`)
- [X] T021 [US3] Em `data/ui/window.blp` (página `no_service_page`): acrescentar `Label install_note` (wrap, centralizado, `dim-label`) acima do `Box` do comando e dar id `install_box` ao `Box` linked (campo + copiar), para poder escondê-lo; manter `width-chars: 12`/`max-width-chars: 38` do campo
- [X] T022 [US3] Em `src/gnome/window.py`: ao mostrar `SERVICE_MISSING`, obter `current_install_guidance()` e preencher `install_note` com `guidance.note`, `install_entry` com `guidance.command` e `install_box.set_visible(guidance.command is not None)`; desabilitar a ação `win.copy-install` quando não houver comando; o toast "Comando copiado" continua
- [X] T023 [P] [US3] Em `tools/fingerprints_diag.py`: no estado de serviço ausente, imprimir a nota e o comando da orientação (`current_install_guidance()`) logo após a mensagem
- [X] T024 [US3] Acrescentar `src/core/distro.py` ao `po/POTFILES`, regenerar o `.pot` e traduzir as novas mensagens em `po/pt_BR.po`
- [X] T025 [P] [US3] Em `tests/ui/test_window_smoke.py`: com `FINGERPRINTS_OS_RELEASE` apontando para `tests/data/os-release/fedora-43-workstation` (via `monkeypatch.setenv`) e o leitor simulado `service_missing=True`, a página mostra o comando `dnf` no campo e o botão de copiar; com `empty`, o `install_box` fica escondido e a nota pede o pacote "fprintd"; com `opensuse-tumbleweed`, `test_main_pages_fit_the_minimum_width` continua passando
- [X] T026 [US3] Rodar [quickstart.md §4](quickstart.md#4-comando-por-distribuição-sem-vm) com o leitor simulado para todos os arquivos de exemplo e conferir texto, comando, cópia e 360 px

**Checkpoint**: página "serviço não instalado" correta para cada família, fora e dentro do Flatpak

---

## Phase 6: User Story 4 - Ver uma página completa do app na loja (Priority: P2)

**Goal**: metainfo completo e traduzido, com capturas em en e pt_BR, validado sem avisos

**Independent Test**: `meson test -C _build` (validação do metainfo) e abrir o bundle no GNOME
Software em pt_BR e en ([quickstart.md §3](quickstart.md#3-flatpak-local), item 4)

- [X] T027 [P] [US4] Criar `tools/take-screenshots.py` (SPDX) a partir do método de captura usado na Fase 2 (Broadway, `Gtk.WidgetPaintable` → `render_texture` → PNG, transição da pilha desligada, frames forçados até haver nó): para `LANGUAGE=en` e `pt_BR`, tema claro, 760×680, leitor simulado `name="Synaptics Sensors"`, gera `data/screenshots/<lang>/hands.png` (polegar esquerdo + indicador direito cadastrados), `enroll-done.png` (cadastro concluído) e `list.png` (lista de dedos); uso documentado no cabeçalho (`gtk4-broadwayd :7 &` + variáveis)
- [X] T028 [US4] Gerar as capturas com `tools/take-screenshots.py`, conferir as 6 imagens, remover `docs/screenshots/` e atualizar `README.md` para usar `data/screenshots/pt_BR/` (imagem principal e tabela)
- [X] T029 [US4] Criar `data/<ID>.metainfo.xml.in` conforme [contracts/packaging.md](contracts/packaging.md): CC0-1.0 + GPL-3.0-or-later, nome, resumo "Set up fingerprint login", descrição (o que faz; precisa do `fprintd` instalado no sistema; não substitui a biometria do sistema; sem rede nem coleta de dados), `developer id="io.github.schefferconsultingtechnology"` com nome "Scheffer Consulting Technology", `launchable`, URLs (`homepage`, `bugtracker`, `vcs-browser` do GitHub), 3 `screenshot` com `caption` e `<image>` en padrão + `<image xml:lang="pt-BR">` apontando para `https://raw.githubusercontent.com/SchefferConsultingTechnology/Fingerprints/v0.1.0/data/screenshots/…` (R12), `releases` com 0.1.0 (data do fim da fase, notas em `<description>`), `content_rating type="oars-1.1"`, `requires` `display_length` ≥ 360, `supports` `control` keyboard/pointing/touch, `translation type="gettext"`
- [X] T030 [US4] Em `data/meson.build`: `i18n.merge_file(input: '<ID>.metainfo.xml.in', output: '<ID>.metainfo.xml', type: 'xml', po_dir: '../po', install: true, install_dir: get_option('datadir') / 'metainfo')` e `test('validate-appstream', appstreamcli, args: ['validate', '--no-net', '--explain', metainfo_file])` quando o programa existir; corrigir o metainfo até 0 erros e 0 avisos (SC-001)
- [X] T031 [US4] Acrescentar `data/<ID>.metainfo.xml.in` ao `po/POTFILES`, regenerar o `.pot` e traduzir resumo, descrição, legendas e notas de versão em `po/pt_BR.po`; conferir no metainfo gerado em `_build/data/` que há `xml:lang="pt-BR"` em cada texto
- [ ] T032 [US4] Gerar o bundle (`flatpak build-bundle _flatpak/repo fingerprints.flatpak <ID>`), abri-lo no GNOME Software em pt_BR e en e conferir descrição, capturas no idioma da página, licença e versão 0.1.0 — **requer o autor** (as capturas só carregam pela rede depois que o repositório for público e a tag existir; nesta fase, conferir os textos e registrar isso em Notes)

**Checkpoint**: metainfo válido, traduzido e com capturas nos dois idiomas

---

## Phase 7: User Story 5 - Funcionar em outra distribuição (Priority: P3)

**Goal**: pacote testado em VMs limpas de Fedora Workstation e Ubuntu LTS

**Independent Test**: [quickstart.md §5](quickstart.md#5-vms-gnome-boxes--fedora-workstation-e-ubuntu-lts)

- [X] T033 [US5] Acrescentar ao `README.md`, na seção Flatpak, como instalar o bundle em outra máquina (`flatpak install --user fingerprints.flatpak`) e o passo prévio do Ubuntu (instalar `flatpak` + `gnome-software-plugin-flatpak` + remoto Flathub)
- [ ] T034 [US5] Validar na VM Fedora Workstation (GNOME Boxes) seguindo [quickstart.md §5](quickstart.md#5-vms-gnome-boxes--fedora-workstation-e-ubuntu-lts): remover `fprintd`/`fprintd-pam`, instalar o bundle (cronometrar, SC-004), abrir pelo menu, conferir o comando `dnf`, instalar o serviço, "Procurar de novo", leitor repassado ou simulado — **requer o autor** — e registrar em Notes
- [ ] T035 [US5] Validar na VM Ubuntu LTS com os mesmos passos (comando `apt`; instalar o suporte a Flatpak antes, fora do tempo) — **requer o autor** — e registrar em Notes

**Checkpoint**: instalação e página do serviço confirmadas em duas distribuições além do Debian

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T036 [P] Atualizar `README.md`: status ("Fase 3, empacotamento"), seção "Instalar a partir do código" (`meson setup _inst --prefix=…` + `meson install`), referência a `FINGERPRINTS_OS_RELEASE` na seção de desenvolvimento
- [X] T037 [P] Atualizar `CLAUDE.md` se algum comando ou caminho mudou durante a implementação
- [X] T038 Regenerar `po/fingerprints.pot` e conferir `po/pt_BR.po` 100% (`python3 -m pytest tests/i18n`); rodar `ruff check . && ruff format --check .`, `python3 -m pytest`, `meson setup _build --wipe && meson test -C _build` e os testes de UI no Broadway; corrigir o que falhar
- [X] T039 Rodar o [quickstart.md](quickstart.md) §1–§4 completo e registrar em Notes o que passou e o que ficou para o autor
- [ ] T040 Acertar a data da versão 0.1.0 no metainfo para o dia do fechamento da fase; commit final da fase em Conventional Commits destacando as permissões do Flatpak (`--share=ipc`, `--socket=wayland`, `--socket=fallback-x11`, `--system-talk-name=net.reactivated.Fprint`) na mensagem

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → US1, US2, US4.
- **US3 (5)** depende só da Setup (T002): pode começar em paralelo com a Foundational.
- **US1 (3)** é a base de US2 e US4 (atalho e ícone são usados pelo Flatpak e pelo metainfo).
- **US2 (4)** depende de US1; T013 depende de o autor ter instalado o runtime 51.
- **US4 (6)** depende de US1 (`launchable`/ícone); T032 depende de US2 (bundle).
- **US5 (7)** depende de US2, US3 e US4 (o bundle das VMs deve ter tudo).
- **Polish (8)** por último.

### Dentro de cada história

- US3: T018 (testes) antes de T019; T019 antes de T020–T025; T026 no fim.
- US1: T005/T006 antes de T007; T008 antes de T009/T010; T011 no fim.
- US4: T027 → T028; T029 → T030 → T031; T032 no fim.

### Parallel Opportunities

- T002 em paralelo com T001.
- US3 inteira em paralelo com Foundational + US1 (arquivos diferentes: `src/core/distro.py`,
  `window.blp`/`window.py` vs. `data/meson.build`, ícones, `.desktop.in`).
- Dentro de US1: T005 e T006.
- Dentro de US3: T018 enquanto US1 anda; T023 e T025 depois de T019, em paralelo com T021/T022.
- Dentro de US4: T027 em paralelo com T029.
- Polish: T036 e T037.

## Parallel Example: User Story 3

```text
T018 tests/unit/test_distro.py            (antes de tudo em US3)
T019 src/core/distro.py                   (até T018 passar)
em paralelo, depois de T019:
  T021+T022 data/ui/window.blp + src/gnome/window.py
  T023      tools/fingerprints_diag.py
  T025      tests/ui/test_window_smoke.py
```

## Implementation Strategy

### MVP First

1. Setup + Foundational.
2. US1 (instalável, no menu, com ícone) → **validar** com o quickstart §2.
3. US2 (Flatpak) → **validar no Synaptics** com `validar-fase2.sh --flatpak`. Com isso o app já
   pode ser instalado e usado como Flatpak no Debian.

### Incremental Delivery

US3 (comando por distribuição) → US4 (página da loja) → US5 (VMs) → Polish.

## Notes

- Commit em Conventional Commits ao fim de cada fase.
- Tarefas marcadas **requer o autor** (T017, T032, T034, T035) dependem do leitor, da sessão
  gráfica ou das VMs; os resultados ficam registrados aqui.
- Pendência herdada da Fase 2: T042 (Orca em português) em `specs/002-gnome-mvp-ui/tasks.md`.

### Registro da implementação

- **US1 (2026-12-11)**
  - Ícones gerados por `tools/gen-app-icon.py`. A arte das mãos do app tem a escala da janela (a
    ponta do indicador teria ~10 px num ícone de 128), então o gerador redesenha a mão com as mesmas
    formas (dedos em cápsula, palma arredondada) em proporção de ícone, indicador mais largo e três
    sulcos azuis na ponta.
  - T007: conferidos em 16/32/64/128 px sobre fundo claro, escuro e preto (o preto simula o contraste
    alto; o tema de contraste alto do GNOME não troca ícones coloridos e recolore o simbólico). A
    digital aparece de 32 px para cima; em 16 px a mão continua reconhecível. Ajuste fino no Inkscape
    fica a critério do autor.
  - T011: instalação num prefixo temporário (não em `~/.local`, para não mexer no menu do autor):
    lançador, recursos, tradução, `.desktop`, ícones (encontrados pelo tema de ícones pelo ID) e
    metainfo (quando existir) instalados; app abre pelo lançador instalado com o leitor simulado;
    `ninja uninstall` remove tudo, exceto os caches de ícones/atalhos que o próprio Meson recria.
    O lançador instalado deixou de gravar `__pycache__` (sobrava após desinstalar).
  - Pendente do autor (quickstart §2): busca no menu, ícone no dock e no alternador na sessão real.
  - `merge_file` não refaz o `.desktop` quando só o `.po` muda (build incremental); um build limpo
    sai certo.
- **US3 (2026-12-11)**
  - `src/core/distro.py` com leitor próprio de `os-release` (o `shlex` não trata `\$` dentro de aspas
    duplas como a especificação manda). Derivados imutáveis do Fedora (Bazzite, Bluefin, Aurora)
    são reconhecidos pela chave `OSTREE_VERSION` e recebem o comando `rpm-ostree` (análise C2);
    GeckoLinux cobre um derivado do openSUSE (C3). 18 arquivos de exemplo em `tests/data/os-release/`.
  - Mensagem de serviço ausente sem comando; nota curta da família ("Execute este comando num
    terminal:"), sem repetir "Procurar de novo", que já está na mensagem.
  - `tests/service/test_status.py::test_service_missing` atualizado: a mensagem não cita mais
    `fprintd`/`apt` (FR-016); o nome do pacote vem da orientação.
  - T026: página conferida em 360 px, pt_BR, para Fedora (`dnf`), Silverblue (`rpm-ostree` + reiniciar)
    e desconhecida (sem campo nem botão); o teste de largura mínima usa o comando mais longo
    (openSUSE).
- **US4 (2026-12-11)**
  - `tools/take-screenshots.py` roda cada idioma num subprocesso (o GTK lê o idioma uma vez por
    processo, e as strings do Blueprint ficariam em inglês); transições das pilhas desligadas para a
    captura não pegar a página anterior. As 6 imagens foram conferidas; `docs/screenshots/` saiu e o
    README usa `data/screenshots/pt_BR/`.
  - T030: `appstreamcli` sem erros nem avisos. O `developer id` passou para minúsculas (o validador
    exige rDNS em minúsculas). O teste não usa `--pedantic`: ele aponta as maiúsculas do ID do app,
    que segue o nome da organização no GitHub, não pode mudar sem trocar o ID em tudo e é aceito
    pelo Flathub.
  - T031: 18 textos do metainfo em pt_BR (136 mensagens); o metainfo gerado tem `xml:lang="pt-BR"`
    em resumo, descrição, legendas e notas de versão.
  - A data da versão 0.1.0 no metainfo é 2026-12-11; ajustar na T040 se a fase fechar em outro dia.
- **US2 (2026-12-11)**
  - T013: runtime e SDK GNOME 51 instalados na conta do usuário. O build passou de primeira (bundle
    de 80 KB). `flatpak info --show-permissions` mostra `sockets=x11;wayland;fallback-x11;`: o
    `flatpak build-finish` 1.16 grava `x11` sozinho junto com `fallback-x11`, para compatibilidade
    com versões antigas (conferido com um build vazio). O manifesto declara só as quatro permissões;
    as versões atuais do Flatpak só liberam o X11 quando não há Wayland.
  - T014: app instalado rodado dentro do sandbox (Broadway, captura por script): leitor simulado
    `enrolled` mostra as mãos; `no-service` mostra o comando do Debian lido de `/run/host/os-release`;
    sem simulação, o `fprintd` real responde pelo D-Bus (leitor "Synaptics Sensors", indicador
    direito cadastrado). Com `flatpak override --user --system-no-talk-name=net.reactivated.Fprint`,
    aparece a página "serviço não instalado", sem travar; override desfeito com `--reset`.
  - Traduções vão para a extensão `.Locale`, que o Flatpak instala só nos idiomas do sistema (aqui,
    en). O `fingerprints.mo` de pt_BR está no repositório; numa sessão em pt_BR ele é instalado.
    Para ver em pt_BR numa sessão em inglês: `flatpak config --user --set extra-languages pt_BR` e
    `flatpak update`.
  - A sessão do autor é X11: no Flatpak o app usa o `fallback-x11`.
- **T017 (2026-12-11, autor)**: `tools/validar-fase2.sh --flatpak` com o leitor real
  (Synaptics 06cb:00f0), log em `validacao-flatpak.log`. Passos 1–9 bateram com o esperado (o 3 ficou
  com a resposta em branco no log; o autor confirmou que bateu). O passo 10 (Orca) segue adiado (T042
  da Fase 2). O passo 11 foi pulado de propósito pelo autor: o layout é o mesmo código já validado na
  Fase 2 e coberto pelo teste de largura mínima. A saída do app só tem avisos do Mesa ("Failed to
  query drm device"): sem `--device=dri` (de propósito, permissões mínimas) o GTK desenha por
  software, sem efeito visível.
- **Polimento (2026-12-11)**
  - T038: build limpo (`--wipe`), `.pot` regenerado, pt_BR 136/136, ruff, pytest (693), `meson test`
    (3/3) e testes de UI (14) passaram.
  - T039: §1 e §4 passaram; §2 feita num prefixo temporário (US1); §3.1, §3.3 e §3.5 feitas acima.
    Ficam para o autor: busca no menu, dock e Alt+Tab (§2), `validar-fase2.sh --flatpak` com o
    leitor real (§3.2, T017, feita depois), GNOME Software com o bundle (§3.4, T032), instalação lado a lado
    (§3.6) e as VMs (§5, T034/T035).
