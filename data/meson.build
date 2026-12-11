# SPDX-License-Identifier: GPL-3.0-or-later
subdir('ui')

# Validators for the desktop entry and the AppStream metadata (tests run only when found).
desktop_file_validate = find_program('desktop-file-validate', required: false)
appstreamcli = find_program('appstreamcli', required: false)

desktop_file = i18n.merge_file(
  input: application_id + '.desktop.in',
  output: application_id + '.desktop',
  type: 'desktop',
  po_dir: '../po',
  install: true,
  install_dir: get_option('datadir') / 'applications',
)
if desktop_file_validate.found()
  test('validate-desktop', desktop_file_validate, args: [desktop_file])
endif

metainfo_file = i18n.merge_file(
  input: application_id + '.metainfo.xml.in',
  output: application_id + '.metainfo.xml',
  type: 'xml',
  po_dir: '../po',
  install: true,
  install_dir: get_option('datadir') / 'metainfo',
)
if appstreamcli.found()
  # --no-net: the screenshot URLs only resolve once the repository is public (phase 4).
  # Not --pedantic: it flags the upper-case letters of the app ID, which follows the GitHub
  # organization name and is accepted by Flathub.
  test(
    'validate-appstream',
    appstreamcli,
    args: ['validate', '--no-net', '--explain', metainfo_file],
  )
endif

install_subdir(
  'icons/hicolor',
  install_dir: get_option('datadir') / 'icons',
)

gnome.compile_resources(
  'fingerprints',
  'fingerprints.gresource.xml',
  gresource_bundle: true,
  source_dir: [meson.current_build_dir(), meson.current_source_dir()],
  dependencies: blueprints,
  install: true,
  install_dir: pkgdatadir,
)
