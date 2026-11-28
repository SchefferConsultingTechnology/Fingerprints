# Research: Interface GNOME do MVP (Fase 2)

Ambiente verificado em 2026-11-27 (Debian 13): GTK 4.18.6, libadwaita 1.7, blueprint-compiler
0.16, PyGObject 3.50, Meson 1.7. Disponíveis: `Adw.NavigationView`, `ToolbarView`,
`StatusPage`, `Breakpoint`, `AlertDialog`, `Spinner`, `ToggleGroup`, `TimedAnimation`,
`StyleManager.get_accent_color_rgba()`, `Gsk.Path.parse()`/`in_fill()`,
`Gtk.Accessible.announce()`.

## R1. Como desenhar as mãos

- **Decision**: ilustração autoral em **SVG** (`data/hands/hands.svg`), editável no Inkscape,
  com um `<path>` por peça e ids padronizados (ver [contracts/hand-art.md](contracts/hand-art.md)).
  O app **não** renderiza o SVG como imagem: lê os atributos `d` dos paths e desenha cada peça com
  `Gsk.Path` + `GtkSnapshot`, usando as cores do tema.
- **Rationale**: (a) cores vêm do tema (claro/escuro, cor de destaque) em tempo real — FR-007;
  (b) nitidez em qualquer escala/HiDPI; (c) o estado de cada dedo é combinado em tempo real
  (1024 combinações) sem imagens prontas; (d) `Gsk.Path.in_fill()` dá a área clicável exata de
  cada dedo; (e) quem desenha edita só o SVG.
- **Alternatives considered**: PNG/SVG renderizado por librsvg com recoloração por CSS — só
  recolore ícones simbólicos de uma cor e não separa estados por dedo; 10–20 imagens prontas —
  não cobre as combinações (avaliado com o autor).

## R2. Um widget por dedo (acessibilidade)

- **Decision**: `HandsView` (widget pai) desenha as palmas e posiciona **dez `FingerButton`**,
  widgets próprios com papel acessível `BUTTON`, focáveis, rótulo acessível
  ("Indicador direito, cadastrado") e área de clique definida pelo path do dedo
  (`do_contains`).
- **Rationale**: foco por teclado, ativação por Enter/Espaço e leitor de tela funcionam como em
  qualquer botão GTK, sem implementar acessibilidade de um canvas único (difícil em Python).
- **Alternatives considered**: um único widget desenhando tudo + objetos acessíveis virtuais —
  não suportado de forma prática em PyGObject.

## R3. Digital na ponta do dedo e progresso

- **Decision**: a digital é um conjunto de **sulcos** (paths) dentro da ponta de cada dedo
  (recortados pelo path `…-tip`). Com progresso `k/M`, desenham-se os primeiros
  `ceil(k / M × nº de sulcos)` sulcos; o toque aceito dispara um pulso curto
  (`Adw.TimedAnimation`, ~250 ms) na ponta. Dedo cadastrado: todos os sulcos na cor de destaque
  + badge ✓ (forma, não só cor — FR-005).
- **Rationale**: liga a tela de cadastro ao desenho das mãos (decisão A do autor) e cumpre "a
  digital desenhada se preenchendo a cada toque" do documento de orientação.
- **Reduzir movimento**: animações do libadwaita já respeitam `gtk-enable-animations`; com ela
  desligada, o pulso vira troca de estado instantânea.

## R4. Estrutura de telas

- **Decision**: `Adw.ApplicationWindow` → `Adw.NavigationView`:
  1. **Página principal**: `Adw.ToolbarView` com `Gtk.Stack` de estados — carregando
     (`Adw.Spinner`), sem serviço / sem leitor / erro (`Adw.StatusPage` com ação), e **mãos**.
  2. **Página de cadastro** (empurrada): mão do dedo escolhido em destaque, "N de M",
     instrução, botão Cancelar; resultado no mesmo lugar com ações.
  3. **Página de teste** (empurrada): instrução e resultado.
  Ações de dedo cadastrado: `Gtk.Popover` ancorado no dedo (Testar · Cadastrar de novo ·
  Apagar). Confirmações: `Adw.AlertDialog`. Avisos curtos: `Adw.Toast`.
