# Spec of Call Center Community Edition (the callcenter-issabel5 repository),
# packaged as issabel-callcenter-ce.
#
# It follows the layout of Issabel's own module specs (issabel-reports,
# issabel-agenda, issabel-pbx, ...): modname, Requires(pre) on the framework,
# one commented Requires per command, the module_installer folder, menumerge
# and installer.php in %post, menuremove in %preun. Where it differs, the
# reason is written beside the line.
#
# Built only by build/5.0/build-rpm.sh, which passes in:
#   cc_version   the whole VERSION file, the only place a version is written
#   cc_release   the rebuild counter (CC_RPM_RELEASE, default 1)
#   cc_date      the date of the changelog entry
#
# issabel-callcenter-ce is not an update of issabel-callcenter, the previous
# package: it has no Obsoletes for it, and the two cannot be installed together.

%{!?cc_version:%{error:cc_version is not defined - build with build/5.0/build-rpm.sh}}
%{!?cc_release:%{error:cc_release is not defined - build with build/5.0/build-rpm.sh}}
%{!?cc_date:%{error:cc_date is not defined - build with build/5.0/build-rpm.sh}}

%define modname callcenter

# Not %{name}-%{version}-%{release} as in Issabel's modules: the install and
# update scripts, and Call Center Pro, look for VERSION in this fixed folder.
%define module_installer %{_datadir}/issabel/module_installer/%{modname}

Summary: Call Center Community Edition for Issabel v5
Name:    issabel-callcenter-ce
Version: %{cc_version}
Release: %{cc_release}%{?dist}
License: GPLv2+
Group:   Applications/System
URL:     https://github.com/ISSABELPBX/callcenter-issabel5
Source0: %{name}_%{version}.tgz
BuildArch: noarch

# The asterisk user, the web interface, issabel-menumerge, issabel-menuremove
Requires(pre): issabel-framework >= 5.0.0-1
Requires(preun): issabel-framework >= 5.0.0-1

# Brings Asterisk itself. The accepted Asterisk versions are checked in %pre:
# every Asterisk package provides a plain "asterisk", without a version.
Requires(pre): issabelPBX >= 2.12.0

# libs/paloSantoTrunk.class.php, libs/paloSantoQueue.class.php: used by the
# agent console, the campaigns, the queues and several reports
Requires: issabel-reports >= 5.0.0-1

# commands: php
Requires(post): php-cli
# posix_*, pcntl_*: the dialer's processes
Requires: php-process
# mb_*
Requires: php-mbstring
# PDO and its MySQL driver
Requires(post): php-pdo
Requires(post): php-mysqlnd
# SimpleXML and the XML parser: the ECCP protocol
Requires: php-xml
Requires: php-json

# commands: mysql (installer.php loads the schema with it)
Requires(post): mariadb
# issabeldialer.service requires mariadb.service
Requires(post): mariadb-server

# commands: openssl (the ECCP certificate)
Requires(post): openssl

# commands: usermod
Requires(post): shadow-utils

# commands: su
Requires(post): util-linux

# commands: systemctl
Requires(post): systemd
Requires(preun): systemd
Requires(postun): systemd

# commands: service (start and stop of the dialer from the web interface)
Requires: initscripts

# commands: cp mkdir chown rm rmdir cut
Requires(pre): coreutils
Requires(post): coreutils
Requires(postun): coreutils

# commands: awk
Requires(pre): gawk

# commands: grep sed
Requires(post): grep
Requires(post): sed
Requires(postun): grep
Requires(postun): sed

# /etc/httpd/conf.d, /etc/logrotate.d
Requires: httpd
Requires: logrotate

# The older call center packages own the same files. With this tag dnf and rpm
# refuse with one clear line, not with a list of every file in conflict.
Conflicts: issabel-callcenter
Conflicts: issabel-callcenter5

%description
Call Center Community Edition for Issabel v5: predictive dialer, agent console,
campaigns and reports. Runs the issabeldialer daemon (ECCP over TLS) against
Asterisk 13, 16, 18 or 20.

On a box with the previous call center package, issabel-callcenter, still
offered by the Issabel repositories, installing this package refuses: remove
it first (dnf remove issabel-callcenter). Removing it keeps the call_center
database, and installing issabel-callcenter-ce afterwards migrates that
database to a v5-compatible schema.

%prep
%setup -q -n %{name}_%{version}

%install
rm -rf $RPM_BUILD_ROOT

# Files provided by all Issabel modules
mkdir -p $RPM_BUILD_ROOT%{_localstatedir}/www/html/
mv modules/ $RPM_BUILD_ROOT%{_localstatedir}/www/html/

# Additional (module-specific) files that can be handled by RPM
mkdir -p $RPM_BUILD_ROOT/opt/issabel/
mv setup/dialer_process/dialer/ $RPM_BUILD_ROOT/opt/issabel/
chmod 755 $RPM_BUILD_ROOT/opt/issabel/dialer/dialerd

