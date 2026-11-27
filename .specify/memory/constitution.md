<!--
Sync Impact Report
- Version change: (template) → 1.0.0
- Princípios definidos (primeira ratificação):
  I. Núcleo Independente da Interface
  II. Sem Root, Sem Senhas: o Sistema Decide
  III. Mensagens que Orientam, em Dois Idiomas
  IV. Experiência Nativa e Acessível (GNOME HIG)
  V. Testável sem Leitor (NÃO NEGOCIÁVEL para o núcleo)
  VI. Software Livre e Distribuição Universal
  VII. Simplicidade e Entrega por Fases
- Seções adicionadas: Restrições Técnicas; Fluxo de Desenvolvimento e Portões de Qualidade; Governança
- Seções removidas: nenhuma
- Templates verificados (lidos em tempo de execução, sem alteração necessária):
  ✅ .specify/templates/plan-template.md (Constitution Check usa este arquivo)
  ✅ .specify/templates/spec-template.md
  ✅ .specify/templates/tasks-template.md
- TODOs pendentes: nenhum
-->

# Fingerprints Constitution

Fingerprints ("Set up fingerprint login" / "Configure o login por digital") é um app livre para
cadastrar, testar e gerenciar digitais no Linux, usando o serviço `fprintd` do sistema.
ID do app: `io.github.SchefferConsultingTechnology.Fingerprints`.

## Core Principles

### I. Núcleo Independente da Interface

- O código DEVE ser dividido em `src/core/` (núcleo) e uma pasta por interface (`src/gnome/`,
  futuramente `src/kde/`).
- O núcleo NÃO DEVE importar GTK, libadwaita, Qt ou qualquer biblioteca de interface. Ele pode
  usar apenas a biblioteca padrão do Python e `gi.repository` `Gio`/`GLib`.
- Toda comunicação com o `fprintd` (D-Bus `net.reactivated.Fprint`) DEVE ficar isolada em
  `src/core/fprint.py` (ou módulos do núcleo chamados por ele). As telas NÃO DEVEM conhecer
  D-Bus, caminhos de objeto ou nomes de métodos.
- Nomes de dedos, estados do cadastro e mensagens traduzidas pertencem ao núcleo.

**Por quê**: permite testar sem hardware e levar o app para outros ambientes escrevendo só uma
interface nova.

### II. Sem Root, Sem Senhas: o Sistema Decide

- O app NUNCA DEVE rodar como root nem pedir para ser executado com `sudo`/`pkexec`.
- O app NUNCA DEVE acessar o leitor diretamente (USB, libfprint). Todo acesso passa pelo
  `fprintd`.
- O app NUNCA DEVE pedir, ler, guardar ou repassar senhas. Autorização é responsabilidade do
  polkit, acionado pelo `fprintd`.
- Antes de uma ação que pode exigir autorização, o app DEVE avisar que o sistema pode pedir uma
  senha. Cancelamento ou negação de autorização DEVE gerar mensagem clara e opção de tentar
  de novo.
- O leitor DEVE ser sempre liberado (`Release`, `EnrollStop`, `VerifyStop`) em sucesso, erro,
  cancelamento ou fechamento da janela.
- Alterações sensíveis no sistema (como ativar o login por digital no PAM) NÃO DEVEM ser feitas
  no MVP; o app apenas verifica e orienta.

**Por quê**: segurança e confiança do usuário; mesmo comportamento de permissões do GNOME, sem
código privilegiado no app.

### III. Mensagens que Orientam, em Dois Idiomas

- Toda string visível ao usuário DEVE ser traduzível via `gettext`.
- Português do Brasil (`pt_BR`) e inglês DEVEM estar completos em toda versão publicada.
- Cada resultado do `fprintd` (`EnrollStatus`, `VerifyStatus`, erros D-Bus) DEVE ser mapeado
  para uma mensagem que diz ao usuário **o que fazer** ("Centralize o dedo no leitor"), não
  apenas o que deu errado.
- Códigos, nomes de sinais, caminhos D-Bus e mensagens técnicas em inglês NÃO DEVEM aparecer
  na interface; podem ir apenas para logs.
- Resultados desconhecidos DEVEM cair numa mensagem genérica útil, nunca em texto cru.

**Por quê**: a principal falha do diálogo atual é a falta de orientação e mensagens genéricas em
inglês.

### IV. Experiência Nativa e Acessível (GNOME HIG)

- A interface GNOME DEVE usar GTK4 + libadwaita e seguir as GNOME Human Interface Guidelines,
  incluindo tema claro/escuro automático e layout adaptativo.
- Um passo por tela. Informação técnica NÃO DEVE aparecer no fluxo principal.
- O progresso do cadastro DEVE ser explícito ("3 de 8") e cada toque aceito DEVE ter confirmação
  visual.
- O app DEVE detectar e explicar: leitor ausente, `fprintd` não instalado, leitor ocupado, leitor
  desconectado e leitor sem espaço.
- Todo controle DEVE ter rótulo acessível e ser operável por teclado; o desenho das mãos DEVE ter
  alternativa acessível (lista de dedos). Animações DEVEM respeitar a preferência de reduzir
  movimento.

**Por quê**: visual nativo é o diferencial para quem ainda não tem o GNOME 51 e é requisito para
uma futura candidatura ao GNOME Circle.

### V. Testável sem Leitor (NÃO NEGOCIÁVEL para o núcleo)

- O núcleo DEVE expor uma interface de dispositivo que tenha uma implementação real (D-Bus) e uma
  simulada (leitor falso) com o mesmo contrato.
