# Feature Specification: Interface GNOME do MVP (Fase 2)

**Feature Branch**: `002-gnome-mvp-ui`

**Created**: 2026-11-27

**Status**: Draft

**Input**: User description: "Fase 2: interface GNOME do MVP — tela inicial com detecção do leitor, escolha do dedo no desenho das mãos com dedos cadastrados marcados, cadastro guiado com progresso e animação a cada toque, teste após o cadastro e gerenciar (apagar um ou todos), usando o núcleo da Fase 1"

## Contexto

A Fase 1 entregou o núcleo, que já sabe detectar o leitor e cadastrar, testar e apagar digitais
com mensagens orientadoras. Esta fase entrega o **app que a pessoa usa**: uma janela com visual
nativo do GNOME que resolve as queixas do diálogo atual (pouca orientação, progresso invisível,
mensagens genéricas em inglês, escolha de dedo pouco intuitiva e falta de teste).

O status do login por digital (PAM) fica numa spec separada (`003`), por envolver configuração
sensível do sistema.

Referência visual do desenho das mãos: `docs/referencias/` (vista das palmas, polegares para
fora, mão esquerda à esquerda).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ver o leitor e os dedos cadastrados ao abrir o app (Priority: P1)

Ao abrir o app, a pessoa vê se há um leitor pronto e, em seguida, o desenho das duas mãos com os
dedos que já têm digital destacados. Se não houver leitor ou o serviço de digitais não estiver
instalado, ela vê uma tela que explica o motivo e o que fazer.

**Why this priority**: é a primeira impressão e a base de todas as outras telas. Sozinha, já
responde "o meu leitor funciona? quais dedos já cadastrei?".

**Independent Test**: abrir o app com o leitor simulado nos cenários "sem dedos", "com dedos",
"sem leitor" e "sem serviço" e conferir cada tela; abrir no leitor real e conferir o indicador
direito destacado.

**Acceptance Scenarios**:

1. **Given** um leitor com o indicador direito cadastrado, **When** a pessoa abre o app,
   **Then** vê o nome do leitor e as duas mãos, com o indicador direito marcado como cadastrado
   e os outros nove como livres.
2. **Given** nenhum leitor conectado, **When** a pessoa abre o app, **Then** vê uma tela de
   "nenhum leitor encontrado" com orientação para conferir a conexão e a compatibilidade, e um
   botão para procurar de novo.
3. **Given** o serviço de digitais não instalado, **When** a pessoa abre o app, **Then** vê uma
   tela que explica como instalá-lo, com o comando pronto para copiar.
4. **Given** o leitor foi conectado depois de o app abrir, **When** a pessoa pede para procurar
   de novo, **Then** o app passa a mostrar as mãos sem precisar ser reiniciado.

---

### User Story 2 - Cadastrar um dedo com orientação passo a passo (Priority: P1)

A pessoa clica num dedo livre no desenho das mãos. O app avisa que o sistema pode pedir a senha,
e então pede para encostar (ou deslizar) o dedo. A cada toque, o progresso avança ("3 de 9"), a
digital daquele dedo vai sendo desenhada e há uma confirmação visual curta. Erros de leitura
geram instruções práticas, sem avançar o progresso. No fim, o app confirma o cadastro.

**Why this priority**: é a função principal do app e o maior ganho em relação ao diálogo atual.

**Independent Test**: com o leitor simulado (cenários normal, "instável", "deslizar",
"desconectar", "senha negada"), cadastrar um dedo e conferir cada estado da tela; no leitor real,
cadastrar o indicador esquerdo do começo ao fim.

**Acceptance Scenarios**:

1. **Given** a tela das mãos, **When** a pessoa clica num dedo livre, **Then** o app mostra o
   nome do dedo, avisa que o sistema pode pedir a senha e começa o cadastro.
2. **Given** a autorização concedida, **When** o leitor fica pronto, **Then** a tela pede
   "Encoste no leitor o dedo escolhido" (ou "deslize", conforme o leitor) e mostra "0 de 9".
