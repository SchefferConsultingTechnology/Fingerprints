# Fase 0 — Ambiente de referência (2026-11-27)

## Sistema

- Debian 13, GTK 4.18.6, libadwaita 1.7.6, python3-gi 3.50.0
- fprintd / libpam-fprintd 1.94.5
- meson 1.7.0, ninja 1.12.1, blueprint-compiler 0.16.0, gettext 0.23.1
- flatpak 1.16.6, flatpak-builder 1.4.4, remote `flathub` (usuário)

## Leitor de teste

| Propriedade | Valor |
|---|---|
| USB | `06cb:00f0` Synaptics, Inc. |
| `name` | Synaptics Sensors |
| `scan-type` | `press` |
| `num-enroll-stages` | 9 |

Cadastro (`right-index-finger`) e verificação funcionaram pelo terminal.

## Observações

- O terminal não mostra quantos toques faltam: um cadastro com 6 de 9 toques parece "travado".
  Isso confirma a necessidade do progresso explícito ("6 de 9").
- No `enroll-completed` o fprintd não emite um `enroll-stage-passed` final: 8 × `stage-passed` +
  1 × `completed` = 9 toques. O contador do app deve considerar isso.
- A verificação pode emitir `verify-retry-scan` (não terminado) antes de `verify-match`; o teste
  do app deve continuar ouvindo até `done`.

## Polkit

| Ação | Sessão ativa |
|---|---|
| `net.reactivated.fprint.device.enroll` | `auth_self_keep` — pede a senha do próprio usuário e guarda por alguns minutos |
| `net.reactivated.fprint.device.verify` | `yes` — sem senha |

A conta de teste não pertence aos grupos `sudo`/`adm`; mesmo assim o cadastro pede só a senha
do próprio usuário.
