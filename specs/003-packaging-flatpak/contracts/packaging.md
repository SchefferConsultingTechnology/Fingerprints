# Contrato: arquivos de empacotamento

ID do app: `io.github.SchefferConsultingTechnology.Fingerprints` (abaixo, `<ID>`).

## Atalho — `data/<ID>.desktop.in` → `share/applications/<ID>.desktop`

| Chave | Valor |
|---|---|
| `Name` | Fingerprints (não traduzido) |
| `GenericName` / `Comment` | "Set up fingerprint login" (traduzível) |
| `Keywords` | fingerprint;biometrics;login;fprint;digital; (traduzível; pt_BR: digital;impressão digital;biometria;login;fingerprint;) |
| `Exec` | `fingerprints` |
| `Icon` | `<ID>` |
| `Terminal` | `false` |
| `Type` | `Application` |
| `Categories` | `GTK;GNOME;Settings;HardwareSettings;` |
| `StartupNotify` | `true` |

Validação: `desktop-file-validate` sem erros nem avisos (teste Meson).

## Metadados — `data/<ID>.metainfo.xml.in` → `share/metainfo/<ID>.metainfo.xml`

Obrigatório (FR-006): `id`, `metadata_license` (CC0-1.0), `project_license`
(GPL-3.0-or-later), `name`, `summary`, `description` (o que faz; precisa do `fprintd` no sistema;
não substitui a biometria do sistema; sem rede nem coleta de dados), `developer id="io.github.schefferconsultingtechnology"` (só minúsculas, regra do AppStream) com `name`
"Scheffer Consulting Technology", `launchable type="desktop-id"`, `url` (`homepage`, `bugtracker`,
`vcs-browser`), 3 `screenshot` (mãos, cadastro concluído, lista) com `caption` e imagens en +
`xml:lang="pt-BR"`, `releases` com 0.1.0 e notas, `content_rating type="oars-1.1"` vazio (tudo
"none"), `requires`/`supports` de exibição (`display_length` ≥ 360, `control` keyboard/pointing/
touch), `translation type="gettext"` fingerprints.

Validação: `appstreamcli validate --no-net` sem erros nem avisos (teste Meson). Sem `--pedantic`:
ele aponta as maiúsculas do ID do app, que segue o nome da organização no GitHub e é aceito pelo
Flathub.

## Ícones

| Arquivo | Uso |
|---|---|
| `data/icons/hicolor/scalable/apps/<ID>.svg` | ícone colorido, 128×128 |
| `data/icons/hicolor/symbolic/apps/<ID>-symbolic.svg` | ícone simbólico, 16×16, uma cor |

## Manifesto — `<ID>.json` (raiz do repositório)

```json
{
  "id": "<ID>",
  "runtime": "org.gnome.Platform",
  "runtime-version": "51",
  "sdk": "org.gnome.Sdk",
  "command": "fingerprints",
  "finish-args": [
    "--share=ipc",
    "--socket=wayland",
    "--socket=fallback-x11",
    "--system-talk-name=net.reactivated.Fprint"
  ],
  "cleanup": ["/include", "/lib/pkgconfig", "/share/man", "*.a", "*.la"],
  "modules": [
    { "name": "blueprint-compiler", "buildsystem": "meson", "cleanup": ["*"],
      "sources": [{ "type": "git", "url": "https://gitlab.gnome.org/GNOME/blueprint-compiler.git", "tag": "v0.16.0" }] },
    { "name": "fingerprints", "buildsystem": "meson",
      "sources": [{ "type": "dir", "path": "." }] }
  ]
}
```

Regras:

- `finish-args` é exatamente essa lista (SC-002). Qualquer mudança é destacada no commit
  (constituição, portões de qualidade).
- A tag do blueprint-compiler acompanha a versão usada no Debian de referência.
- Na Fase 4, a fonte do módulo `fingerprints` passa a ser `git` com `tag` + `commit`.
