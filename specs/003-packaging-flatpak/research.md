# Research: Empacotamento (Fase 3)

Ambiente verificado em 2026-12-11 (Debian 13): Flatpak 1.16.6, flatpak-builder 1.4.4,
AppStream (`appstreamcli`) 1.0.5, desktop-file-utils 0.28, blueprint-compiler 0.16.0,
Meson 1.7. Remotos `flathub` (sistema e usuário) com `org.gnome.Platform`/`org.gnome.Sdk` 50 e 51;
nenhum runtime GNOME instalado ainda. `gtk4-update-icon-cache` não está instalado (o
`gnome.post_install()` do Meson só o roda se existir).

## R1. Runtime do Flatpak

- **Decision**: `org.gnome.Platform` / `org.gnome.Sdk` **51** (estável atual).
- **Rationale**: é o que o Flathub vai exigir na Fase 4 (runtimes antigos saem de suporte); o app
  já roda em GTK 4.18 / libadwaita 1.7 e não usa nada removido depois. Python do runtime (3.13 ou
  mais novo) atende o mínimo 3.11 do projeto.
- **Alternatives considered**: 50 — funciona, mas entra em fim de vida antes da publicação.

## R2. Blueprint dentro do Flatpak

- **Decision**: declarar `blueprint-compiler` como módulo do manifesto (Meson, tag `v0.16.0`,
  `cleanup: ["*"]`), antes do módulo do app.
- **Rationale**: o Flathub constrói sem rede; tudo precisa estar no manifesto. A documentação do
  blueprint-compiler recomenda exatamente isso, e o `cleanup` impede que ele vá para o pacote
  final. Se o SDK já trouxer o compilador, o módulo continua inofensivo; a tag igual à do Debian
  garante a mesma saída dos `.blp`.
- **Alternatives considered**: depender do SDK — não há confirmação de que o SDK 51 o inclui;
  subprojeto Meson (wrap) — baixa da rede durante o build, o que o Flathub bloqueia.

## R3. Permissões do pacote (FR-009)

- **Decision**: `finish-args` = `--share=ipc`, `--socket=wayland`, `--socket=fallback-x11`,
  `--system-talk-name=net.reactivated.Fprint`. Nada de `--device=dri`, `--filesystem`,
  `--share=network`, `--socket=session-bus/system-bus` ou outros `--talk-name`.
- **Rationale**: o mínimo para mostrar a janela (Wayland; X11 só quando não houver Wayland; IPC
  que o X11 exige) e falar com o `fprintd` (princípio VI). Sem `dri`, o GTK desenha por software:
  o app tem poucos elementos e nenhuma animação pesada, então não há prejuízo visível.
  Os sinais do `fprintd` (`EnrollStatus`, `VerifyStatus`) passam pelo proxy de D-Bus do Flatpak
  porque vêm do nome liberado.
- **Alternatives considered**: `--device=dri` — comum em apps GTK4, mas é acesso a dispositivo
  que a spec proíbe e não é necessário aqui; pode ser reavaliado se a renderização por software
  falhar em alguma máquina.

## R4. Autorização (polkit) dentro do sandbox

- **Decision**: nenhuma mudança no app. O `fprintd` pergunta ao polkit pelo nome de barramento de
  quem chamou; o agente de autenticação da sessão (GNOME Shell) mostra a janela de senha, como
  fora do Flatpak.
- **Rationale**: o app nunca falou com o polkit (princípio II); ele só vê o resultado
  (`PermissionDenied`), já mapeado na Fase 1. Validado no leitor real em FR-018.
- **Alternatives considered**: `--system-talk-name=org.freedesktop.PolicyKit1` — desnecessário,
  quem conversa com o polkit é o `fprintd`.

## R5. Serviço ausente e permissão removida, dentro do Flatpak

- **Decision**: manter o mapeamento atual: `ServiceUnknown`, `NameHasNoOwner` e
  `org.freedesktop.DBus.Error.Spawn*` → `SERVICE_MISSING` (`src/core/results.py`).
