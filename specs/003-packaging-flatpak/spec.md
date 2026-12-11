# Feature Specification: Empacotamento (Fase 3)

**Feature Branch**: `003-packaging-flatpak`

**Created**: 2026-12-11

**Status**: Draft

**Input**: User description: "Fase 3: empacotamento do Fingerprints para que possa ser instalado e aparecer no menu de aplicativos e no GNOME Software: instalação completa (atalho no menu, página na loja, ícone), pacote Flatpak com o mínimo de permissões testado no leitor real, comando de instalação do fprintd certo para cada distribuição e teste em outra distribuição numa máquina virtual."

## Contexto

As Fases 1 e 2 entregaram o núcleo e a interface GNOME, mas o app só roda a partir do código
(`meson devenv`). Esta fase transforma o app em algo **instalável**: com atalho e ícone no menu de
aplicativos, uma página completa na loja (GNOME Software) e um pacote Flatpak que funciona em
qualquer distribuição com o serviço de digitais (`fprintd`) instalado no sistema.

O `fprintd` continua fora do pacote: ele é um serviço do sistema e é ele que conversa com o
leitor e com o polkit. Por isso, quando ele faltar, o app precisa mostrar **o comando certo para
a distribuição da pessoa**. Hoje a página "serviço não instalado" mostra sempre o comando do
Debian/Ubuntu.

Fora do escopo: envio ao Flathub, Weblate, divulgação e tornar o repositório público (Fase 4);
interface Qt (Fase 5). O status do login por digital (PAM), que a spec 002 reservava para a
"spec 003", continua adiado para uma spec própria, depois desta.

## Clarifications

### Session 2026-12-11

- Q: Qual nome deve aparecer como desenvolvedor do app nos metadados da loja? → A: "Scheffer Consulting Technology" (organização dona do repositório).
- Q: Em que idioma devem estar as capturas de tela da página da loja? → A: Inglês como padrão, com versões em português mostradas para quem usa pt_BR.
- Q: Qual deve ser a ideia visual do ícone do app? → A: Palma de mão no estilo do desenho do app, com a digital destacada na ponta de um dedo, na cor de destaque.
- Q: Qual distribuição deve ser usada na máquina virtual de teste? → A: As duas: Fedora Workstation (estável atual) e Ubuntu (LTS atual), uma VM para cada.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Instalar o app e abri-lo pelo menu de aplicativos (Priority: P1)

A pessoa instala o Fingerprints (como Flatpak ou a partir do código) e o encontra no menu de
aplicativos do GNOME, com nome, ícone próprio e descrição curta no idioma dela. Ao abrir, a janela
aparece no painel/dock com o mesmo ícone, sem um ícone genérico.

**Why this priority**: é o que separa "um projeto que roda no terminal" de "um app". Tudo o mais
nesta fase depende de o app estar instalado e encontrável.

**Independent Test**: instalar a partir do código num prefixo de usuário e, separadamente, como
Flatpak; buscar "digital" (pt_BR) e "fingerprint" (en) na visão de atividades e abrir o app.

**Acceptance Scenarios**:

1. **Given** o app instalado, **When** a pessoa busca "digital" ou "fingerprint" no menu de
   aplicativos, **Then** o Fingerprints aparece com o ícone do projeto e o subtítulo "Configure o
   login por digital" (pt_BR) ou "Set up fingerprint login" (en).
2. **Given** o app aberto, **When** a pessoa olha o dock/painel e o alternador de janelas,
   **Then** a janela aparece com o mesmo ícone e nome do atalho.
3. **Given** a sessão em tema escuro ou com contraste alto, **When** a pessoa vê o ícone no menu
   e o ícone simbólico onde o sistema usa ícones monocromáticos, **Then** ambos ficam legíveis.
4. **Given** o app instalado a partir do código, **When** a pessoa o desinstala, **Then** atalho,
   ícones e metadados são removidos junto.

---

### User Story 2 - Usar o app como Flatpak no leitor real (Priority: P1)

A pessoa instala o pacote Flatpak e usa o app normalmente: vê os dedos cadastrados, cadastra,
testa e apaga digitais no leitor real. Quando o sistema exige autorização, aparece a janela de
senha do próprio sistema (polkit), como fora do Flatpak. O pacote pede só o acesso de que precisa:
mostrar a janela e conversar com o serviço de digitais.