- **Rationale**: padrão HIG ("um passo por tela"); navegação com voltar nativo; diálogos e
  toasts padrão.

## R5. Janela estreita

- **Decision**: `Adw.Breakpoint` em `max-width: 560sp`: as duas mãos passam de lado a lado para
  uma embaixo da outra; a página de cadastro mostra só a mão do dedo escolhido. Largura mínima
  360 px.
- **Rationale**: mantém dedos com alvo de clique confortável (≥ 32 px) em telas pequenas.

## R6. Lista alternativa (FR-008)

- **Decision**: `Adw.ToggleGroup` "Mãos | Lista" no cabeçalho da página principal. A lista é um
  `Adw.PreferencesGroup` com 10 `Adw.ActionRow` (rótulo, estado, mesmas ações).
- **Rationale**: equivalente completo ao desenho; útil também para leitor de tela e para quem
  prefere texto.

## R7. Lógica de fluxo fora do GTK

- **Decision**: novo módulo **`src/core/flows.py`** com `EnrollFlow` e `VerifyFlow`: recebem os
  `ProgressEvent` do núcleo e produzem um `FlowView` imutável (fase, progresso, instrução, tom,
  ações disponíveis). Os widgets só desenham o `FlowView`. Também **`src/core/handart.py`**:
  lê o SVG e devolve a geometria por dedo (sem GTK; `xml.etree`).
- **Rationale**: testável com pytest sem tela (Princípio V) e reaproveitável na futura interface
  KDE (Princípio I). Não altera o comportamento do núcleo existente (spec, Assumptions).

## R8. Build e execução: Meson mínimo agora

- **Decision**: introduzir **Meson** nesta fase, só o necessário para rodar a partir do código:
  compilar Blueprint → `.ui`, gerar o `GResource` (telas + `hands.svg` + CSS), compilar
  traduções e gerar o lançador `fingerprints`. Rodar com
  `meson setup _build && meson compile -C _build && meson devenv -C _build fingerprints`.
  `.desktop`, metainfo, ícone final e manifesto Flatpak continuam na Fase 3.
- **Rationale**: Blueprint e GResource exigem uma etapa de build; Meson já é a escolha da
  constituição e do modelo de app Python do GNOME. Um script próprio seria jogado fora na Fase 3.
- **Alternatives considered**: compilar Blueprint em tempo de execução — não suportado; script
  ad-hoc — duplicaria o Meson.

## R9. Traduções na interface

- **Decision**: strings do Blueprint com `_("…")` (domínio `fingerprints`), strings Python da
  interface com `fingerprints.core.i18n._`. No início, `main.py` chama
  `locale.bindtextdomain`/`textdomain` (para o GtkBuilder) e `i18n.setup(localedir)` (para o
  Python). `po/POTFILES` ganha os `.blp` e os `.py` da interface. Teste de traduções da Fase 1
  passa a cobrir tudo.

## R10. Fechar a janela no meio de uma operação (FR-021, SC-006)

- **Decision**: no `close-request`, se houver operação ativa: esconder a janela, chamar
  `service.close()`, manter o app vivo com `Gio.Application.hold()` até o evento final (leitor
  liberado) e então `release()`/sair. Limite de segurança de 5 s.
- **Rationale**: o núcleo libera o leitor de forma assíncrona; sair antes deixaria a liberação a
  cargo do fprintd (que também libera, mas mais tarde).

## R11. Testes da interface

- **Decision**: (1) pytest para `flows.py` e `handart.py` (sem tela); (2) teste de fumaça
  opcional que monta a janela com o leitor simulado e percorre um cadastro, **pulado** quando não
  há display; (3) validação manual guiada (quickstart) no leitor real e com leitor de tela.
  `meson test` roda o pytest.
- **Rationale**: a constituição exige testes do núcleo; a lógica de tela fica testável por R7;
  testes de pixel não valem o custo nesta fase.

## R12. Arte do SVG

- **Decision**: o plano inclui criar uma primeira versão autoral do `hands.svg` (formas
  arredondadas e planas, proporções da referência em `docs/referencias/`), seguindo o contrato
  de ids. Pode ser refinada depois por um designer sem mudar código.
