# Quickstart: validar o empacotamento (Fase 3)

ID do app: `io.github.SchefferConsultingTechnology.Fingerprints` (abaixo, `$ID`).
Arquivos e regras: [contracts/packaging.md](contracts/packaging.md),
[contracts/distro.md](contracts/distro.md).

## 0. Pré-requisitos (uma vez)

```sh
ID=io.github.SchefferConsultingTechnology.Fingerprints
flatpak install --user flathub org.gnome.Platform//51 org.gnome.Sdk//51
```

## 1. Automático (sem leitor)

```sh
ruff check . && ruff format --check .
python3 -m pytest                       # inclui tests/unit/test_distro.py
meson setup _build --wipe && meson compile -C _build && meson test -C _build
```

Esperado: tudo passa; os testes Meson incluem `desktop-file-validate` e
`appstreamcli validate --no-net --pedantic` sem erros nem avisos (SC-001).

## 2. Instalação a partir do código

```sh
meson setup _inst --prefix="$HOME/.local" && meson install -C _inst
```

1. Buscar "digital" (sessão pt_BR) e "fingerprint" (en) nas atividades → app com ícone próprio e
   subtítulo traduzido.
2. Abrir → no dock, mesmo ícone e nome; tema escuro e contraste alto legíveis.
3. `ninja -C _inst uninstall` → atalho, ícones e metainfo somem.

## 3. Flatpak local

```sh
flatpak-builder --user --install --force-clean --repo=_flatpak/repo _flatpak/build $ID.json
flatpak info --show-permissions $ID      # SC-002
flatpak run $ID
```

1. Permissões: só `ipc`, `wayland`, `fallback-x11` e `system-talk-name net.reactivated.Fprint`.
2. Leitor real: `tools/validar-fase2.sh --flatpak` (passos 1–9 e 11; o 10, Orca, segue adiado na
   T042 da Fase 2) → todos "s" (SC-003). A janela de senha que aparece é a do sistema.
3. Leitor simulado: `flatpak run --env=FINGERPRINTS_FAKE_READER=no-service $ID` → página
   "serviço não instalado" com o comando do Debian.
4. Página da loja: `flatpak build-bundle _flatpak/repo fingerprints.flatpak $ID` e abrir
   `fingerprints.flatpak` no GNOME Software, em pt_BR e en → descrição, licença, versão 0.1.0 e
   notas (SC-007). As capturas só carregam depois que o repositório for público (Fase 4).
5. Sem a permissão do D-Bus:
   `flatpak override --user --system-no-talk-name=net.reactivated.Fprint $ID && flatpak run $ID`
   → página "serviço não instalado" (o sandbox esconde o serviço), sem travar; depois `flatpak override --user --reset $ID`.
6. Lado a lado com a instalação da §2: o menu mostra um só atalho (o de `~/.local`); `flatpak run
   $ID` abre o Flatpak; os dois funcionam.

## 4. Comando por distribuição (sem VM)

```sh
for f in tests/data/os-release/*; do
  FINGERPRINTS_OS_RELEASE=$f FINGERPRINTS_FAKE_READER=no-service meson devenv -C _build fingerprints
done
```

Conferir em cada um o comando da tabela de [research.md R7](research.md#r7-comandos-por-família);
Silverblue com aviso de reinício; desconhecida sem campo nem botão de copiar; janela em 360 px
legível. Copiar → área de transferência igual ao campo e aviso "Comando copiado".

## 5. VMs (GNOME Boxes) — Fedora Workstation e Ubuntu LTS

Copiar `fingerprints.flatpak` para cada VM.

| Passo | Fedora Workstation | Ubuntu LTS |
|---|---|---|
| Preparar | `sudo dnf remove fprintd fprintd-pam` (vem instalado) | `sudo apt install flatpak gnome-software-plugin-flatpak` + `flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo` (não conta no tempo) |
| Instalar (cronometrar, SC-004) | `flatpak install --user fingerprints.flatpak` | idem |
| Abrir pelo menu | busca "fingerprint" / "digital" | idem |
| Página "serviço não instalado" | comando `dnf` | comando `apt` |
| Rodar o comando, "Procurar de novo" | vai para "nenhum leitor" (ou leitor, com USB repassado) | idem |
| Leitor | repassar o USB no Boxes; se não der, `flatpak run --env=FINGERPRINTS_FAKE_READER=enrolled $ID` | idem |

Registrar o resultado de cada VM nas notas de `tasks.md` (FR-019).
