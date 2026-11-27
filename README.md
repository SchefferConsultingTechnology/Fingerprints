# Fingerprints

**Set up fingerprint login** · **Configure o login por digital**

App livre para cadastrar, testar e gerenciar digitais no Linux, com visual nativo do GNOME
(GTK4 + libadwaita). Ele não substitui a biometria do sistema: usa o mesmo serviço
[`fprintd`](https://fprint.freedesktop.org/) que o GNOME já usa.

> Status: em preparação (Fase 0). Ainda não há versão para instalar.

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

## Reportar problemas

Abra uma issue informando a distribuição e o modelo do leitor (saída de `lsusb`).

## Licença

[GPL-3.0-or-later](COPYING).