mkdir -p $RPM_BUILD_ROOT%{_sysconfdir}/systemd/system/
mv setup/dialer_process/issabeldialer.service $RPM_BUILD_ROOT%{_sysconfdir}/systemd/system/
rmdir setup/dialer_process

mkdir -p $RPM_BUILD_ROOT%{_sysconfdir}/logrotate.d/
mv setup/issabeldialer.logrotate $RPM_BUILD_ROOT%{_sysconfdir}/logrotate.d/issabeldialer
mv setup/callcenter-modules.logrotate $RPM_BUILD_ROOT%{_sysconfdir}/logrotate.d/callcenter-modules

mkdir -p $RPM_BUILD_ROOT%{_sysconfdir}/httpd/conf.d/
mv setup/issabel-sse.conf $RPM_BUILD_ROOT%{_sysconfdir}/httpd/conf.d/

mkdir -p $RPM_BUILD_ROOT%{_bindir}/
mv setup/usr/bin/issabel-callcenter-local-dnc $RPM_BUILD_ROOT%{_bindir}/
chmod 755 $RPM_BUILD_ROOT%{_bindir}/issabel-callcenter-local-dnc
rmdir setup/usr/bin setup/usr

mkdir -p $RPM_BUILD_ROOT%{_localstatedir}/log/callcenter-module/

# The dashboard icon belongs to issabel-system, which ships it
rm -f setup/icon_headphones.png

# The following folder should contain all the data that is required by the
# installer, that cannot be handled by RPM.
mkdir -p $RPM_BUILD_ROOT%{module_installer}/
mv setup/ $RPM_BUILD_ROOT%{module_installer}/
mv menu.xml VERSION $RPM_BUILD_ROOT%{module_installer}/

%pre
# Nothing is installed when one of these checks fails.
# asterisk -V answers with Asterisk stopped too.
version=$(asterisk -V 2>/dev/null | awk '{print $2}' | cut -d. -f1)
case "$version" in
    13|16|18|20) ;;
    *)
        echo "Error: Call Center Community Edition requires Asterisk 13, 16, 18 or 20." >&2
        echo "Detected Asterisk version: ${version:-none}" >&2
        exit 1
        ;;
esac

# Call Center Pro installs the same menus: a box runs one or the other.
if [ -d /opt/ccpro/dialer ]; then
    echo "Error: Call Center Pro is installed on this system (/opt/ccpro/dialer)." >&2
    echo "Remove it before installing Call Center Community Edition." >&2
    exit 1
fi
exit 0

%post
# $1 is 1 on an installation, 2 on an update or a reinstallation.
# A step that fails does not stop the next ones. It is reported at the end,
# and the dialer is then not started on a half-made installation.
pathModule="%{module_installer}"
failed=""

# An older package leaves in this same transaction: see %posttrans
if rpm -q issabel-callcenter >/dev/null 2>&1 || rpm -q issabel-callcenter5 >/dev/null 2>&1; then
    touch $pathModule/replacing
fi

# Run installer script to fix up ACLs and add module to Issabel menus.
issabel-menumerge $pathModule/menu.xml || failed="$failed menu"

# The dialer logs in with the account installer.php sets below. dialerd.conf
# is kept on an update when it was edited, so its login is brought in line.
conf=/opt/issabel/dialer/dialerd.conf
if ! grep -q '^dbuser=callcenter$' $conf || ! grep -q '^dbpass=callcenter$' $conf; then
    sed -i -e 's/^dbuser=.*/dbuser=callcenter/' -e 's/^dbpass=.*/dbpass=callcenter/' $conf ||
        failed="$failed dialerd.conf"
fi

# Certificate of the ECCP port (20005). An existing one is kept.
bash /opt/issabel/dialer/eccp-cert.sh install || failed="$failed certificate"

# installer.php needs the database server
systemctl is-active --quiet mariadb || systemctl start mariadb