**Why this priority**: o Flatpak é a forma principal de distribuição prevista (Flathub na Fase 4).
Se o app não funciona dentro do sandbox, a Fase 4 não pode começar.

**Independent Test**: construir e instalar o pacote localmente, conferir as permissões declaradas
e repetir no Flatpak o roteiro de validação da Fase 2 no leitor real.

**Acceptance Scenarios**:

1. **Given** o app instalado como Flatpak e o `fprintd` instalado no sistema, **When** a pessoa
   abre o app, **Then** ela vê o nome do leitor e os dedos já cadastrados, iguais aos mostrados
   pelo app fora do Flatpak.
2. **Given** o app em Flatpak, **When** a pessoa cadastra, testa e apaga uma digital, **Then**
   cada ação funciona como fora do Flatpak, a janela de senha do sistema aparece quando o sistema
   exige, e o app nunca pede a senha ele mesmo.
3. **Given** o pacote Flatpak, **When** alguém lista as permissões dele, **Then** aparecem só as
   de exibição da janela e a conversa com o serviço de digitais: nenhum acesso a arquivos, rede,
   dispositivos ou outros serviços do sistema.
4. **Given** um cadastro em andamento no Flatpak, **When** a pessoa fecha a janela, **Then** o
   leitor é liberado na hora, como fora do Flatpak.

---

### User Story 3 - Saber como instalar o serviço de digitais na minha distribuição (Priority: P2)

Quem abre o app sem o `fprintd` instalado vê a página "serviço não instalado" com o comando de
instalação **da própria distribuição**, pronto para copiar. Se a distribuição não for conhecida,
vê uma orientação geral em vez de um comando errado.

**Why this priority**: com o Flatpak, o app chega a distribuições que não usam `apt`; mostrar um
comando errado leva a pessoa a desistir. Não bloqueia o uso de quem já tem o `fprintd`.

**Independent Test**: com o leitor simulado no modo "serviço ausente", simular os arquivos de
identificação de várias distribuições (fora e dentro do Flatpak) e conferir o comando mostrado e
copiado.

**Acceptance Scenarios**:

1. **Given** o sistema é Debian, Ubuntu ou derivado (ex.: Linux Mint, Pop!_OS), **When** a página
   "serviço não instalado" aparece, **Then** o comando mostrado é o de instalação com `apt`, com
   o serviço e o módulo de login por digital.
2. **Given** o sistema é Fedora ou derivado (ex.: RHEL, Rocky), Arch ou derivado (ex.: Manjaro,
   EndeavourOS) ou openSUSE, **When** a página aparece, **Then** o comando é o do gerenciador de
   pacotes daquela família, com os pacotes certos de cada uma.
3. **Given** uma variante imutável conhecida (ex.: Fedora Silverblue), **When** a página aparece,
   **Then** o comando é o da ferramenta de instalação dessa variante, e o texto avisa que é preciso
   reiniciar depois.
4. **Given** uma distribuição desconhecida ou sem identificação, **When** a página aparece,
   **Then** ela pede para instalar o pacote "fprintd" pelo gerenciador de pacotes da distribuição,
   sem mostrar comando nem botão de copiar.
5. **Given** o app em Flatpak, **When** a página aparece, **Then** a distribuição detectada é a do
   sistema da pessoa, não a base do pacote Flatpak.
6. **Given** um comando mostrado, **When** a pessoa clica em copiar, **Then** a área de
   transferência recebe exatamente o comando exibido e o app confirma a cópia.

---

### User Story 4 - Ver uma página completa do app na loja (Priority: P2)

Na loja (GNOME Software) ou em qualquer catálogo que leia os metadados padrão, a pessoa vê o nome,
o resumo, uma descrição do que o app faz e do que ele precisa (o serviço de digitais no sistema),
capturas de tela, licença, site do projeto, onde relatar problemas e o histórico de versões, em
português ou inglês conforme o idioma dela.

**Why this priority**: é pré-requisito do Flathub (Fase 4) e é o que convence a pessoa a instalar.
Não afeta o uso do app em si.

