# Research: Comunicação com o leitor (Fase 1)

Fontes: interface D-Bus instalada (`/usr/share/dbus-1/interfaces/net.reactivated.Fprint.*.xml`),
strings do binário `/usr/libexec/fprintd` 1.94.5, política polkit local e testes manuais da Fase 0
(`docs/fase-0-ambiente.md`).

## R1. Senha cancelada × autorização negada

- **Decision**: tratar as duas como um único resultado, `AUTH_NOT_GRANTED`, com mensagem que cobre
  os dois casos e oferece tentar de novo.
- **Rationale**: o fprintd chama `polkit_authority_check_authorization_sync` e, se o resultado não
  for autorizado, devolve `net.reactivated.Fprint.Error.PermissionDenied` com o texto
  `"Not Authorized: <ação>"`. Não há sinal de "dismissed" no erro, então o app não consegue
  distinguir. O texto do erro não é contrato estável e não deve ser usado.
- **Alternatives considered**: consultar o polkit diretamente antes da ação (`CheckAuthorization`
  sem interação) para saber se a conta tem permissão — rejeitado na Fase 1: dobra a complexidade,
  exige falar com outro serviço D-Bus e uma permissão extra no Flatpak. Pode voltar numa fase
  futura se o retorno de usuários pedir.
- **Impacto na spec**: FR-014 e os cenários de cancelamento foram ajustados para "autorização não
  concedida" (ver spec atualizada).

## R2. Chamadas que abrem a janela de senha

- **Decision**: chamadas que podem acionar o polkit (`Claim`, `EnrollStart`, `VerifyStart`,
  `DeleteEnrolledFinger`, `DeleteEnrolledFingers2`) usam tempo-limite D-Bus **infinito**
  (`G_MAXINT`) e são sempre assíncronas. As demais usam o padrão (25 s).
- **Rationale**: a checagem do polkit é síncrona dentro do fprintd; a resposta só chega depois que
  a pessoa digita ou cancela a senha. Com o tempo-limite padrão, uma pessoa que demora mais de 25 s
  receberia um erro falso.
- **Alternatives considered**: tempo-limite longo fixo (ex.: 5 min) — rejeitado; não há ganho e
  ainda pode falhar com quem se afasta.

## R3. Recadastrar um dedo já cadastrado

- **Decision**: `enroll(finger, replace=False)` verifica a lista antes; se o dedo já existe,
  devolve `FINGER_ALREADY_ENROLLED` sem tocar no leitor. Com `replace=True`, o núcleo apaga o dedo
  (`DeleteEnrolledFinger`) e então inicia o cadastro.
- **Rationale**: o fprintd 1.94 recusa `EnrollStart` com
  `net.reactivated.Fprint.Error.FingerAlreadyEnrolled` (a entidade está no XML, mas não
  declarada no DTD — bug de documentação do fprintd; o nome existe no binário).
- **Consequência**: se a pessoa confirmar a substituição e depois cancelar o cadastro, a digital
  antiga já terá sido apagada. A mensagem de confirmação (responsabilidade da interface) DEVE dizer
  isso. Registrado como caso-limite.
- **Alternatives considered**: cadastrar em outro dedo temporário e trocar — impossível, o fprintd
  não renomeia digitais.

## R4. Contagem de toques

- **Decision**: progresso = nº de `enroll-stage-passed` + 1 no `enroll-completed`. Total = propriedade
  `num-enroll-stages` lida **depois** do `Claim`; valores ≤ 0 viram "total desconhecido".
- **Rationale**: confirmado na Fase 0 (8 × stage-passed + completed = 9). A documentação diz que a
  propriedade só é definida com o leitor reservado (antes vale -1).

## R5. Liberação do leitor e encerramento inesperado

- **Decision**: toda operação segue `Claim → ação → Stop → Release` num bloco que garante `Stop` e
  `Release` em qualquer término (sucesso, erro, cancelamento, tempo esgotado). `close()` do serviço
  cancela a operação ativa. `enroll-disconnected`/`verify-disconnected` terminam sem chamar mais
  nada no dispositivo (orientação do fprintd).
- **Rationale**: se o processo morrer, o fprintd libera sozinho: ele observa o nome do cliente no
  barramento (`g_bus_watch_name`) e solta o leitor quando o cliente some.
- **Alternatives considered**: nenhuma; é exigência da constituição (Princípio II).

## R6. Usuário alvo

- **Decision**: passar string vazia `""` como usuário em `Claim` e `ListEnrolledFingers`.
- **Rationale**: a documentação recomenda `""` ("o usuário do cliente"); passar o nome explícito
  aciona a checagem `setusername` sem necessidade.

