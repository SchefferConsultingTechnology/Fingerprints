# SPDX-License-Identifier: GPL-3.0-or-later
blueprint_files = [
  'window.blp',
  'enroll-page.blp',
  'verify-page.blp',
  'fingers-list.blp',
]

blueprints = custom_target(
  'blueprints',
  input: files(blueprint_files),
  output: [
    'window.ui',
    'enroll-page.ui',
    'verify-page.ui',
    'fingers-list.ui',
  ],
  command: [
    find_program('blueprint-compiler'),
    'batch-compile',
    '@OUTDIR@',
    '@CURRENT_SOURCE_DIR@',
    '@INPUT@',
  ],
)
