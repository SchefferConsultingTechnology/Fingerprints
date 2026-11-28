# Contract: arte das mãos (`data/hands/hands.svg`)

Arquivo SVG autoral, editável no Inkscape. O app lê só a geometria (atributo `d` dos `<path>`);
cores, contornos e efeitos do arquivo são ignorados — o tema decide as cores.

## Regras

- `viewBox` obrigatório; as duas mãos lado a lado, vista das **palmas**, polegares para fora
  (mão esquerda à esquerda). Referência: `docs/referencias/maos-palmas-modelo.png`.
- Só `<path>` (e `<circle>` para os selos) com `d` em coordenadas absolutas do `viewBox` (sem `transform`; no Inkscape:
  "Path → Object to Path" e aplicar transformações antes de salvar).
- Formas planas e arredondadas, sem sombras ou gradientes significativos.

## Ids obrigatórios

`{dedo}` = id do fprintd (`left-thumb`, …, `right-little-finger`).

| Id | Quantidade | Uso |
|---|---|---|
| `palm-left`, `palm-right` | 2 | palmas (fundo, não clicáveis) |
| `{dedo}` | 10 | contorno do dedo inteiro; também a área de clique |
| `{dedo}-tip` | 10 | ponta do dedo; recorte para os sulcos |
| `{dedo}-ridge-1` … `{dedo}-ridge-N` | N ≥ 4 por dedo | sulcos da digital, do centro (1) para fora (N), contidos na ponta |
| `{dedo}-badge` | 10 | `<circle>` pequeno (`cx`, `cy`, `r`); o centro é a posição do ✓ |

## Validação

`fingerprints.core.handart.load_hand_art(path)` levanta `ValueError` listando ids ausentes ou
paths com `transform`. Um teste automático carrega o `hands.svg` do repositório.

Grupos `<g>` são permitidos para organizar (ex.: `{dedo}-group`), desde que sem `transform`.
Primeira versão gerada por `tools/gen-hands-svg.py`.
