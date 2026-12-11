# Data Model: Empacotamento (Fase 3)

Só o núcleo ganha estruturas novas (`src/core/distro.py`). Atalho, metainfo e manifesto são
arquivos de dados descritos em [contracts/packaging.md](contracts/packaging.md).

## OsRelease

Conteúdo lido do `os-release` (formato `CHAVE=valor`, valores com ou sem aspas, `#` comenta).

| Campo | Tipo | Origem | Regra |
|---|---|---|---|
| `id` | `str` | `ID` | minúsculas; `""` se ausente |
| `id_like` | `tuple[str, ...]` | `ID_LIKE` | separado por espaços, em ordem; `()` se ausente |
| `variant_id` | `str` | `VARIANT_ID` | minúsculas; `""` se ausente |
| `ostree` | `bool` | `OSTREE_VERSION` | `True` se a chave existir (sistemas imutáveis baseados em ostree) |
| `pretty_name` | `str` | `PRETTY_NAME` | só para log/diagnóstico, nunca decide nada |

- Linhas inválidas são ignoradas; arquivo ausente ou ilegível → `None` (não é erro).
- Ordem de leitura: `FINGERPRINTS_OS_RELEASE` (se definida) → `/run/host/os-release` →
  `/etc/os-release` → `/usr/lib/os-release`.

## DistroFamily (Enum)

`DEBIAN`, `FEDORA`, `FEDORA_ATOMIC`, `ARCH`, `OPENSUSE`, `UNKNOWN`.

Regras de reconhecimento (primeira que casar; tabela completa em
[research.md R7](research.md#r7-comandos-por-família)):

1. `os_release is None` → `UNKNOWN`.
2. `id` reconhecido → família do `id`.
3. Senão, primeiro item de `id_like` reconhecido → família do item.
4. Senão → `UNKNOWN`.
5. Se o resultado for `FEDORA` e (`ostree` for verdadeiro ou `variant_id` ∈ {silverblue, kinoite,
   sericea, onyx, cosmic-atomic}) → `FEDORA_ATOMIC` (cobre derivados imutáveis como Bazzite,
   Bluefin e Aurora, que declaram `ID_LIKE=fedora`).

## InstallGuidance

O que a página "serviço não instalado" e o `fingerprints-diag` mostram.

| Campo | Tipo | Regra |
|---|---|---|
| `family` | `DistroFamily` | família detectada |
| `command` | `str \| None` | comando exato da família; `None` em `UNKNOWN` |
| `note` | `str` | texto traduzido: orientação (sempre presente); em `FEDORA_ATOMIC` inclui "reinicie depois"; em `UNKNOWN` pede o pacote "fprintd" pelo gerenciador de pacotes |

- `command` nunca é traduzido (é o que a pessoa digita); `note` sempre é.
- Imutável (dataclass `frozen`).

## Relação com o que já existe

- `ReaderState.SERVICE_MISSING` e `ResultKind.SERVICE_MISSING` não mudam.
- A mensagem de `SERVICE_MISSING` em `messages.py` deixa de citar `apt` (FR-016); a página junta
  mensagem + `InstallGuidance.note` + `command`.