- **Rationale**: com o `fprintd` ausente, o barramento responde `ServiceUnknown`; se a pessoa tirar
  a permissão do pacote, o proxy do Flatpak bloqueia o nome e a chamada também falha como nome
  desconhecido; serviço mascarado (`systemctl mask`) falha na ativação (`Spawn.*`). Os três já
  levam à página "serviço não instalado". A confirmação real fica no quickstart (VMs).
- **Alternatives considered**: diferenciar "permissão removida" com outra página — caso raro, a
  orientação de instalar/verificar o serviço continua útil; fica para depois se aparecer relato.

## R6. Identificar a distribuição (FR-013/FR-014)

- **Decision**: novo módulo de núcleo `src/core/distro.py`. Lê o primeiro arquivo que existir em
  `/run/host/os-release` (sistema hospedeiro, montado pelo Flatpak e também por toolbox/distrobox),
  `/etc/os-release`, `/usr/lib/os-release`. Usa `ID`, depois os itens de `ID_LIKE` em ordem, e
  `VARIANT_ID` para as variantes imutáveis do Fedora. Para testes e capturas, a variável
  `FINGERPRINTS_OS_RELEASE` aponta para outro arquivo (mesma ideia de `FINGERPRINTS_FAKE_READER`).
- **Rationale**: `os-release` é o padrão do systemd, presente em todas as distribuições-alvo;
  dentro do Flatpak, `/etc/os-release` é do runtime (`ID=org.gnome.Platform`), por isso o
  hospedeiro vem primeiro. Fora do Flatpak, `/run/host/os-release` não existe, e dentro de
  toolbox/distrobox o hospedeiro é mesmo onde o `fprintd` precisa estar. A leitura é só de texto,
  sem GTK (princípio I) e fácil de testar com arquivos de exemplo.
- **Alternatives considered**: `lsb_release` — não vem instalado em muitas distribuições e não
  existe no runtime; detectar pelo gerenciador de pacotes presente (`which apt`) — não funciona no
  sandbox.

## R7. Comandos por família

| Família | Reconhecida por | Comando |
|---|---|---|
| Debian | `ID`/`ID_LIKE` ∋ `debian`, `ubuntu` | `sudo apt install fprintd libpam-fprintd` |
| Fedora | `ID`/`ID_LIKE` ∋ `fedora`, `rhel`, `centos` | `sudo dnf install fprintd fprintd-pam` |
| Fedora imutável | família Fedora e (`OSTREE_VERSION` presente ou `VARIANT_ID` ∈ `silverblue`, `kinoite`, `sericea`, `onyx`, `cosmic-atomic`) — inclui Bazzite, Bluefin, Aurora | `rpm-ostree install fprintd fprintd-pam` (+ reiniciar) |
| Arch | `ID`/`ID_LIKE` ∋ `arch` | `sudo pacman -S fprintd` (o módulo PAM vem no mesmo pacote) |
| openSUSE | `ID`/`ID_LIKE` ∋ `suse`, `opensuse`, ou `ID` começa com `opensuse` | `sudo zypper install fprintd fprintd-pam` |
| Desconhecida | nada acima, arquivo ausente ou ilegível | sem comando: "instale o pacote fprintd pelo gerenciador de pacotes" |

- **Decision**: o `ID` vence o `ID_LIKE`; no `ID_LIKE`, vale o primeiro item reconhecido
  (ex.: Linux Mint `ID_LIKE="ubuntu debian"` → Debian; Rocky `ID_LIKE="rhel centos fedora"` →
  Fedora; Manjaro `ID_LIKE=arch` → Arch).
- **Rationale**: cobre as quatro famílias da spec e os derivados citados sem listar cada
  distribuição. Os nomes de pacote são os de cada família (Debian separa o módulo PAM em
  `libpam-fprintd`; Fedora e openSUSE em `fprintd-pam`; Arch junta tudo em `fprintd`).
