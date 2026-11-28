# SPDX-License-Identifier: GPL-3.0-or-later
subdir('ui')

gnome.compile_resources(
  'fingerprints',
  'fingerprints.gresource.xml',
  gresource_bundle: true,
  source_dir: [meson.current_build_dir(), meson.current_source_dir()],
  dependencies: blueprints,
  install: true,
  install_dir: pkgdatadir,
)
