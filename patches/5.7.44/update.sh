#!/bin/bash
# Database and configuration changes for the 5.7.44 update.
#
# No-op: 5.7.44 carries web module files and one dialer file, plain copies
# under files/ - Incoming Calls Monitoring, the agent console and Agents
# Monitoring use the module's own database login, and the Configuration page
# loses an option the dialer never used (its saved value is ignored). The rest
# of the release is the RPM spec, which never ships to a box. Nothing to
# migrate, remove or reconfigure.
#
# An update.sh is mandatory in every patches/<version>/ directory, even a
# no-op like this one: see patches/README.md.

exit 0
