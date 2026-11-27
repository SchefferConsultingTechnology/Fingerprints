# Feature Specification: Comunicação com o leitor de digitais (Fase 1)

**Feature Branch**: `001-fprintd-reader-core`

**Created**: 2026-11-27

**Status**: Draft

**Input**: User description: "Fase 1: comunicação com o leitor — detectar leitor, listar, cadastrar, verificar e apagar digitais via fprintd, com leitor simulado e tratamento de senha cancelada, leitor ocupado e leitor ausente"

## Contexto

Esta fase entrega o **núcleo** do Fingerprints: a parte que conversa com o serviço de digitais do
sistema (fprintd) e traduz cada resposta em estados e mensagens claras. Ainda não há telas. Os
"usuários" diretos desta fase são:

- **Quem desenvolve a interface** (Fase 2), que vai pedir ações ao núcleo e mostrar os resultados.
- **Quem testa o projeto**, com ou sem leitor físico à mão.
- **A pessoa que usa o app**, indiretamente: toda mensagem que ela verá nasce aqui.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Saber se há leitor e quais dedos já estão cadastrados (Priority: P1)

Ao abrir, o app precisa saber se existe um leitor utilizável, como ele se chama, se é de encostar
ou de deslizar, quantos toques um cadastro exige e quais dedos da pessoa já estão cadastrados.
Quando não há leitor (ou o serviço de digitais não está instalado ou não responde), o núcleo
informa o motivo de forma que a interface possa explicar o que fazer.

**Why this priority**: é a base de todas as outras ações e a primeira coisa que a tela inicial
mostra. Sozinha, já permite um app "somente leitura" útil.

**Independent Test**: com o leitor simulado configurado com 0, 1 ou vários dedos, e também sem
leitor, consultar o estado e conferir nome, tipo, número de toques, lista de dedos e motivo de
ausência. No leitor real (Synaptics, 9 toques, encostar), conferir os mesmos dados.

**Acceptance Scenarios**:

1. **Given** um leitor conectado e o dedo indicador direito cadastrado, **When** o estado é
   consultado, **Then** o núcleo retorna o nome do leitor, tipo "encostar", 9 toques e a lista
   contendo apenas o indicador direito.
2. **Given** um leitor sem nenhum dedo cadastrado, **When** a lista é consultada, **Then** o
   núcleo retorna uma lista vazia, não um erro.
3. **Given** nenhum leitor conectado, **When** o estado é consultado, **Then** o núcleo informa
   "nenhum leitor encontrado" com uma mensagem que orienta a conferir a conexão e a lista de
   leitores compatíveis.
4. **Given** o serviço de digitais não instalado ou fora do ar, **When** o estado é consultado,
   **Then** o núcleo informa esse motivo específico, com orientação de como instalá-lo.

---

### User Story 2 - Desenvolver e testar sem o leitor físico (Priority: P1)

Quem desenvolve ou testa precisa exercitar todos os fluxos (sucesso e erro) sem um sensor à mão.
O leitor simulado se comporta como um leitor real: tem nome, tipo, número de toques, dedos
cadastrados e pode ser programado para produzir qualquer resposta documentada (toque aceito,
dedo fora do centro, leitor ocupado, senha cancelada, desconexão etc.).

**Why this priority**: a constituição exige testes do núcleo sem hardware (Princípio V), e as
outras histórias só podem ser testadas de forma automática e repetível com ele.

**Independent Test**: rodar a suíte de testes automatizados numa máquina sem leitor e sem o
serviço de digitais; todos os cenários deste documento devem ser executados e passar.

**Acceptance Scenarios**:

1. **Given** uma máquina sem leitor, **When** a suíte de testes é executada, **Then** todos os
   cenários de sucesso e erro das histórias 1, 3, 4 e 5 são cobertos e passam.
2. **Given** o leitor simulado programado com uma sequência de respostas, **When** um cadastro
   é iniciado, **Then** o núcleo produz exatamente os mesmos estados e mensagens que produziria
   com um leitor real recebendo essas respostas.
3. **Given** um desenvolvedor que quer ver o fluxo sem sensor, **When** ele escolhe usar o leitor
   simulado (por uma opção de desenvolvimento), **Then** o núcleo usa o simulado no lugar do real
   sem nenhuma mudança no código que o chama.

---

### User Story 3 - Cadastrar uma digital com progresso e orientação (Priority: P2)

A pessoa escolhe um dedo e encosta (ou desliza) várias vezes. A cada toque, o núcleo informa o
progresso ("3 de 9") e uma orientação do que fazer a seguir. No fim, informa sucesso ou o motivo
da falha, sempre com uma instrução prática. Se o sistema pedir senha e a pessoa cancelar, o núcleo
informa isso claramente e permite tentar de novo.

