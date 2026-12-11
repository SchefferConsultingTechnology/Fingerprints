# Fingerprints — guia para agentes

App GTK4 + libadwaita (Python/PyGObject) para cadastrar digitais via `fprintd` (D-Bus de sistema
`net.reactivated.Fprint`). App ID: `io.github.SchefferConsultingTechnology.Fingerprints`.
Repositório: github.com/SchefferConsultingTechnology/Fingerprints.

## Fontes de verdade

- Princípios (obrigatórios): `.specify/memory/constitution.md`
- Orientação do produto, API do fprintd, mensagens sugeridas e roteiro: `docs/App de Cadastro de
  Digital para Linux — Orientação Inicial.pdf`
- Specs de features: `specs/NNN-*/` (gerados pelo Spec Kit)

## Regras rápidas

- `src/core/` nunca importa GTK/Adw/Qt. D-Bus só em `src/core/fprint.py`.
- Nunca rodar como root, nunca pedir/guardar senha — polkit cuida disso via fprintd.
- Toda string visível com `_()`; pt_BR e en completos; mensagens dizem o que fazer.
- Núcleo testado com pytest e leitor simulado; sempre liberar o leitor (`Release`).
- Cabeçalho `# SPDX-License-Identifier: GPL-3.0-or-later` em todo arquivo de código.
- Commits no formato Conventional Commits.

## Feature ativa

`003-packaging-flatpak` — empacotamento: `.desktop`/metainfo/ícones em `data/`, manifesto
Flatpak `io.github.SchefferConsultingTechnology.Fingerprints.json` (runtime GNOME 51, permissões
só de janela + `--system-talk-name=net.reactivated.Fprint`), e `src/core/distro.py` (comando de
instalação do `fprintd` pela distribuição, lendo `/run/host/os-release` primeiro). Plano em
`specs/003-packaging-flatpak/plan.md`.
Build: `meson setup _build && meson compile -C _build`;
rodar: `meson devenv -C _build fingerprints` (simulado: `FINGERPRINTS_FAKE_READER=empty`;
outra distro: `FINGERPRINTS_OS_RELEASE=<arquivo>`).
Testes: `python3 -m pytest` / `meson test -C _build`; lint: `ruff check . && ruff format --check .`.
Testes de UI (opcionais): `gtk4-broadwayd :7 &` e `GDK_BACKEND=broadway BROADWAY_DISPLAY=:7
FINGERPRINTS_UI_TESTS=1 python3 -m pytest tests/ui -o addopts=""`.
Capturas (`data/screenshots/{en,pt_BR}/`, usadas no README e no metainfo): `tools/take-screenshots.py`
no Broadway; ícones: `tools/gen-app-icon.py`.

## Fluxo Spec Kit

`/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` →
`/speckit-analyze` → `/speckit-implement`

## Comandos úteis

```sh
fprintd-list $USER
busctl introspect net.reactivated.Fprint /net/reactivated/Fprint/Device/0
pkaction --verbose --action-id net.reactivated.fprint.device.enroll
```
