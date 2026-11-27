# Quickstart: validar a Fase 1

## Pré-requisitos

Além do ambiente da Fase 0 (`docs/fase-0-ambiente.md`):

```sh
sudo apt install python3-pytest ruff
```

## 1. Qualidade e testes automáticos (sem leitor)

```sh
ruff check . && ruff format --check .
python3 -m pytest
```

Esperado: tudo verde em menos de 30 s (SC-002), inclusive numa máquina sem leitor e sem fprintd.
A suíte cobre:

- todos os cenários de aceitação e casos-limite da [spec](spec.md) com o `FakeBackend`;
- garantias de `Stop`/`Release` em todos os términos (SC-003);
- `FprintBackend` contra um fprintd falso num barramento privado;
- toda `ResultKind` com mensagem em en e pt_BR, sem tradução faltando (SC-001).

## 2. Leitor simulado pelo terminal

```sh
tools/fingerprints-diag --fake empty --lang pt_BR enroll right-index-finger
tools/fingerprints-diag --fake enrolled --lang pt_BR verify
tools/fingerprints-diag --fake no-service --lang pt_BR status      # explica como instalar o fprintd
tools/fingerprints-diag --fake busy --lang pt_BR enroll left-thumb # "leitor em uso"
tools/fingerprints-diag --fake auth-denied --lang pt_BR delete-all
```

Esperado: progresso "1/9 … 9/9" no primeiro; mensagens em português, sem códigos técnicos (sem
`--debug`).

## 3. Leitor real (Synaptics 06cb:00f0) — SC-004 e SC-006

Não usa os comandos `fprintd-*`. Executar em ordem:

| Passo | Comando | Esperado |
|---|---|---|
| 1 | `tools/fingerprints-diag --lang pt_BR status` | Synaptics Sensors, encostar, 9 toques, indicador direito cadastrado |
| 2 | `tools/fingerprints-diag --lang pt_BR enroll left-index-finger` | Pede senha; "1/9" … "9/9 Pronto!" |
| 3 | `tools/fingerprints-diag --lang pt_BR verify left-index-finger` | Reconhecido |
| 4 | `pkcheck --revoke-temp` (esquece a senha guardada) e `enroll left-thumb`, **cancelar a janela de senha** | Mensagem de autorização não concedida; `status` sem o polegar (nada mudou) |
| 5 | repetir 2 sem `--replace` | Avisa que o dedo já está cadastrado, sem pedir senha |
| 6 | `enroll left-index-finger --replace`, Ctrl+C no 3º toque | Sai com 130; `status` mostra que o indicador esquerdo foi removido (comportamento esperado, research R3) |
| 7 | abrir Configurações → Usuários → digital e, ao mesmo tempo, rodar `verify` | "Leitor em uso" |
| 8 | `tools/fingerprints-diag --lang pt_BR delete left-index-finger` | Apagado; `status` volta ao passo 1 |
| 9 | `enroll` e não encostar o dedo por 60 s | Tempo esgotado; leitor liberado (`fprintd-list $USER` responde normalmente) |

## 4. Conformidade

- `grep -rE "import (gi\.repository\.)?(Gtk|Adw)|from gi.repository import .*(Gtk|Adw)" src/core` → vazio.
- `grep -rL "SPDX-License-Identifier: GPL-3.0-or-later" src tools tests` (ignorando `.gitkeep` e
  dados de teste) → vazio.