**Independent Test**: validar os metadados com as ferramentas padrão de validação e abrir o pacote
Flatpak local na loja, em pt_BR e em en.

**Acceptance Scenarios**:

1. **Given** o pacote Flatpak local, **When** a pessoa o abre na loja, **Then** ela vê nome, resumo,
   descrição, capturas de tela, licença e a versão 0.1.0 com notas de versão.
2. **Given** a loja em pt_BR, **When** a pessoa lê a página, **Then** resumo, descrição e notas de
   versão estão em português; em en, em inglês.
3. **Given** a descrição, **When** a pessoa a lê, **Then** ela sabe que o app precisa do serviço de
   digitais instalado no sistema e que não substitui a biometria do sistema.
4. **Given** a classificação de conteúdo, **When** a loja a mostra, **Then** o app aparece como
   adequado para todas as idades (sem rede, sem compras, sem coleta de dados).

---

### User Story 5 - Funcionar em outra distribuição (Priority: P3)

O autor instala o pacote Flatpak em duas máquinas virtuais, uma com Fedora Workstation e outra
com Ubuntu LTS, e
confirma que o app se instala, aparece no menu, mostra a página certa quando o `fprintd` falta e
funciona depois de instalá-lo.

**Why this priority**: confirma a promessa de "qualquer distribuição" antes da publicação, mas
depende das histórias anteriores e de um ambiente extra.

**Independent Test**: o mesmo roteiro manual em cada VM limpa (Fedora e Ubuntu), com o resultado
de cada uma registrado nas notas das tarefas.

**Acceptance Scenarios**:

1. **Given** uma VM limpa com Fedora Workstation ou com Ubuntu LTS, **When** o autor instala o pacote
   Flatpak, **Then** o app aparece no menu e abre.
2. **Given** a VM sem `fprintd`, **When** o app abre, **Then** a página "serviço não instalado"
   mostra o comando daquela distribuição; ao executá-lo e clicar em "Procurar de novo", o app
   passa para a página seguinte (leitor ou "nenhum leitor").
3. **Given** o leitor repassado para a VM (quando possível), **When** o autor cadastra e testa um
   dedo, **Then** funciona como no sistema principal. Sem leitor na VM, vale o leitor simulado.

---

### Edge Cases

- **`fprintd` ausente dentro do Flatpak** → a falta do serviço no sistema é detectada como fora
  do Flatpak e leva à página "serviço não instalado", nunca a um erro técnico.
- **Arquivo de identificação da distribuição ausente, ilegível ou incompleto** → orientação geral
  (User Story 3, cenário 4).
- **Distribuição identificada só pela família** (ex.: derivado que não é listado, mas declara ser
  "como Ubuntu") → usa o comando da família declarada.
- **Sessão sem agente de autenticação** (ex.: ambientes que não abrem janela de senha) → mesma
  mensagem de autorização negada da Fase 2, com orientação; o app não tenta autenticar sozinho.
- **Flatpak sem o serviço do sistema liberado** (permissão removida pela pessoa com ferramentas de
  permissões) → tratado como serviço indisponível, com a mesma página de orientação.
- **Leitor em uso por outro programa fora do sandbox** → mesma mensagem de leitor ocupado.
- **Ubuntu sem suporte a Flatpak de fábrica** (ele usa outro formato de pacotes e outra loja) →
  na VM Ubuntu, instalar o suporte a Flatpak é um passo prévio do roteiro, documentado no README,
  e não conta no tempo de SC-004.
- **Idioma sem tradução** → atalho, metadados e app em inglês.
- **Versões instaladas lado a lado** (a partir do código e Flatpak) → ambas funcionam; não é
  exigido esconder uma da outra. Como têm o mesmo ID, o menu mostra um só atalho (o de
  `~/.local/share` tem precedência); `flatpak run <ID>` abre o Flatpak de qualquer jeito.
- **Permissão do D-Bus retirada pelo usuário** (`flatpak override --no-system-talk-name=…`) →
  o app não trava: o sandbox esconde o serviço (erro `ServiceUnknown`), então aparece a página
  "serviço não instalado", a mesma de quando o `fprintd` falta; não é exigido distinguir os casos.
