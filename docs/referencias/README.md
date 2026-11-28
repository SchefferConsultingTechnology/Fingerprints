# Referências visuais

| Arquivo | Origem | Uso |
|---|---|---|
| `maos-palmas-modelo.png` | Gerada pelo ChatGPT (OpenAI) a pedido do autor do projeto, 2026-11-27 | Modelo de pose e proporção para o desenho das mãos (vista das palmas, polegares para fora: mão esquerda à esquerda, direita à direita). **Não é usada no app.** |

## Decisões e ideias para o desenho das mãos (Fase 2)

- O app usa um **desenho vetorial próprio (SVG)**, plano, no estilo dos ícones GNOME, que se
  adapta a tema claro/escuro e à cor de destaque. A foto é só referência.
- Vista das **palmas** (o lado que encosta no leitor).
- Cada dedo é uma peça separada no SVG, para que o estado de cada um seja combinado em tempo real
  (são 1024 combinações possíveis de dedos cadastrados).
- Ideia do autor: o dedo **dobra** após o cadastro. Problema: o dedo dobrado deixa de ser
  clicável para recadastrar, testar ou apagar, e pode parecer "desativado".
- **Decidido (spec 002, FR-005):** o dedo continua esticado e **a ponta ganha a digital**, que se desenha a
  cada toque durante o cadastro e fica na cor de destaque com ✓ ao concluir. Clique em dedo vazio
  → cadastrar; clique em dedo cadastrado → menu Testar · Cadastrar de novo · Apagar. O gesto de
  dobrar pode virar uma animação curta de confirmação (respeitando "reduzir movimento").
- Alternativa acessível obrigatória: lista dos 10 dedos ao lado da mão.
