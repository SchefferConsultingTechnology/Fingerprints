# Implementation Plan: Interface GNOME do MVP (Fase 2)

**Branch**: `002-gnome-mvp-ui` | **Date**: 2026-11-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/002-gnome-mvp-ui/spec.md`

## Summary

Construir o app GNOME (GTK4 + libadwaita, PyGObject, Blueprint) sobre o núcleo da Fase 1: tela
inicial com estado do leitor, **desenho das duas mãos** em que cada dedo é um botão acessível
desenhado a partir de um SVG autoral (a ponta ganha a digital — decisão A), cadastro guiado com
progresso e pulso a cada toque, teste, recadastro e exclusão com confirmação. A lógica de tela
fica no núcleo (`flows.py`, `handart.py`), testável sem display; os widgets só desenham. Meson
mínimo entra agora para compilar Blueprint, GResource e traduções. Decisões em
[research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 (compatível com 3.11+)

**Primary Dependencies**: PyGObject 3.50, GTK 4.18, libadwaita 1.7, blueprint-compiler 0.16 (build)

**Storage**: N/A

**Testing**: pytest (núcleo, flows, handart, fumaça da janela pulada sem display), `meson test`, validação manual guiada

**Target Platform**: GNOME / qualquer desktop com GTK4 no Linux; referência Debian 13 + Synaptics

**Project Type**: app desktop (interface GNOME sobre o núcleo)

**Performance Goals**: interface sempre responsiva (SC-005); feedback de toque visível em < 100 ms após o evento

**Constraints**: janela ≥ 360 px; tema claro/escuro e cor de destaque; reduzir movimento; nenhuma operação bloqueante no laço GTK

**Scale/Scope**: 3 páginas, 1 widget de desenho (mãos) com 10 botões de dedo, ~6 diálogos/toasts

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Verificação | Pré | Pós |
|---|---|---|---|
| I. Núcleo independente | Interface em `src/gnome/`; lógica de fluxo e leitura do SVG em `src/core/` sem GTK; D-Bus continua só em `fprint.py` | ✅ | ✅ |
| II. Sem root, sem senhas | App avisa da senha antes (FR-009), nunca a pede; fechar a janela libera o leitor (R10) | ✅ | ✅ |
| III. Mensagens que orientam | Instruções vêm do núcleo; strings novas com `_()` em `.blp` e `.py`; pt_BR completo (teste existente estendido) | ✅ | ✅ |
| IV. Nativo e acessível | Adw widgets padrão; um passo por tela; cada dedo é botão acessível; lista alternativa; anúncios; breakpoint 360 px; reduzir movimento | ✅ | ✅ |
| V. Testável sem leitor | `flows.py`/`handart.py` testados com o leitor simulado; app abre com `FINGERPRINTS_FAKE_READER` | ✅ | ✅ |
| VI. Livre e universal | SVG autoral (referência gerada pelo autor via ChatGPT, não distribuída no app); SPDX em todos os arquivos; nenhuma dependência nova | ✅ | ✅ |
| VII. Simplicidade e fases | Meson só para build/execução (Flatpak, metainfo, `.desktop` na Fase 3); PAM na spec 003 | ✅ | ✅ |

Portões de qualidade: `ruff`, `pytest`/`meson test`, Blueprint compila, `po/pt_BR.po` 100%.

## Project Structure

### Documentation (this feature)

```text
specs/002-gnome-mvp-ui/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ui-screens.md     # telas, navegação, diálogos, acessibilidade
│   ├── hand-art.md       # contrato do hands.svg
│   └── core-flows.md     # EnrollFlow, VerifyFlow, FlowView, load_hand_art
├── checklists/requirements.md
└── tasks.md              # /speckit-tasks
```

### Source Code (repository root)

```text
meson.build                          # projeto, dependências, subdirs
src/
├── meson.build                      # instala o pacote, gera o lançador
├── fingerprints.in                  # lançador (configure_file): paths, GResource, main()
├── core/
│   ├── flows.py                     # NOVO: EnrollFlow, VerifyFlow, FlowView
│   └── handart.py                   # NOVO: load_hand_art() → HandArt
└── gnome/
    ├── __init__.py
    ├── main.py                      # Adw.Application, i18n, ações (quit, about)
    ├── window.py                    # janela, NavigationView, estados da página principal
    ├── hands_view.py                # HandsView (palmas) + FingerButton (dedo acessível)
    ├── fingers_list.py              # lista alternativa (Adw.ActionRow)
    ├── enroll_page.py               # página de cadastro (desenha FlowView)
    ├── verify_page.py               # página de teste
    └── dialogs.py                   # confirmações (Adw.AlertDialog)
data/
├── meson.build                      # blueprint → .ui, gresource
├── fingerprints.gresource.xml
├── style.css                        # cores por variáveis do tema
├── hands/hands.svg                  # arte autoral (contrato hand-art.md)
└── ui/
    ├── window.blp
    ├── enroll-page.blp
    ├── verify-page.blp
    └── fingers-list.blp
po/
├── meson.build                      # i18n.gettext
├── POTFILES                         # + .blp e src/gnome/*.py
└── pt_BR.po
tests/
├── unit/test_handart.py             # SVG do repositório válido; erros claros
├── service/test_flows.py            # transições de FlowView com FakeBackend
└── ui/test_window_smoke.py          # pulado sem display
```

**Structure Decision**: mantém `src/` como pacote `fingerprints` (Fase 1, R13) e acrescenta
`src/gnome/`. O Meson instala `src/` em `pkgdatadir/fingerprints` (modelo GNOME Builder) e gera
o lançador; testes continuam importando direto do código-fonte.

## Ordem de implementação sugerida

1. Meson mínimo + lançador + janela vazia rodando (`meson devenv`).
2. `handart.py` + `hands.svg` + testes.
3. `flows.py` + testes.
4. Página principal: estados (LOADING/NO_SERVICE/NO_READER/ERROR) e `HandsView` com estados dos dedos (US1).
5. Página de cadastro (US2) → teste (US3) → popover, diálogos, apagar e recadastrar (US4).
6. Lista alternativa, anúncios, atalhos, breakpoint, reduzir movimento (US5).
7. Traduções, quickstart completo, validação no Synaptics.

## Complexity Tracking

| Item | Por que é necessário | Alternativa mais simples rejeitada porque |
|---|---|---|
| Meson antes da Fase 3 | Blueprint e GResource exigem etapa de build | Script próprio seria descartado na Fase 3 (R8) |
| `flows.py` no núcleo | Lógica de tela testável sem display e reutilizável no KDE | Lógica nos widgets não seria testável (Princípio V) |