# The installer script expects to be in /tmp/new_module. It creates or updates
# the database, and writes the dialplan contexts, the parking lot and
# agents.conf. It is made to run again on an update, so it needs neither
# issabel-dbprocess nor the preversion file of Issabel's modules.
rm -rf /tmp/new_module/%{modname}
mkdir -p /tmp/new_module/%{modname}
cp -r $pathModule/* /tmp/new_module/%{modname}/
chown -R asterisk.asterisk /tmp/new_module/%{modname}
php /tmp/new_module/%{modname}/setup/installer.php || failed="$failed database"
rm -rf /tmp/new_module

# Be sure to set shell for user asterisk
if [ "$(getent passwd asterisk | cut -d: -f7)" != /bin/bash ]; then
    usermod -s /bin/bash asterisk || failed="$failed shell"
fi

# To update smarty (tpl updates)
rm -rf %{_localstatedir}/www/html/var/templates_c/*

# Load the new Apache, dialplan and agents configuration: reload, no restart
systemctl reload httpd >/dev/null 2>&1
asterisk -rx 'core reload' >/dev/null 2>&1

systemctl daemon-reload
if [ $1 -eq 1 ]; then # install
    systemctl enable issabeldialer
fi

if [ -n "$failed" ]; then
    echo "Error: Call Center Community Edition is not completely installed. Failed:$failed" >&2
    echo "The messages above give the reason. The dialer was not started or restarted." >&2
    echo "Solve it, then run:  dnf reinstall <the same %{name} rpm file>" >&2
    exit 1
fi

# An update leaves a dialer that was disabled and stopped as it was.
if systemctl is-enabled --quiet issabeldialer; then
    systemctl restart issabeldialer
else
    systemctl try-restart issabeldialer
fi
exit 0

%preun
if [ $1 -eq 0 ]; then # Check to tell apart update and uninstall
    systemctl disable --now issabeldialer >/dev/null 2>&1
    echo "Removing Call Center menus..."
    issabel-menuremove call_center
fi
exit 0

%postun
if [ $1 -eq 0 ]; then # uninstall
    # What the dialer, the web modules and %post wrote
    rm -rf /opt/issabel/dialer %{_localstatedir}/log/callcenter-module
    rmdir /opt/issabel 2>/dev/null
    rm -f %{_sysconfdir}/issabel/dialer/eccp.pem %{_sysconfdir}/issabel/dialer/eccp.key
    rmdir %{_sysconfdir}/issabel/dialer %{_sysconfdir}/issabel 2>/dev/null
    rm -rf %{_localstatedir}/www/html/var/templates_c/*

    # The blocks installer.php wrote
    file=%{_sysconfdir}/asterisk/extensions_custom.conf
    if grep -qs '^; BEGIN ISSABEL CALL-CENTER CONTEXTS DO NOT REMOVE THIS LINE$' $file; then
        sed -i --follow-symlinks '/^; BEGIN ISSABEL CALL-CENTER CONTEXTS DO NOT REMOVE THIS LINE$/,/^; END ISSABEL CALL-CENTER CONTEXTS DO NOT REMOVE THIS LINE$/d' $file
        asterisk -rx 'dialplan reload' >/dev/null 2>&1
    fi
    file=%{_sysconfdir}/asterisk/res_parking_custom_general.conf
    if grep -qs '^; BEGIN ISSABEL CALL-CENTER PARKING LOT DO NOT REMOVE THIS LINE$' $file; then
        sed -i --follow-symlinks '/^; BEGIN ISSABEL CALL-CENTER PARKING LOT DO NOT REMOVE THIS LINE$/,/^; END ISSABEL CALL-CENTER PARKING LOT DO NOT REMOVE THIS LINE$/d' $file
        asterisk -rx 'module reload res_parking' >/dev/null 2>&1
    fi

    systemctl daemon-reload
    systemctl reload httpd >/dev/null 2>&1

    # Issabel's modules dump and delete their databases here. This one holds
    # the call history: it is kept, and a new installation uses it again.
    echo "The call_center database was kept. Drop it by hand if it is not needed."
fi
exit 0

%posttrans
# "dnf --allowerasing" replaces an older call center package in one
# transaction. Its removal scripts run after %post, and take away the menu and
# the service: put them back.
pathModule="%{module_installer}"
[ -e $pathModule/replacing ] || exit 0
rm -f $pathModule/replacing
issabel-menumerge $pathModule/menu.xml
systemctl daemon-reload
systemctl enable issabeldialer
if [ -x /opt/issabel/dialer/dialerd ]; then
    systemctl restart issabeldialer
else
    # issabel-callcenter5 deletes the whole dialer folder
    echo "Error: the removal of the older package deleted the dialer." >&2
    echo "Run:  dnf reinstall <the same %{name} rpm file>" >&2
fi
exit 0

%files
# The dialer and its log folder belong to the user the dialer runs as. The
# modules: only our own folders, never the shared modules folder itself.
%defattr(-, asterisk, asterisk)
%{_localstatedir}/www/html/modules/*
/opt/issabel/dialer
%config(noreplace) /opt/issabel/dialer/dialerd.conf
%dir %attr(0750, asterisk, asterisk) %{_localstatedir}/log/callcenter-module
%defattr(-, root, root)
%dir /opt/issabel
%{module_installer}
%{_sysconfdir}/systemd/system/issabeldialer.service
%config(noreplace) %{_sysconfdir}/logrotate.d/issabeldialer
%config(noreplace) %{_sysconfdir}/logrotate.d/callcenter-modules
%config(noreplace) %{_sysconfdir}/httpd/conf.d/issabel-sse.conf
%{_bindir}/issabel-callcenter-local-dnc

%changelog
* %{cc_date} Call Center Community Edition <https://t.me/IssabelPBXip> - %{cc_version}-%{cc_release}
- See CHANGES.md in the callcenter-issabel5 repository.