## R7. Tempo-limite por inatividade

- **Decision**: o núcleo aplica um tempo-limite de inatividade configurável (padrão **60 s** sem
  nenhum evento do leitor) em cadastro e teste; ao expirar, cancela, libera e emite `TIMEOUT`.
  `0` desativa. O tempo começa a contar só depois que a autorização foi concedida (após
  `EnrollStart`/`VerifyStart` retornarem).
- **Rationale**: o fprintd não tem tempo-limite para cadastro/teste (apenas encerra o daemon
  ocioso quando não há clientes). Sem isso, um leitor ficaria reservado indefinidamente.

## R8. Serviço ausente e leitor ausente

- **Decision**: `GetDefaultDevice` com ativação automática. Erros `org.freedesktop.DBus.Error.ServiceUnknown`,
  `NameHasNoOwner` ou `SpawnFailed` → `SERVICE_MISSING`; `net.reactivated.Fprint.Error.NoSuchDevice`
  → `NO_READER`. `ListEnrolledFingers` com `NoEnrolledPrints` → lista vazia.
- **Rationale**: o fprintd é ativado por D-Bus; quando não está instalado, o barramento responde
  `ServiceUnknown` imediatamente.

## R9. Modelo assíncrono

- **Decision**: núcleo baseado no laço de eventos do GLib, com chamadas `Gio.DBusProxy.call()`
  assíncronas e **callbacks Python simples** (sem sinais GObject, sem asyncio).
- **Rationale**: GTK roda sobre o GLib; Qt no Linux também usa o dispatcher do GLib, então o
  mesmo núcleo serve a futura interface KDE. Callbacks simples mantêm o núcleo livre de
  dependências de interface (Princípio I) e fáceis de testar com um `GLib.MainContext` iterado.
- **Alternatives considered**: integração asyncio do PyGObject 3.50 — rejeitada por ora: exige
  política de loop específica, plugin de teste extra e ainda é nova.

## R10. Camada de backend e leitor simulado

- **Decision**: duas camadas.
  1. **Backend** (`Backend`): espelho fino das operações do fprintd (claim, release, list,
     enroll start/stop, verify start/stop, delete) com erros já classificados. Implementações:
     `FprintBackend` (D-Bus, em `fprint.py`) e `FakeBackend` (roteirizado, em `fake.py`).
  2. **Serviço** (`ReaderService`): toda a lógica (uma operação por vez, contagem de toques,
     tempo-limite, garantias de liberação, mapeamento para mensagens). É o mesmo código com
     qualquer backend.
- **Rationale**: o simulado entra na camada mais baixa possível, então os testes exercitam a
  lógica real (SC-002, SC-003). O `FprintBackend` é testado à parte contra um fprintd falso
  exportado num barramento privado (`Gio.TestDBus`) usando o XML oficial da interface.
- **Alternatives considered**: `python-dbusmock` — rejeitado para não adicionar dependência; o
  Gio já permite exportar objetos num barramento de teste.

## R11. Traduções no núcleo

- **Decision**: msgids em inglês; domínio gettext `fingerprints`; strings marcadas com `N_()` em
  tabelas e traduzidas na hora da consulta (`message_for()`), nunca na importação. `pt_BR.po` em
  `po/`. Teste automático compila o `.po` com `msgfmt` e confere que toda mensagem do núcleo tem
  tradução não vazia e não "fuzzy".
- **Rationale**: padrão GNOME/Weblate; tradução tardia permite trocar idioma em testes e respeita
  o idioma escolhido pelo app.

## R12. Ferramentas de desenvolvimento

- **Decision**: `pytest` (Debian: `python3-pytest`) e `ruff` (Debian: `ruff`), configurados em
  `pyproject.toml` (somente configuração de ferramentas, sem empacotamento Python). Meson fica
  para a Fase 3.
- **Rationale**: sem build nesta fase não há o que o Meson empacotar; manter o mínimo (Princípio
  VII). Testes importam o pacote `fingerprints` a partir de `src/` via `tests/conftest.py`.

## R13. Importação do pacote

- **Decision**: `src/` é o pacote Python `fingerprints` (como no modelo de app Python do GNOME
  Builder, em que o Meson instala `src/` em `pkgdatadir/fingerprints`). Subpacotes:
  `fingerprints.core` e, na Fase 2, `fingerprints.gnome`. Dentro do pacote, só imports relativos.
  Testes e a ferramenta de diagnóstico registram `src/` como `fingerprints` ao iniciar.
- **Rationale**: mantém o layout `src/core`, `src/gnome` exigido pela constituição e evita nomes
  genéricos como `import core`.
