# SPDX-License-Identifier: GPL-3.0-or-later
"""GNOME interface (GTK4 + libadwaita) for Fingerprints."""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gsk", "4.0")
gi.require_version("Adw", "1")

APPLICATION_ID = "io.github.SchefferConsultingTechnology.Fingerprints"
RESOURCE_PREFIX = "/io/github/SchefferConsultingTechnology/Fingerprints"
