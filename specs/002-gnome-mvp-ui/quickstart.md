# Quickstart: validar a Fase 2

## Pré-requisitos

Ambiente da Fase 0/1 (já instalado: GTK4, libadwaita, blueprint-compiler, meson, ninja, gettext,
pytest, ruff).

## 1. Build e testes automáticos

```sh
meson setup _build            # uma vez
meson compile -C _build
meson test -C _build          # roda o pytest (núcleo + flows + handart + fumaça da janela)
ruff check . && ruff format --check .
```

Esperado: tudo verde. Os testes de fumaça da janela são opcionais (não abrem janelas na área de
trabalho); para rodá-los num display sem tela:

```sh
gtk4-broadwayd :9 &
GDK_BACKEND=broadway BROADWAY_DISPLAY=:9 FINGERPRINTS_UI_TESTS=1 python3 -m pytest tests/ui
```

## 2. Rodar com o leitor simulado (sem sensor)

```sh
FINGERPRINTS_FAKE_READER=empty    meson devenv -C _build fingerprints
FINGERPRINTS_FAKE_READER=enrolled meson devenv -C _build fingerprints
FINGERPRINTS_FAKE_READER=no-service meson devenv -C _build fingerprints
FINGERPRINTS_FAKE_READER=flaky    meson devenv -C _build fingerprints
```

| Cenário | Conferir |
|---|---|
| `empty` | 10 dedos sem digital; clicar num dedo → cadastro "0 de 9" → "9 de 9", sulcos se preenchendo, pulso a cada toque; "Testar agora" funciona |
| `enrolled` | indicadores com digital + ✓; popover Testar/Cadastrar de novo/Apagar; confirmações; Apagar todas |
| `no-service` | tela com comando copiável; "Procurar de novo" |
| `no-reader` | tela "nenhum leitor" |
| `flaky` / `swipe` | instruções de aviso sem avançar; textos de "deslizar" |
| `busy`, `auth-denied`, `disconnect` | mensagem + ações Tentar de novo / Voltar |

Também: tema escuro (Configurações → Aparência), outra cor de destaque, janela com 360 px,
"Reduzir animação" ligado, `LANGUAGE=en`.

## 3. Leitor real (Synaptics)

```sh
meson devenv -C _build fingerprints
```

1. Abre com o leitor "Synaptics Sensors" e o indicador direito marcado.
2. Cadastrar o indicador esquerdo: a senha é pedida; "Encoste…" só aparece depois; 9 toques.
3. "Testar agora" → "Digital reconhecida!".
4. Cadastrar de novo o indicador esquerdo (confirmação) e cancelar no 3º toque.
5. Apagar o indicador esquerdo (confirmação) → mãos atualizadas.
6. Abrir as Configurações do GNOME → Usuários → Digital e, ao mesmo tempo, iniciar um teste →
   "leitor em uso" + Tentar de novo.
7. Fechar a janela no meio de um cadastro → `tools/fingerprints-diag status` responde logo em
   seguida (leitor livre).

## 4. Teclado e leitor de tela

Ativar o Orca (`Super+Alt+S`) e repetir os passos 2, 3 e 5 só com teclado: cada dedo é
anunciado com nome e estado; o progresso é anunciado a cada toque.