- **Alternatives considered**: tabela por distribuição (`linuxmint`, `pop`, …) — cresce sem fim;
  derivados já declaram a família no `ID_LIKE`.

## R8. Mensagem do núcleo e página "serviço não instalado" (FR-015/FR-016)

- **Decision**: a mensagem `SERVICE_MISSING` vira genérica ("O serviço de digitais não está
  instalado. Instale-o e clique em Procurar de novo."), sem comando. A orientação da família
  (`InstallGuidance`) vem do núcleo e a janela mostra: comando no campo + botão copiar quando houver
  comando; nota de reinício para a variante imutável; sem campo e sem copiar para a família
  desconhecida (o texto pede o pacote "fprintd").
- **Rationale**: separa o "o que aconteceu" (mensagem do resultado) do "como resolver nesta
  máquina" (orientação), e mantém o `fingerprints-diag` correto em qualquer distribuição.
- **Alternatives considered**: uma mensagem por família dentro de `messages.py` — mistura detecção
  de sistema com mapeamento de resultados do `fprintd`.

## R9. Atalho, metadados e ícones no Meson (FR-001…FR-007)

- **Decision**:
  - `data/io.github.SchefferConsultingTechnology.Fingerprints.desktop.in` e
    `.metainfo.xml.in`, traduzidos com `i18n.merge_file()` (tipos `desktop` e `xml`) e instalados em
    `share/applications` e `share/metainfo`; ambos entram no `po/POTFILES`.
  - Ícones em `data/icons/hicolor/scalable/apps/<ID>.svg` e
    `data/icons/hicolor/symbolic/apps/<ID>-symbolic.svg`.
  - `gnome.post_install(gtk_update_icon_cache: true, update_desktop_database: true)`.
  - Testes Meson: `desktop-file-validate` no `.desktop` gerado e
    `appstreamcli validate --no-net --pedantic` no metainfo gerado.
  - `Categories=GTK;GNOME;Settings;HardwareSettings;`, `Keywords` traduzidas, `StartupNotify=true`,
    sem `DBusActivatable` (o app não exporta serviço D-Bus próprio).
- **Rationale**: é o caminho padrão do GNOME (mesma estrutura do modelo do GNOME Builder) e o que o
  Flathub valida. `--no-net` porque as capturas só ficam acessíveis quando o repositório for
  público (Fase 4); `--pedantic` mantém a meta de 0 avisos (SC-001).
- **Alternatives considered**: escrever `.desktop`/metainfo já traduzidos à mão — duplica o
  trabalho das traduções e quebra o fluxo do Weblate da Fase 4.

## R10. Janela ligada ao atalho (FR-004)

- **Decision**: o `Adw.Application` já usa o ID do app; o atalho tem o mesmo nome do ID. Somar
  `Gtk.Window.set_default_icon_name(APPLICATION_ID)` no início do app para X11 e diálogos.
- **Rationale**: no Wayland, o GNOME Shell associa a janela ao `.desktop` pelo ID da aplicação; no
  X11, pelo `WM_CLASS`, que o GTK deriva do mesmo ID. O ícone padrão cobre o caso X11.
- **Alternatives considered**: `StartupWMClass` no `.desktop` — redundante quando o ID coincide.

## R11. Ícone do app (FR-003)

- **Decision**: SVG autoral em 128×128 no estilo dos ícones do GNOME (formas simples, leve volume
  na base): uma palma vista de frente, desenhada a partir das formas de `data/hands/hands.svg`,
  com a ponta do indicador destacada com sulcos de digital na cor de destaque padrão (azul do
  GNOME). Versão simbólica 16×16 só de contornos (mão + ponta marcada). Um gerador
  (`tools/gen-app-icon.py`) parte do SVG das mãos e o resultado é ajustado à mão no Inkscape, como
  na Fase 2.
- **Rationale**: decisão do autor na clarificação; reaproveita a arte autoral existente
  (princípio VI) e diferencia o app dos ícones genéricos de digital.
- **Alternatives considered**: desenhar do zero — mais trabalho e perde a identidade com o app.

## R12. Capturas de tela (FR-006, clarificação)

- **Decision**: capturas em `data/screenshots/en/` e `data/screenshots/pt_BR/` (mãos, cadastro
  concluído, lista; 760×680, tema claro, leitor simulado), geradas por `tools/take-screenshots.py`
  (Broadway, mesmo método usado para atualizar `maos.png` na Fase 2). O metainfo usa a imagem em
  inglês como padrão e `<image xml:lang="pt-BR">` para a versão em português; as URLs apontam para
  `https://raw.githubusercontent.com/SchefferConsultingTechnology/Fingerprints/v0.1.0/data/screenshots/…`.
  O README passa a usar as capturas em pt_BR desse diretório, e `docs/screenshots/` é removido.
- **Rationale**: o Flathub pede inglês como padrão e URLs estáveis (tag, não branch); um só lugar
  para as capturas evita cópias desatualizadas; capturas geradas por script são reproduzíveis a
  cada mudança de tela.
- **Alternatives considered**: capturas manuais — difíceis de repetir igual nos dois idiomas; URL
  do branch `development` — muda sem aviso, o Flathub desaconselha.

## R13. Código-fonte no manifesto

- **Decision**: nesta fase, o módulo do app usa `{"type": "dir", "path": "."}` (constrói a cópia
  local). Na Fase 4, troca para `git` com tag e commit.
- **Rationale**: permite testar mudanças sem commit/tag; o repositório ainda é privado.
- **Alternatives considered**: `git` com URL do GitHub já agora — exigiria acesso de rede ao
  repositório privado durante o build.

## R14. Construir, instalar e distribuir localmente (FR-011/FR-012)

- **Decision**:
  - `flatpak-builder --user --install --force-clean --repo=_flatpak/repo _flatpak/build <manifesto>`
    instala na conta do usuário;
  - `flatpak build-bundle _flatpak/repo fingerprints.flatpak <ID>` gera o arquivo único para as VMs
    (`flatpak install --user fingerprints.flatpak`, que também baixa o runtime do Flathub);
  - leitor simulado no Flatpak: `flatpak run --env=FINGERPRINTS_FAKE_READER=enrolled <ID>`.
  - `_flatpak/`, `.flatpak-builder/` e `*.flatpak` no `.gitignore`.
- **Rationale**: comandos padrão do Flatpak, sem script próprio; o bundle evita montar um
  repositório remoto para testar nas VMs.
- **Alternatives considered**: publicar um repositório Flatpak próprio — fora do escopo (Fase 4).

## R15. Validação manual no Flatpak (FR-018)

- **Decision**: `tools/validar-fase2.sh` aceita `--flatpak` (abre `flatpak run <ID>` em vez de
  `meson devenv`) e grava num log próprio; o roteiro das VMs fica no quickstart.
- **Rationale**: reaproveita os mesmos passos já validados na Fase 2.
- **Alternatives considered**: roteiro novo — duplicaria os passos.

## R16. Testes nas VMs (FR-019)

- **Decision**: VMs com GNOME Boxes (já usa KVM; repasse USB por clique), Fedora Workstation
  estável e Ubuntu LTS. No Fedora, o `fprintd` vem instalado: para ver a página "serviço não
  instalado", remove-se com `sudo dnf remove fprintd fprintd-pam` antes do teste. No Ubuntu,
  instala-se o Flatpak (`sudo apt install flatpak gnome-software-plugin-flatpak` + remoto Flathub)
  antes do roteiro (caso-limite da spec).
- **Rationale**: Boxes é a ferramenta nativa do GNOME e repassa o leitor USB com um clique, o que
  permite testar o leitor real também na VM quando o sensor aceitar.
- **Alternatives considered**: virt-manager — mais controle, mas mais passos para o mesmo teste.
