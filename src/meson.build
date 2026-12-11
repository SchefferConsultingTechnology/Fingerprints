# SPDX-License-Identifier: GPL-3.0-or-later
conf = configuration_data()
conf.set('PYTHON', py_installation.full_path())
conf.set('VERSION', meson.project_version())
conf.set('APPLICATION_ID', application_id)
conf.set('pkgdatadir', get_option('prefix') / pkgdatadir)
conf.set('localedir', get_option('prefix') / get_option('localedir'))

configure_file(
  input: 'fingerprints.in',
  output: 'fingerprints',
  configuration: conf,
  install: true,
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x',
)
# The generated launcher must also be executable in the build tree (meson devenv).
run_command('chmod', '+x', meson.current_build_dir() / 'fingerprints', check: true)

install_data('__init__.py', install_dir: moduledir)
foreach pkg : ['core', 'gnome']
  install_subdir(pkg, install_dir: moduledir, exclude_directories: ['__pycache__'])
endforeach

# Run from the build tree: meson devenv -C _build fingerprints
devenv = environment()
devenv.prepend('PATH', meson.current_build_dir())
devenv.set('FINGERPRINTS_SOURCE_DIR', meson.current_source_dir())
devenv.set('FINGERPRINTS_RESOURCE', meson.project_build_root() / 'data' / 'fingerprints.gresource')
devenv.set('FINGERPRINTS_LOCALEDIR', meson.project_build_root() / 'po')
# App icon from the source tree (data/icons/hicolor).
devenv.prepend('XDG_DATA_DIRS', meson.project_source_root() / 'data')
# Keep the system defaults when the variable was not set (XDG Base Directory spec).
devenv.append('XDG_DATA_DIRS', '/usr/local/share', '/usr/share')
meson.add_devenv(devenv)