**Why this priority**: é a função principal do app, mas depende da história 1 para saber o
leitor e os dedos.

**Independent Test**: com o leitor simulado (9 toques), simular 8 toques aceitos, 1 toque fora do
centro e a conclusão; conferir a sequência de progresso e mensagens. No leitor real, cadastrar
um dedo e conferir que ele aparece na lista.

**Acceptance Scenarios**:

1. **Given** um leitor de 9 toques, **When** a pessoa faz 9 toques bons, **Then** o núcleo
   reporta progresso 1 de 9 … 9 de 9 e termina com "Pronto! Sua digital foi cadastrada.", e o
   dedo passa a constar na lista.
2. **Given** um cadastro em andamento, **When** o leitor responde "dedo fora do centro",
   **Then** o progresso não avança e a mensagem é "Centralize o dedo no leitor."
3. **Given** que o sistema pede autorização para cadastrar, **When** a pessoa cancela a janela
   de senha, **Then** o núcleo informa "autorização não concedida" com mensagem que permite tentar
   de novo, e o leitor fica livre.
4. **Given** um cadastro em andamento, **When** a pessoa desiste, **Then** o cadastro é
   interrompido, nada é gravado e o leitor fica livre.
5. **Given** um dedo já cadastrado, **When** se pede para cadastrá-lo de novo, **Then** o núcleo
   avisa antes de começar que a digital atual será substituída, e só prossegue com confirmação
   explícita de quem chama.

---

### User Story 4 - Testar uma digital cadastrada (Priority: P3)

Depois do cadastro, ou a qualquer momento, a pessoa encosta o dedo para confirmar que a digital
funciona. O núcleo informa se reconheceu, se não reconheceu ou se precisa de um novo toque.

**Why this priority**: é um diferencial do app (o diálogo do GNOME não oferece), mas depende de
haver digital cadastrada.

**Independent Test**: com o leitor simulado, simular "ler de novo" seguido de "reconhecido" e,
em outro caso, "não reconhecido". No leitor real, testar o indicador direito.

**Acceptance Scenarios**:

1. **Given** um dedo cadastrado, **When** a pessoa encosta esse dedo, **Then** o núcleo informa
   "reconhecido".
2. **Given** um teste em andamento, **When** o leitor pede nova leitura, **Then** o núcleo
   orienta a encostar de novo e continua aguardando, sem tratar como falha.
3. **Given** um dedo cadastrado, **When** a pessoa encosta outro dedo, **Then** o núcleo informa
   "não reconhecido" com orientação para tentar de novo.
4. **Given** nenhum dedo cadastrado, **When** se pede um teste, **Then** o núcleo informa que não
   há digital para testar, sem acionar o leitor.

---

### User Story 5 - Apagar digitais (Priority: P3)

A pessoa apaga um dedo específico ou todas as suas digitais. O núcleo executa a ação e confirma
o resultado; se o sistema pedir senha e a pessoa cancelar, nada é apagado e isso é informado.

**Why this priority**: necessário para gerenciar, mas menos frequente que cadastrar e testar.

**Independent Test**: com o leitor simulado com 3 dedos, apagar um e conferir que restam 2;
apagar todos e conferir lista vazia; simular cancelamento da senha e conferir que nada mudou.

**Acceptance Scenarios**:

1. **Given** três dedos cadastrados, **When** um deles é apagado, **Then** a lista passa a ter
   os outros dois.
2. **Given** dedos cadastrados, **When** se apagam todos, **Then** a lista fica vazia.
3. **Given** um pedido de apagar, **When** a pessoa cancela a janela de senha, **Then** nenhuma
   digital é apagada e o núcleo informa "autorização não concedida".
4. **Given** um dedo que não está cadastrado, **When** se pede para apagá-lo, **Then** o núcleo
   informa que não há o que apagar, sem erro técnico.

---

### Edge Cases

- **Leitor ocupado**: outro programa (Configurações do GNOME, tela de bloqueio, outra janela do
  próprio app) está usando o leitor → o núcleo informa "leitor em uso" com orientação para fechar
  o outro programa e tentar de novo.
- **Leitor desconectado no meio do cadastro ou do teste** → a operação termina, o núcleo informa
  a desconexão e volta a um estado consistente; nada pela metade fica gravado.
- **Leitor sem espaço** → mensagem orientando a apagar uma digital antes.
- **Digital duplicada** (o leitor reconhece o dedo como já cadastrado em outra posição) →
  mensagem "Esse dedo já está cadastrado."