- **Janela estreita na página "serviço não instalado" com comandos longos** (ex.: openSUSE,
  Silverblue) → o comando continua legível/rolável e a página cabe em 360 px.

## Requirements *(mandatory)*

### Functional Requirements

**Instalação e integração com o sistema**

- **FR-001**: A instalação a partir do código DEVE instalar o app completo: executável, recursos,
  traduções, atalho do menu de aplicativos, metadados da loja e ícones.
- **FR-002**: O atalho do menu DEVE ter nome, resumo, palavras-chave de busca (ex.: digital,
  impressão digital, biometria, login, fingerprint, biometrics) e categoria de configurações, todos
  traduzíveis e traduzidos para pt_BR.
- **FR-003**: O app DEVE ter um ícone próprio colorido e uma versão simbólica (monocromática),
  ambos em formato vetorial, seguindo as diretrizes de ícones do GNOME, e criados pelo projeto
  (sem arte de terceiros). O ícone mostra uma palma de mão no estilo do desenho das mãos do app,
  com a digital destacada na ponta de um dedo, na cor de destaque; a versão simbólica mantém o
  contorno da mão com a ponta marcada.
- **FR-004**: A janela do app DEVE ser associada ao atalho instalado (mesmo identificador do app),
  para mostrar o ícone e o nome corretos no dock/painel e no alternador de janelas.
- **FR-005**: O atalho e os metadados DEVEM passar nas ferramentas padrão de validação sem erros
  nem avisos, e essa validação DEVE fazer parte dos testes do build.

**Metadados da loja**

- **FR-006**: Os metadados DEVEM incluir: nome, resumo, descrição (o que faz, o que precisa, o que
  não faz), pelo menos três capturas de tela com legenda (em inglês por padrão, com a versão em
  português de cada uma para pt_BR), licença do app (GPL-3.0-or-later),
  licença dos metadados, desenvolvedor ("Scheffer Consulting Technology", com identificador
  ligado à organização do repositório), site do projeto, página de problemas, histórico de versões
  com a versão 0.1.0 e notas, classificação de conteúdo, requisitos de exibição (tela pequena e
  teclado/ponteiro) e a relação com o atalho do menu.
- **FR-007**: Resumo, descrição, legendas e notas de versão DEVEM ser traduzíveis e traduzidos
  para pt_BR, pelo mesmo processo de traduções do app.

**Pacote Flatpak**

- **FR-008**: O projeto DEVE ter um manifesto Flatpak, na raiz do repositório e com o nome do ID do
  app, que constrói o app a partir do código sobre o runtime GNOME.
- **FR-009**: O pacote DEVE pedir somente: exibição da janela (Wayland, com alternativa X11) e
  conversa com o serviço de digitais do sistema. NÃO DEVE pedir acesso a arquivos, rede,
  dispositivos, outros serviços do sistema nem da sessão além dos que o runtime já concede.
- **FR-010**: Dentro do Flatpak, o app DEVE listar, cadastrar, testar e apagar digitais no leitor
  real, com autorização pelo polkit do sistema, sem rodar como root e sem pedir ou guardar senhas.
- **FR-011**: O pacote DEVE poder ser construído e instalado localmente, por um comando documentado
  no README, e DEVE gerar um arquivo único instalável (bundle) para testes em outras máquinas.
- **FR-012**: O leitor simulado DEVE poder ser usado também no Flatpak (opção de desenvolvimento),
  para testes em máquinas sem leitor.

**Serviço de digitais ausente**

- **FR-013**: Quando o serviço de digitais faltar, o app DEVE mostrar o comando de instalação da
  distribuição do sistema, cobrindo no mínimo: Debian/Ubuntu e derivados, Fedora e derivados
  (incluindo variante imutável), Arch e derivados, openSUSE. O comando DEVE instalar o serviço e o
  módulo de login por digital de cada família.
- **FR-014**: A distribuição DEVE ser identificada pelo arquivo de identificação padrão do sistema;
  dentro do Flatpak, pelo arquivo do sistema hospedeiro, não pelo do runtime. Derivados não
  listados DEVEM cair na família que declaram.
- **FR-015**: Para distribuição desconhecida ou sem identificação, o app DEVE mostrar orientação
  geral (instalar o pacote "fprintd" pelo gerenciador de pacotes) sem comando e sem botão de
  copiar.