3. **Given** um cadastro em andamento, **When** um toque é aceito, **Then** o progresso avança,
   a digital do dedo fica mais completa e há uma confirmação visual curta.
4. **Given** um cadastro em andamento, **When** o leitor pede para centralizar ou ler de novo,
   **Then** a instrução aparece em destaque e o progresso não muda.
5. **Given** o último toque aceito, **When** o cadastro termina, **Then** a tela confirma
   "Pronto! Sua digital foi cadastrada." e oferece testar a digital agora.
6. **Given** a janela de senha, **When** a pessoa cancela, **Then** o app explica que a ação não
   foi autorizada e oferece tentar de novo, sem nada gravado.
7. **Given** um cadastro em andamento, **When** a pessoa clica em Cancelar ou fecha a janela,
   **Then** o cadastro é interrompido, nada é gravado e o leitor fica livre.
8. **Given** a pessoa encosta um dedo já cadastrado no lugar do escolhido, **When** o leitor
   recusa por duplicidade, **Then** a tela explica que aquela digital já existe e pede o dedo
   escolhido.

---

### User Story 3 - Testar uma digital (Priority: P2)

Logo após o cadastro, ou a qualquer momento a partir de um dedo cadastrado, a pessoa testa a
digital: encosta o dedo e vê claramente se foi reconhecida.

**Why this priority**: é um diferencial do app; o diálogo atual não permite confirmar que a
digital funciona.

**Independent Test**: com o leitor simulado, testar com reconhecimento, sem reconhecimento e com
leituras repetidas; no leitor real, testar o dedo recém-cadastrado.

**Acceptance Scenarios**:

1. **Given** o cadastro concluído, **When** a pessoa escolhe testar agora, **Then** a tela pede
   para encostar o dedo e mostra "Digital reconhecida!" quando ele é reconhecido.
2. **Given** um teste em andamento, **When** outro dedo é encostado, **Then** a tela mostra que
   a digital não foi reconhecida e permite tentar de novo.
3. **Given** a tela das mãos, **When** a pessoa escolhe testar um dedo cadastrado, **Then** o
   mesmo fluxo de teste começa para aquele dedo.

---

### User Story 4 - Gerenciar digitais: cadastrar de novo e apagar (Priority: P2)

A partir de um dedo cadastrado, a pessoa pode cadastrá-lo de novo ou apagá-lo. Ela também pode
apagar todas as digitais. Toda exclusão pede confirmação, e o recadastro avisa que a digital atual
será apagada antes.

**Why this priority**: necessário para corrigir um cadastro ruim e para privacidade, mas menos
frequente que cadastrar e testar.

**Independent Test**: com o leitor simulado com três dedos, apagar um, recadastrar outro e apagar
todos, conferindo as confirmações e o desenho das mãos após cada ação.

**Acceptance Scenarios**:

1. **Given** um dedo cadastrado, **When** a pessoa o seleciona, **Then** vê as opções Testar,
   Cadastrar de novo e Apagar.
2. **Given** a opção Apagar, **When** a pessoa confirma, **Then** a digital é apagada e o dedo
   aparece como livre no desenho.
3. **Given** a opção Cadastrar de novo, **When** a pessoa confirma o aviso de que a digital
   atual será apagada antes, **Then** começa o cadastro guiado daquele dedo.
4. **Given** a opção Apagar todas, **When** a pessoa confirma, **Then** todas as digitais são
   apagadas e o desenho mostra os dez dedos livres.
5. **Given** qualquer exclusão, **When** a pessoa cancela a confirmação, **Then** nada muda.

---

### User Story 5 - Usar o app só com teclado ou leitor de tela (Priority: P3)

Uma pessoa que não usa mouse, ou que usa leitor de tela, consegue fazer tudo: escolher o dedo,
acompanhar o progresso, testar e apagar.

**Why this priority**: exigido pela constituição (Princípio IV) e pela candidatura futura ao
GNOME Circle; não bloqueia os fluxos principais para a maioria das pessoas.

