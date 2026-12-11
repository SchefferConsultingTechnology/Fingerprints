# SPDX-License-Identifier: GPL-3.0-or-later
project(
  'fingerprints',
  version: '0.1.0',
  meson_version: '>= 1.0',
  license: 'GPL-3.0-or-later',
)

i18n = import('i18n')
gnome = import('gnome')
python = import('python')

application_id = 'io.github.SchefferConsultingTechnology.Fingerprints'
resource_prefix = '/io/github/SchefferConsultingTechnology/Fingerprints'
pkgdatadir = get_option('datadir') / meson.project_name()
moduledir = pkgdatadir / 'fingerprints'
py_installation = python.find_installation('python3')

# Python app: GTK and libadwaita are runtime dependencies (PyGObject typelibs),
# so there are no dependency() checks against development packages here.

subdir('data')
subdir('src')
subdir('po')

gnome.post_install(
  gtk_update_icon_cache: true,
  update_desktop_database: true,
)

test(
  'pytest',
  py_installation,
  args: ['-m', 'pytest', meson.project_source_root() / 'tests'],
  workdir: meson.project_source_root(),
  timeout: 300,
)
