# Contract: telas e navegação (GNOME)

Contrato de comportamento da interface. Tipos em [data-model.md](../data-model.md).

## Janela

- `Adw.ApplicationWindow`, tamanho padrão 720×640, mínimo 360×480.
- Título "Fingerprints"; subtítulo do cabeçalho = nome do leitor quando disponível.
- Breakpoint `max-width: 560sp`: mãos empilhadas; página de cadastro mostra só a mão do dedo.

## Página principal

| Estado | Conteúdo | Ações |
|---|---|---|
| `LOADING` | `Adw.Spinner` + "Procurando o leitor…" | — |
| `NO_SERVICE` | `Adw.StatusPage`, ícone de aviso, mensagem do núcleo; comando `sudo apt install fprintd libpam-fprintd` em campo copiável | Copiar comando · Procurar de novo |
| `NO_READER` | `Adw.StatusPage`, mensagem do núcleo + link para a lista de leitores compatíveis | Procurar de novo |
| `ERROR` | `Adw.StatusPage` com a mensagem | Procurar de novo |
| `HANDS` | Título "Escolha um dedo"; `HandsView` (ou lista, pelo `ToggleGroup` "Mãos/Lista"); legenda "Sem digital · Cadastrado"; botão de menu com "Apagar todas as digitais" (só se houver alguma) | clique no dedo |

Clique em dedo:
- `FREE` → empurra a página de cadastro (sem confirmação).
- `ENROLLED` → `Gtk.Popover` no dedo: **Testar** · **Cadastrar de novo** · **Apagar**.
  - Cadastrar de novo → `Adw.AlertDialog` "Cadastrar de novo o {dedo}?" / "A digital atual será
    apagada antes do novo cadastro." [Cancelar] [Cadastrar de novo] → cadastro com `replace=True`.
  - Apagar → `Adw.AlertDialog` "Apagar a digital do {dedo}?" [Cancelar] [Apagar (destrutivo)].
  - Apagar todas → `Adw.AlertDialog` "Apagar todas as digitais?" / lista dos dedos
    [Cancelar] [Apagar todas (destrutivo)].
  - Resultado de exclusão → `Adw.Toast` com a mensagem do núcleo; mãos atualizadas.

## Página de cadastro (`Adw.NavigationPage`, título "Cadastrar {dedo}")

| Fase (`FlowView.phase`) | Conteúdo | Botões |
|---|---|---|
| `PREPARING` | mão com o dedo em destaque; spinner; "O sistema pode pedir sua senha." | Cancelar |
| `READY` | "0 de M"; instrução do núcleo | Cancelar |
| `SCANNING` | "k de M" + barra de progresso; sulcos parciais na ponta; instrução com tom; pulso a cada toque aceito | Cancelar |
| `SUCCEEDED` | digital completa + ✓; "Pronto! Sua digital foi cadastrada." | **Testar agora** (sugerido) · Concluir |
| `FAILED` | ícone de aviso; mensagem do núcleo | conforme `FlowView.actions` |

- Voltar (seta do cabeçalho) ou fechar durante a operação = Cancelar.
- `CHOOSE_ANOTHER` / `BACK` / `DONE` → volta à página principal e atualiza as mãos.
- `TEST_NOW` → substitui pela página de teste do mesmo dedo.

## Página de teste (título "Testar {dedo}" ou "Testar digital")

| Fase | Conteúdo | Botões |
|---|---|---|
| `PREPARING`/`READY` | "Encoste no leitor o dedo que você quer testar." | Cancelar |
| `SCANNING` | instrução de nova leitura (tom de aviso) | Cancelar |
| `SUCCEEDED` | ✓ grande, "Digital reconhecida!" | Concluir · Testar de novo |
| `FAILED` | mensagem do núcleo | conforme ações |

## Acessibilidade

- Cada `FingerButton`: papel `BUTTON`, rótulo conforme `FingerVisual` (data-model), descrição
  "Ative para cadastrar" / "Ative para ver opções".
- Ordem de foco: mão esquerda (polegar → mínimo), depois direita (polegar → mínimo).
- Mudança de `FlowView` (instrução ou progresso) → `Gtk.Accessible.announce()` com
  "{k} de {M}. {instrução}", prioridade média; resultado final com prioridade alta.
- Atalhos: `Esc` = Cancelar/voltar; `Ctrl+Q` = sair; `Ctrl+L` alterna Mãos/Lista.

## Saída do app

- Fechar com operação ativa: janela some, operação é cancelada, app sai após o evento final
  (máx. 5 s) — research R10.