**Independent Test**: percorrer US1–US4 só com teclado e com o leitor de tela ativo.

**Acceptance Scenarios**:

1. **Given** a tela das mãos, **When** a pessoa navega com Tab/setas, **Then** cada dedo é
   alcançável, tem nome falado ("Indicador direito, cadastrado") e pode ser ativado.
2. **Given** um cadastro em andamento, **When** o progresso muda, **Then** o leitor de tela
   anuncia o progresso e a instrução.
3. **Given** a preferência de reduzir movimento ativa, **When** um toque é aceito, **Then** a
   confirmação acontece sem animação.

---

### Edge Cases

- **Leitor em uso** por outro programa (ex.: Configurações do GNOME) → mensagem pedindo para
  fechar o outro programa, com botão para tentar de novo.
- **Leitor desconectado** durante o cadastro ou teste → tela volta a um estado seguro e explica;
  ao reconectar, "procurar de novo" restaura as mãos.
- **Tempo esgotado** (60 s sem toque) → mensagem e opção de recomeçar.
- **Leitor sem espaço** → mensagem orientando a apagar uma digital.
- **Fechar a janela no meio de uma operação** → a operação é cancelada e o leitor liberado antes
  de o app encerrar.
- **Janela estreita** (ex.: 360 px de largura) → as mãos e os controles continuam utilizáveis.
- **Tema escuro e cor de destaque** do sistema → desenho e estados continuam legíveis.
- **Leitor de deslizar** → todas as instruções falam em deslizar.
- **Cadastro de outro dedo enquanto algo está em andamento** → a seleção fica indisponível até a
  operação atual terminar.
- **Idioma do sistema** diferente de pt_BR e en → app em inglês.

## Requirements *(mandatory)*

### Functional Requirements

**Tela inicial**

- **FR-001**: O app DEVE mostrar, ao abrir, o estado do leitor: disponível (com nome), ausente ou
  serviço não instalado, cada um com mensagem orientadora.
- **FR-002**: Nos estados de ausência, o app DEVE oferecer "procurar de novo" sem reiniciar.
- **FR-003**: No estado de serviço ausente, o app DEVE mostrar o comando de instalação e permitir
  copiá-lo.

**Desenho das mãos**

- **FR-004**: O app DEVE mostrar as duas mãos vistas pela palma (mão esquerda à esquerda), com os
  dez dedos selecionáveis individualmente, e uma legenda sob cada mão ("Mão esquerda" /
  "Mão direita") em todos os layouts (lado a lado, empilhadas, uma só mão).
- **FR-005**: Cada dedo DEVE indicar visualmente se está livre ou cadastrado, de forma
  distinguível também sem depender só de cor. Todos os dedos ficam sempre esticados e
  clicáveis: o dedo livre tem a ponta lisa; o dedo cadastrado mostra a **digital desenhada na
  ponta**, na cor de destaque, com uma marca de confirmação (✓). Durante o cadastro, as linhas
  da digital aparecem na ponta do dedo escolhido a cada toque aceito (decisão do autor,
  2026-11-27; a ideia do dedo dobrado foi descartada porque o dedo deixaria de ser clicável).
- **FR-006**: Clicar num dedo livre DEVE iniciar o cadastro desse dedo; selecionar um dedo
  cadastrado DEVE oferecer Testar, Cadastrar de novo e Apagar.
- **FR-007**: O desenho DEVE acompanhar o tema claro/escuro e a cor de destaque do sistema.
- **FR-008**: DEVE existir uma alternativa em lista com os dez dedos e seus estados, equivalente
  ao desenho para teclado e leitor de tela.

**Cadastro guiado**

- **FR-009**: Antes de iniciar, o app DEVE avisar que o sistema pode pedir a senha.
- **FR-010**: O app DEVE pedir o toque somente quando o leitor estiver pronto, com instrução
  específica para leitor de encostar ou de deslizar.
- **FR-011**: O app DEVE mostrar o progresso como "N de M" e a digital do dedo escolhido sendo
  preenchida a cada toque aceito, com confirmação visual curta.
