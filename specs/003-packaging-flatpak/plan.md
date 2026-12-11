# Implementation Plan: Empacotamento (Fase 3)

**Branch**: `003-packaging-flatpak` | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/003-packaging-flatpak/spec.md`

## Summary

Tornar o Fingerprints instalável: atalho (`.desktop`) e metadados da loja (metainfo AppStream)
traduzíveis pelo mesmo fluxo gettext, ícone colorido e simbólico autorais (palma com a digital na
ponta), validações no `meson test`, e um manifesto Flatpak sobre o runtime GNOME 51 com só quatro
permissões (janela + `net.reactivated.Fprint`). O núcleo ganha `distro.py`, que lê o `os-release`
do sistema hospedeiro (também dentro do Flatpak) e devolve o comando de instalação do `fprintd` da
família da distribuição; a página "serviço não instalado" passa a usá-lo. Validação no leitor real
dentro do Flatpak e em duas VMs (Fedora e Ubuntu). Decisões em [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 (compatível com 3.11+); runtime Flatpak `org.gnome.Platform` 51

**Primary Dependencies**: PyGObject, GTK 4.18+, libadwaita 1.7+, blueprint-compiler 0.16 (build, módulo do manifesto); ferramentas: Meson, flatpak-builder 1.4, appstreamcli 1.0, desktop-file-validate 0.28

**Storage**: N/A (lê `os-release`, só leitura)

**Testing**: pytest (núcleo: `test_distro.py` com arquivos `os-release` de exemplo), `meson test` (inclui validação de `.desktop` e metainfo), testes de UI opcionais (Broadway), validação manual no Flatpak e em VMs

**Target Platform**: Linux com `fprintd` no sistema; Flatpak em qualquer distribuição; referência Debian 13 + Synaptics; VMs Fedora Workstation e Ubuntu LTS

**Project Type**: app desktop (empacotamento + pequena mudança no núcleo e na interface)

**Performance Goals**: detecção da distribuição instantânea (leitura de um arquivo pequeno, uma vez por exibição da página); instalação na VM em < 5 min (SC-004)

**Constraints**: permissões Flatpak exatamente as de FR-009; build do Flatpak sem rede além das fontes declaradas; metainfo e atalho com 0 avisos; página em 360 px

**Scale/Scope**: 1 módulo de núcleo novo, 1 página ajustada, 2 arquivos de dados traduzíveis, 2 ícones, 1 manifesto, 6 capturas (3 × 2 idiomas), 1 script de capturas

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Verificação | Pré | Pós |
|---|---|---|---|
| I. Núcleo independente | `distro.py` no núcleo, só biblioteca padrão; a janela só exibe `InstallGuidance`; D-Bus continua só em `fprint.py` | ✅ | ✅ |
| II. Sem root, sem senhas | Nada roda como root; o app mostra o comando com `sudo` para a pessoa executar, não o executa; polkit segue com o `fprintd` (R4) | ✅ | ✅ |
| III. Mensagens que orientam | Mensagem de serviço ausente sem comando fixo; orientação por família traduzida; atalho e metainfo pelo gettext; pt_BR 100% | ✅ | ✅ |
| IV. Nativo e acessível | Ícone nas diretrizes do GNOME (colorido + simbólico); página continua em `Adw.StatusPage`, 360 px; campo sem comando some (não fica vazio) | ✅ | ✅ |
| V. Testável sem leitor | `distro.py` testado com arquivos de exemplo; `FINGERPRINTS_OS_RELEASE` e `FINGERPRINTS_FAKE_READER` funcionam também no Flatpak | ✅ | ✅ |
| VI. Livre e universal | Flatpak com o mínimo de permissões (R3, sem `dri`); ícone e capturas autorais; SPDX nos arquivos de código; metainfo CC0 + GPL-3.0-or-later; sem rede | ✅ | ✅ |
| VII. Simplicidade e fases | Sem pacotes nativos; sem repositório Flatpak próprio; Flathub/Weblate na Fase 4; PAM numa spec futura; dependência nova só de build (blueprint-compiler como módulo, R2) | ✅ | ✅ |

Portões de qualidade: `ruff`, `pytest`, `meson test` (com `desktop-file-validate` e
`appstreamcli validate`), `po/pt_BR.po` 100%, permissões do Flatpak destacadas no commit.

## Project Structure

### Documentation (this feature)

```text
specs/003-packaging-flatpak/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── distro.md          # API de src/core/distro.py e casos de teste
│   └── packaging.md       # .desktop, metainfo, ícones, manifesto
├── checklists/requirements.md
└── tasks.md               # /speckit-tasks
```

### Source Code (repository root)

```text
io.github.SchefferConsultingTechnology.Fingerprints.json   # NOVO: manifesto Flatpak
meson.build                          # gnome.post_install
data/
├── meson.build                      # merge_file .desktop/metainfo, ícones, testes de validação
├── io.github.SchefferConsultingTechnology.Fingerprints.desktop.in       # NOVO
├── io.github.SchefferConsultingTechnology.Fingerprints.metainfo.xml.in  # NOVO
├── icons/hicolor/scalable/apps/<ID>.svg              # NOVO
├── icons/hicolor/symbolic/apps/<ID>-symbolic.svg     # NOVO
├── screenshots/{en,pt_BR}/*.png     # NOVO (substitui docs/screenshots/)
└── ui/window.blp                    # página "serviço não instalado": nota + campo opcional
src/
├── core/
│   ├── distro.py                    # NOVO: OsRelease, DistroFamily, InstallGuidance
│   └── messages.py                  # SERVICE_MISSING sem comando fixo
└── gnome/
    ├── main.py                      # set_default_icon_name
    └── window.py                    # usa current_install_guidance()
po/POTFILES                          # + distro.py, .desktop.in, .metainfo.xml.in
po/pt_BR.po                          # traduções novas
tests/
├── data/os-release/*                # NOVO: exemplos por distribuição
├── unit/test_distro.py              # NOVO
└── ui/test_window_smoke.py          # página com/sem comando
tools/
├── gen-app-icon.py                  # NOVO: rascunho do ícone a partir de hands.svg
├── take-screenshots.py              # NOVO: capturas en/pt_BR com o leitor simulado
├── validar-fase2.sh                 # --flatpak
└── fingerprints_diag.py             # mostra a orientação da distribuição
README.md                            # instalar (código e Flatpak), capturas novas
.gitignore                           # _flatpak/, .flatpak-builder/, *.flatpak
```

**Structure Decision**: mesmo layout das Fases 1–2. Arquivos de empacotamento seguem o modelo
padrão do GNOME (manifesto na raiz, `.desktop`/metainfo/ícones em `data/`). A única lógica nova é
de núcleo (`distro.py`); a interface só troca a fonte do texto da página.

## Complexity Tracking

Sem violações da constituição.