- Todo código novo do núcleo DEVE vir com testes automatizados (`pytest`) usando o leitor
  simulado, escritos antes ou junto da implementação, cobrindo caminhos de sucesso e de erro
  (cancelamento de senha, leitor ocupado, leitor ausente, desconexão).
- O mapeamento resultado → mensagem DEVE ter teste que garante que todo resultado documentado do
  `fprintd` tem mensagem.
- A interface DEVE poder ser executada com o leitor simulado (ex.: variável de ambiente ou opção
  de desenvolvimento) para desenvolvimento e capturas de tela.
- Antes de cada versão, o fluxo completo DEVE ser validado manualmente num leitor real.

**Por quê**: o sensor nem sempre está à mão, e o hardware é a parte mais instável do sistema.

### VI. Software Livre e Distribuição Universal

- Licença: GPL-3.0-or-later. Todo arquivo de código DEVE ter cabeçalho SPDX
  (`SPDX-License-Identifier: GPL-3.0-or-later`).
- Código de terceiros só PODE entrar com licença compatível e registrada. Do Enroll (MPL-2.0)
  aproveitam-se ideias, não arquivos.
- A distribuição principal é Flatpak/Flathub. O manifesto DEVE pedir o mínimo de permissões:
  acesso ao barramento do sistema apenas via `--system-talk-name=net.reactivated.Fprint`,
  além do necessário para exibir a janela.
- O app DEVE funcionar em qualquer distribuição com `fprintd` instalado, e DEVE detectar a
  ausência do `fprintd` e explicar como instalá-lo.
- Sem telemetria, sem rede, sem coleta de dados. Dados biométricos ficam somente no `fprintd`.

**Por quê**: projeto comunitário, sem fins comerciais, que precisa da confiança do usuário e da
aprovação do Flathub.

### VII. Simplicidade e Entrega por Fases

- O trabalho segue as fases do roteiro (0 Preparação → 1 Comunicação → 2 Interface MVP →
  3 Empacotamento → 4 Publicação → 5 Outros ambientes). Uma fase só começa quando a anterior
  funciona.
- O MVP se limita a: tela inicial com detecção do leitor, escolha do dedo, captura guiada,
  teste, gerenciar (apagar) e status do login por digital.
- Dependências novas além da stack definida DEVEM ser justificadas no plano da feature.
- Abstrações só entram quando há um segundo uso concreto (YAGNI), exceto a separação
  núcleo/interface do Princípio I.

**Por quê**: fazer o básico muito bem antes de crescer.

## Restrições Técnicas

| Camada | Escolha |
|---|---|
| Linguagem | Python 3 (versão mínima a ser a do runtime GNOME do Flatpak e do Debian 13) |
| Interface GNOME | GTK4 + libadwaita via PyGObject |
| Telas | Blueprint (`.blp`), compilado para `.ui` no build |
| Comunicação | `Gio.DBusProxy` / `Gio.DBusConnection` com o barramento do sistema (sem bibliotecas extras) |
| Build | Meson + Ninja |
| Traduções | gettext (`po/`, `LINGUAS`, `POTFILES`), preparado para Weblate |
| Empacotamento | Flatpak, runtime `org.gnome.Platform` |
| Testes | pytest (núcleo), leitor simulado |
| Qualidade | ruff (lint + formatação) |

- Plataformas-alvo iniciais: Debian 13 e versões LTS de outras distribuições, fora e dentro do
  Flatpak.
- Chamadas D-Bus DEVEM ser assíncronas na interface; a janela nunca pode travar esperando o
  leitor ou o polkit.
- Estrutura de pastas segue `docs/` (orientação inicial): `src/core`, `src/gnome`, `data/ui`,
  `data/icons`, `po`, `tests`.

## Fluxo de Desenvolvimento e Portões de Qualidade

- Toda feature segue o Spec Kit: `/speckit-specify` → (`/speckit-clarify`) → `/speckit-plan` →
  `/speckit-tasks` → (`/speckit-analyze`) → `/speckit-implement`, numa branch própria
  (`NNN-nome-da-feature`).
- O plano de cada feature DEVE passar pelo "Constitution Check" contra os sete princípios;
  violações DEVEM ser justificadas na tabela de complexidade do plano.
- Antes de integrar uma branch, DEVEM passar:
  - `ruff check` e `ruff format --check`;
  - `pytest` (núcleo, leitor simulado);
  - `meson test` quando o build existir;
  - `appstreamcli validate` / `desktop-file-validate` quando metainfo e `.desktop` existirem;
  - nenhuma string visível sem `_()`, e `pt_BR.po` atualizado.
- Mudanças que tocam permissões (polkit, PAM, permissões do Flatpak) DEVEM ser destacadas na
  descrição da mudança.
- Commits em formato Conventional Commits (`feat:`, `fix:`, `docs:`, ...).

## Governance

- Esta constituição prevalece sobre outras práticas do projeto. Em conflito, ela vence ou deve
  ser emendada.
- Emendas são feitas com `/speckit-constitution`, registradas no Sync Impact Report no topo deste
  arquivo e comitadas com mensagem `docs: amend constitution to vX.Y.Z`.
- Versionamento semântico da constituição:
  - MAJOR: remoção ou redefinição incompatível de princípio;
  - MINOR: novo princípio/seção ou ampliação material de regra;
  - PATCH: esclarecimentos e correções de redação.
- Toda revisão de código e todo plano de feature DEVEM verificar conformidade com os princípios.
- Orientação de desenvolvimento em tempo de execução para agentes fica em `CLAUDE.md`; o
  documento de referência do produto fica em `docs/`.

**Version**: 1.0.0 | **Ratified**: 2026-11-27 | **Last Amended**: 2026-11-27