- **FR-012**: Toda resposta do leitor DEVE gerar a mensagem orientadora correspondente, em
  destaque, sem códigos técnicos.
- **FR-013**: O cadastro DEVE poder ser cancelado a qualquer momento por um botão visível.
- **FR-014**: Ao concluir, o app DEVE confirmar o sucesso e oferecer testar a digital na hora.
- **FR-015**: Em falha (autorização não concedida, leitor ocupado, desconectado, tempo esgotado,
  sem espaço, duplicada, erro), o app DEVE explicar e oferecer a ação seguinte (tentar de novo,
  escolher outro dedo ou voltar).

**Teste**

- **FR-016**: O app DEVE permitir testar um dedo cadastrado e mostrar claramente reconhecido ou
  não reconhecido, permitindo repetir.

**Gerenciar**

- **FR-017**: O app DEVE permitir apagar um dedo e apagar todos, sempre com confirmação que nomeia
  o que será apagado.
- **FR-018**: Cadastrar de novo um dedo DEVE avisar que a digital atual será apagada antes e só
  prosseguir com confirmação.
- **FR-019**: Após qualquer cadastro ou exclusão, o desenho das mãos DEVE refletir o novo estado
  sem ação extra da pessoa.

**Geral**

- **FR-020**: O app DEVE permitir só uma operação com o leitor por vez e indicar isso na tela.
- **FR-021**: Fechar a janela DEVE cancelar a operação em andamento e liberar o leitor.
- **FR-022**: Todas as telas e mensagens DEVEM estar em português do Brasil e em inglês,
  seguindo o idioma do sistema.
- **FR-023**: A janela nunca DEVE travar enquanto espera o leitor ou a senha.
- **FR-024**: O app DEVE funcionar em janelas estreitas (a partir de 360 px de largura) e
  respeitar a preferência de reduzir movimento.
- **FR-025**: O app DEVE poder ser aberto com o leitor simulado, para desenvolvimento e capturas
  de tela.

### Key Entities

- **Tela**: inicial/estado do leitor, mãos, cadastro, teste, confirmação; uma por vez.
- **Dedo na tela**: um dos dez dedos, com estado visual (livre, cadastrado, em cadastro, em teste).
- **Progresso do cadastro**: toques aceitos, total e instrução atual.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Uma pessoa que nunca usou o app cadastra um dedo, do clique no dedo até a
  confirmação, em menos de 1 minuto (sem contar a digitação da senha), sem ajuda externa.
- **SC-002**: Em 100% das respostas do leitor, a tela mostra uma instrução em português (ou
  inglês) que diz o que fazer, sem código técnico.
- **SC-003**: A pessoa identifica quais dedos estão cadastrados olhando o desenho, sem abrir
  outra tela, em 100% dos casos testados (inclusive com tema escuro).
- **SC-004**: Todos os fluxos (ver, cadastrar, testar, recadastrar, apagar, apagar todas) podem
  ser concluídos só com teclado.
- **SC-005**: A janela continua respondendo (botões e Cancelar funcionam) durante toda espera
  pelo leitor ou pela senha.
- **SC-006**: Fechar a janela no meio de um cadastro sempre deixa o leitor livre para outro
  programa usar em seguida.

## Assumptions

- Usa o núcleo da Fase 1 sem mudanças de comportamento; ajustes no núcleo, se surgirem, são
  pequenos e registrados no plano.
- Escopo: usuário atual e leitor padrão, como na Fase 1.
- Status e ativação do login por digital ficam na spec `003`.
- O desenho das mãos é uma ilustração vetorial própria, feita a partir da referência em
  `docs/referencias/`; a foto não entra no app.
- Depois do cadastro, testar é oferecido mas não obrigatório.
- Sugerir um segundo dedo, dicas de reconhecimento, sons e integração com o primeiro uso do
  sistema ficam para versões futuras.
- Empacotamento (Flatpak, ícone final, metainfo) fica para a Fase 3; nesta fase o app roda a
  partir do código.
