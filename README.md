# Fingerprints

**Set up fingerprint login** · **Configure o login por digital**

App livre para cadastrar, testar e gerenciar digitais no Linux, com visual nativo do GNOME
(GTK4 + libadwaita). Ele não substitui a biometria do sistema: usa o mesmo serviço
[`fprintd`](https://fprint.freedesktop.org/) que o GNOME já usa.

> Status: em desenvolvimento. Interface (Fase 2) concluída; próximo passo é o empacotamento
> (Fase 3). Ainda não há versão para instalar.

![Escolha do dedo no desenho das mãos](data/screenshots/pt_BR/hands.png)

## O que o app vai fazer (MVP)

- Detectar o leitor e explicar quando ele não for encontrado.
- Escolher o dedo num desenho das duas mãos, vendo os dedos já cadastrados.
- Cadastro guiado, com progresso ("3 de 8") e mensagens que dizem o que fazer.
- Testar a digital logo depois do cadastro.
- Apagar um dedo ou todos, com confirmação.
- Mostrar se o login por digital (PAM) está ativo e como ativá-lo.

## Requisitos

- Leitor de digital suportado pela libfprint —
  [lista de dispositivos](https://fprint.freedesktop.org/supported-devices.html).
- `fprintd` instalado no sistema. No Debian/Ubuntu:

  ```sh
  sudo apt install fprintd libpam-fprintd
  ```

## Desenvolvimento

Dependências no Debian 13:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 \
    meson ninja-build gettext blueprint-compiler \
    fprintd libpam-fprintd flatpak flatpak-builder git
```

Ferramentas de teste e lint (o `pytest` precisa ser o do sistema, que enxerga o PyGObject):

```sh
sudo apt install python3-pytest ruff   # ou: snap install ruff
python3 -m pytest                      # roda sem leitor e sem fprintd
ruff check . && ruff format --check .
```

Ferramenta de diagnóstico (só para desenvolvimento) para exercitar o núcleo pelo terminal:

```sh
tools/fingerprints-diag --lang pt_BR status                      # leitor real
tools/fingerprints-diag --lang pt_BR enroll left-index-finger
tools/fingerprints-diag --fake flaky --lang pt_BR enroll left-thumb   # leitor simulado
tools/fingerprints-diag --help
```

Cenários do leitor simulado: `empty`, `enrolled`, `swipe`, `no-reader`, `no-service`, `busy`,
`auth-denied`, `flaky`, `disconnect` (também via `FINGERPRINTS_FAKE_READER=<cenário>`).

O projeto usa [Spec Kit](https://github.com/github/spec-kit) (spec-driven development). Os
princípios estão em [`.specify/memory/constitution.md`](.specify/memory/constitution.md) e a
orientação inicial do produto em [`docs/`](docs/).

```text
src/core/    núcleo: fprintd, dedos, mensagens (sem GTK)
src/gnome/   interface GTK4 + libadwaita
data/        telas (.blp), ícones, .desktop, metainfo
po/          traduções (gettext)
tests/       testes do núcleo com leitor simulado
```

## Rodar o app a partir do código

```sh
meson setup _build                       # uma vez
meson compile -C _build
meson devenv -C _build fingerprints      # leitor real
FINGERPRINTS_FAKE_READER=enrolled meson devenv -C _build fingerprints   # leitor simulado
meson test -C _build                     # testes
```

## Instalar como Flatpak (teste local)

O pacote ainda não está no Flathub. Para construir e instalar na sua conta:

```sh
ID=io.github.SchefferConsultingTechnology.Fingerprints
flatpak install --user flathub org.gnome.Platform//51 org.gnome.Sdk//51   # uma vez (~1 GB)
flatpak-builder --user --install --force-clean --repo=_flatpak/repo _flatpak/build $ID.json
flatpak run $ID
flatpak run --env=FINGERPRINTS_FAKE_READER=enrolled $ID                 # leitor simulado
flatpak build-bundle _flatpak/repo fingerprints.flatpak $ID             # arquivo para outra máquina
```

O `fprintd` continua instalado no sistema, fora do Flatpak. O pacote pede só o necessário para
mostrar a janela e conversar com o serviço de digitais do sistema
(`--system-talk-name=net.reactivated.Fprint`): sem acesso a arquivos, rede ou dispositivos. A
senha, quando o sistema pedir, é digitada na janela do próprio sistema (polkit), nunca no app.

| Cadastro guiado | Lista alternativa |
|---|---|
| ![Cadastro concluído](data/screenshots/pt_BR/enroll-done.png) | ![Lista de dedos](data/screenshots/pt_BR/list.png) |

## Reportar problemas

Abra uma issue informando a distribuição e o modelo do leitor (saída de `lsusb`).

## Licença

[GPL-3.0-or-later](COPYING).