- **FR-016**: A mensagem de serviço ausente do núcleo NÃO DEVE mais citar o comando de uma
  distribuição específica; o comando vem da detecção acima. Toda mensagem nova DEVE ser traduzível
  e traduzida para pt_BR.
- **FR-017**: A identificação da distribuição e a escolha do comando DEVEM ficar no núcleo, com
  testes automatizados para cada família, derivados, variante imutável, arquivo ausente e
  identificação incompleta.

**Validação**

- **FR-018**: O roteiro de validação da Fase 2 no leitor real DEVE ser repetido com o app em
  Flatpak, com resultado registrado nas notas das tarefas.
- **FR-019**: A instalação do pacote Flatpak DEVE ser testada em duas máquinas virtuais limpas,
  uma com Fedora Workstation (versão estável atual) e outra com Ubuntu (versão LTS atual), com o
  resultado de cada uma registrado nas notas das tarefas.

### Key Entities

- **Família de distribuição**: grupo de distribuições que instala o `fprintd` do mesmo jeito
  (Debian, Fedora, Fedora imutável, Arch, openSUSE, desconhecida). Atributos: como é reconhecida
  (identificador próprio e famílias declaradas), comando de instalação e observação (ex.:
  reiniciar depois).
- **Orientação de instalação**: o que a página "serviço não instalado" mostra para a família
  detectada: texto, comando (opcional) e se há botão de copiar.
- **Metadados do app**: nome, resumo, descrição, capturas, licenças, URLs, versões e
  classificação de conteúdo, publicados para menus e lojas.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Atalho e metadados passam nas validações padrão com 0 erros e 0 avisos.
- **SC-002**: O pacote Flatpak declara exatamente as permissões de FR-009: nenhuma permissão de
  arquivos, rede ou dispositivos.
- **SC-003**: 100% dos passos do roteiro de validação no leitor real (exceto o do leitor de tela,
  adiado na Fase 2) passam com o app em Flatpak.
- **SC-004**: Em cada VM limpa (Fedora e Ubuntu), com o suporte a Flatpak já disponível, a pessoa
  vai de "pacote baixado" a "app aberto mostrando o comando certo de instalação do serviço" em
  menos de 5 minutos, sem abrir o terminal para nada além do comando mostrado pelo app.
- **SC-005**: Para cada família listada em FR-013, o comando mostrado está correto (testes
  automatizados para 100% das famílias e de pelo menos um derivado de cada).
- **SC-006**: Buscar "digital" (pt_BR) ou "fingerprint" (en) no menu de aplicativos encontra o
  app em 100% das sessões testadas (sistema principal e as VMs Fedora e Ubuntu).
- **SC-007**: A página da loja mostra descrição e notas de versão em pt_BR e em en; as capturas
  são declaradas nos dois idiomas, com o texto no mesmo idioma da página. Ver as capturas
  carregadas na loja fica para a Fase 4: as URLs só respondem depois que o repositório for
  público e a tag `v0.1.0` existir.

## Assumptions

- O `fprintd` e o polkit ficam no sistema, fora do Flatpak, como nas Fases 1 e 2. O app continua
  sem acesso direto ao leitor.
- A sessão tem um agente de autenticação do polkit (padrão no GNOME). Outros ambientes ficam para
  a Fase 5.
- As capturas de tela dos metadados apontam para endereços do repositório público; enquanto o
  repositório não for público (Fase 4), a validação desses endereços pela rede pode falhar e é
  feita sem rede nesta fase. As capturas são tiradas com o leitor simulado, em inglês e em
  português, no mesmo formato das de `docs/screenshots/`.
- A primeira versão nos metadados é a 0.1.0, já usada no build.
- O runtime GNOME usado no Flatpak é a versão estável atual no momento do plano.
- Ferramentas de construção do Flatpak já estão instaladas desde a Fase 0. As VMs de teste usam a
  sessão GNOME padrão de cada distribuição; repassar o leitor USB para a VM é desejável, mas, se não for possível, o fluxo do leitor
  real é validado só no sistema principal e a VM usa o leitor simulado.
- Pacotes nativos das distribuições (.deb, .rpm) não fazem parte desta fase.
