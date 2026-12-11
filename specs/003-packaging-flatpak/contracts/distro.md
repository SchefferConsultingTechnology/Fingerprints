# Contrato: `src/core/distro.py`

Núcleo, sem GTK (princípio I). Modelo em [../data-model.md](../data-model.md).

```python
OS_RELEASE_ENV = "FINGERPRINTS_OS_RELEASE"
OS_RELEASE_PATHS = ("/run/host/os-release", "/etc/os-release", "/usr/lib/os-release")

def parse_os_release(text: str) -> OsRelease: ...
def read_os_release(paths: Sequence[str] | None = None) -> OsRelease | None: ...
def detect_family(os_release: OsRelease | None) -> DistroFamily: ...
def install_guidance(family: DistroFamily) -> InstallGuidance: ...
def current_install_guidance() -> InstallGuidance:  # read + detect + guidance
```

## Garantias

- Nenhuma função levanta exceção por arquivo ausente, ilegível ou malformado.
- `read_os_release(None)` usa `OS_RELEASE_ENV` primeiro, depois `OS_RELEASE_PATHS` em ordem; para
  no primeiro arquivo legível.
- `install_guidance(UNKNOWN).command is None`; para as outras famílias, `command` é exatamente o da
  tabela de [research.md R7](../research.md#r7-comandos-por-família).
- `note` sempre passa por `_()` e está em `po/pt_BR.po`.

## Casos de teste obrigatórios (`tests/unit/test_distro.py`)

| `os-release` de exemplo | Família esperada |
|---|---|
| Debian 13 (`ID=debian`) | `DEBIAN` |
| Ubuntu 24.04 (`ID=ubuntu ID_LIKE=debian`) | `DEBIAN` |
| Linux Mint (`ID=linuxmint ID_LIKE="ubuntu debian"`) | `DEBIAN` |
| Pop!_OS (`ID=pop ID_LIKE="ubuntu debian"`) | `DEBIAN` |
| Fedora Workstation (`ID=fedora VARIANT_ID=workstation`) | `FEDORA` |
| Fedora Silverblue (`ID=fedora VARIANT_ID=silverblue`) | `FEDORA_ATOMIC` |
| Bazzite (`ID=bazzite ID_LIKE=fedora OSTREE_VERSION=…`) | `FEDORA_ATOMIC` |
| Rocky (`ID=rocky ID_LIKE="rhel centos fedora"`) | `FEDORA` |
| Arch (`ID=arch`) | `ARCH` |
| Manjaro (`ID=manjaro ID_LIKE=arch`) | `ARCH` |
| openSUSE Tumbleweed (`ID=opensuse-tumbleweed ID_LIKE="opensuse suse"`) | `OPENSUSE` |
| openSUSE Leap (`ID=opensuse-leap ID_LIKE="suse opensuse"`) | `OPENSUSE` |
| GeckoLinux (`ID=geckolinux ID_LIKE="suse opensuse"`) | `OPENSUSE` |
| runtime do Flatpak (`ID=org.gnome.Platform`) | `UNKNOWN` |
| arquivo vazio / sem `ID` / ausente | `UNKNOWN` |
| aspas simples, duplas, comentários e linhas inválidas | parse correto |

Mais: ordem de leitura (hospedeiro antes de `/etc`), variável de ambiente, e que toda `note` tem
tradução pt_BR.
