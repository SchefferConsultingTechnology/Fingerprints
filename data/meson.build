# SPDX-License-Identifier: GPL-3.0-or-later
subdir('ui')

# Validators for the desktop entry and the AppStream metadata (tests run only when found).
desktop_file_validate = find_program('desktop-file-validate', required: false)
appstreamcli = find_program('appstreamcli', required: false)

gnome.compile_resources(
  'fingerprints',
  'fingerprints.gresource.xml',
  gresource_bundle: true,
  source_dir: [meson.current_build_dir(), meson.current_source_dir()],
  dependencies: blueprints,
  install: true,
  install_dir: pkgdatadir,
)