- **Autorização negada pelo sistema** (a conta não tem permissão) → o serviço de digitais não
  diferencia isso de uma senha cancelada; o núcleo usa um único resultado, "autorização não
  concedida", cuja mensagem cobre os dois casos: tentar de novo digitando a senha e, se o sistema
  não pedir senha, procurar um administrador (ver `research.md`, R1).
- **Substituir um dedo e desistir no meio**: a digital antiga é apagada antes do novo cadastro
  começar; se a pessoa desistir, o dedo fica sem digital. A confirmação de substituição deve
  avisar isso.
- **Inatividade**: a pessoa não encosta o dedo por muito tempo, ou o leitor expira a operação →
  o núcleo informa e libera o leitor.
- **Encerramento inesperado** de quem chama (janela fechada, erro) durante uma operação → o
  leitor é liberado e o cadastro em andamento é descartado.
- **Resposta desconhecida do leitor** → mensagem genérica útil ("Algo deu errado. Vamos tentar de
  novo."), nunca o código técnico; o código vai só para o registro de diagnóstico.
- **Vários leitores** → usa o leitor padrão do sistema.
- **Contagem de toques**: o último toque bom é sinalizado como "cadastro concluído", não como
  "toque aceito"; o progresso deve contar esse toque (8 aceitos + conclusão = 9 de 9).
- **Leitor que não informa o número de toques** → progresso sem total ("3 toques"), sem quebrar.
- **Duas operações ao mesmo tempo** (ex.: testar durante um cadastro) → recusada com estado
  "operação em andamento".

## Requirements *(mandatory)*

### Functional Requirements

**Detecção e consulta**

- **FR-001**: O núcleo DEVE detectar se o serviço de digitais do sistema está disponível e
  distinguir três situações: serviço ausente, serviço presente sem leitor, leitor disponível.
- **FR-002**: O núcleo DEVE informar, para o leitor padrão: nome, tipo (encostar ou deslizar) e
  número de toques exigidos no cadastro.
- **FR-003**: O núcleo DEVE listar os dedos cadastrados do usuário atual, retornando lista vazia
  (não erro) quando não houver nenhum.
- **FR-004**: O núcleo DEVE representar os 10 dedos com identificadores estáveis e rótulos
  traduzidos (ex.: "Indicador direito" / "Right index finger").

**Cadastro**

- **FR-005**: O núcleo DEVE permitir iniciar o cadastro de um dedo escolhido e reportar, a cada
  resposta do leitor, um evento com: progresso atual, total (quando conhecido), resultado
  classificado e mensagem orientadora.
- **FR-006**: O núcleo DEVE contar o toque final de conclusão no progresso, de modo que um
  cadastro de N toques termine em "N de N".
- **FR-007**: O núcleo DEVE permitir cancelar um cadastro em andamento a qualquer momento.
- **FR-008**: O núcleo DEVE informar, antes de iniciar, quando o dedo escolhido já está
  cadastrado e exigir confirmação explícita para substituí-lo.

**Teste (verificação)**

- **FR-009**: O núcleo DEVE permitir testar um dedo específico ou "qualquer dedo cadastrado" e
  reportar: reconhecido, não reconhecido ou nova leitura necessária.
- **FR-010**: O núcleo DEVE continuar aguardando após "nova leitura necessária" até um resultado
  final, cancelamento ou erro.
- **FR-011**: O núcleo DEVE recusar o teste quando não houver digital cadastrada, sem acionar o
  leitor.

**Exclusão**

- **FR-012**: O núcleo DEVE permitir apagar um dedo específico e apagar todas as digitais do
  usuário atual, confirmando o resultado com a lista atualizada.

**Erros, permissões e recursos**

- **FR-013**: O núcleo DEVE mapear cada resposta documentada do leitor (lista em
  `docs/`, seção "Respostas do cadastro e mensagens sugeridas", e as respostas de verificação)
  para um resultado classificado e uma mensagem que diz o que fazer.
- **FR-014**: O núcleo DEVE distinguir e informar: autorização não concedida (senha cancelada ou
  permissão negada, que o sistema não diferencia), leitor ocupado, leitor ausente, leitor desconectado, serviço ausente, operação em andamento e
  erro desconhecido.
- **FR-015**: O núcleo NUNCA DEVE pedir, receber ou guardar senhas; a autorização é sempre
  solicitada pelo próprio sistema.
- **FR-016**: O núcleo DEVE liberar o leitor ao fim de toda operação: sucesso, falha,
  cancelamento, desconexão ou encerramento de quem chama.
- **FR-017**: O núcleo DEVE permitir apenas uma operação de leitor por vez e recusar a segunda
  com o estado "operação em andamento".
- **FR-018**: Todas as operações que dependem do leitor ou de autorização DEVEM ser não
  bloqueantes para quem chama, entregando resultados por eventos, para que uma interface nunca
  congele.

**Idiomas**

- **FR-019**: Toda mensagem produzida pelo núcleo DEVE estar disponível em português do Brasil e
  em inglês, e nenhuma mensagem para o usuário pode conter códigos técnicos.
- **FR-020**: Códigos técnicos originais DEVEM ser preservados apenas para registro de
  diagnóstico.

**Leitor simulado e diagnóstico**

- **FR-021**: DEVE existir um leitor simulado com o mesmo contrato do leitor real, configurável
  quanto a nome, tipo, número de toques, dedos cadastrados e sequência de respostas (incluindo
  todos os erros de FR-014).
- **FR-022**: DEVE ser possível escolher o leitor simulado por uma opção de desenvolvimento, sem
  alterar o código de quem usa o núcleo.
- **FR-023**: DEVE existir uma ferramenta de diagnóstico, só para desenvolvimento, que exercita
  o núcleo no leitor real pelo terminal (mostrar estado, cadastrar, testar, apagar), usando as
  mesmas mensagens que o app mostrará.

### Key Entities

- **Leitor**: nome, tipo (encostar/deslizar), número de toques do cadastro, disponibilidade.
- **Dedo**: um dos 10 dedos; identificador estável, mão, rótulo traduzido, se está cadastrado.
- **Operação**: cadastro, teste ou exclusão; tem estado (aguardando autorização, em andamento,
  concluída, cancelada, falhou) e pertence a um único leitor por vez.
- **Evento de progresso**: emitido durante cadastro/teste; contém progresso, total, resultado
  classificado, mensagem orientadora, se é final e o código técnico original (só diagnóstico).
- **Resultado classificado**: categoria independente do idioma (ex.: toque aceito, centralizar,
  ler de novo, concluído, reconhecido, não reconhecido, autorização não concedida, leitor ocupado…).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% das respostas documentadas do leitor (cadastro e teste) e das situações de
  FR-014 têm mensagem orientadora em português e em inglês, verificado automaticamente.
- **SC-002**: A suíte de testes do núcleo roda numa máquina sem leitor e sem o serviço de
  digitais, cobre todos os cenários de aceitação e casos-limite deste documento e termina em
  menos de 30 segundos.
- **SC-003**: Em 100% dos cenários de término testados (sucesso, falha, cancelamento,
  desconexão, encerramento de quem chama), o leitor fica livre para a próxima operação.
- **SC-004**: No leitor de referência (Synaptics 06cb:00f0), pela ferramenta de diagnóstico, é
  possível consultar o estado, cadastrar um dedo vendo "1 de 9" até "9 de 9", testá-lo com
  sucesso e apagá-lo, sem usar os comandos do terminal do fprintd.
- **SC-005**: A ausência de leitor ou do serviço de digitais é informada em menos de 2 segundos
  após a consulta.
- **SC-006**: Cancelar a janela de senha nunca grava nem apaga uma digital,
  e a operação pode ser repetida imediatamente com sucesso.

## Assumptions

- Escopo restrito ao **usuário atual**; gerenciar digitais de outro usuário (administrador) fica
  para versões futuras.
- Usa-se o **leitor padrão** do sistema; escolher entre vários leitores fica fora do escopo.
- Ativar o login por digital (PAM) não faz parte desta fase; verificar o status do login também
  fica para a fase da interface, quando a tela de status for especificada.
- Não há telas nesta fase; a "interface" desta fase é o contrato do núcleo e a ferramenta de
  diagnóstico de desenvolvimento, que não será distribuída aos usuários finais.
- As mensagens seguem a tabela sugerida no documento de orientação em `docs/`; o texto final em
  inglês será redigido nesta fase.
- Comportamento de permissões de referência: cadastrar/apagar pede a senha do próprio usuário
  (guardada por alguns minutos) e testar não pede senha (ver `docs/fase-0-ambiente.md`); o núcleo
  não presume essa política e trata qualquer resposta de autorização.
- A substituição de um dedo já cadastrado só acontece com confirmação (FR-008); o serviço recusa
  recadastrar sem apagar antes, então substituir = apagar e cadastrar (ver `research.md`, R3).
- Ambiente de referência: Debian 13, fprintd 1.94.5, leitor Synaptics de encostar com 9 toques.
