#!/usr/bin/env bash
# Opens Linphone on this computer, already logged in to our Asterisk as 6001.
#
# Asterisk already uses UDP port 5060 here, and two programs can't share a port,
# so Linphone gets 5070. It uses its own profile, separate from your normal Linphone.
set -euo pipefail
app="${LINPHONE:-$HOME/Applications/Linphone.AppImage}"
config="$(dirname "$(readlink -f "$0")")/asterisk/pjsip.conf"
profile="$HOME/.local/share/ivr-softphone"
[ -x "$app" ] || { echo "Linphone not found: $app"; exit 1; }
[ -f "$config" ] || { echo "Run ./setup.sh first"; exit 1; }

umask 077  # the profile contains the password, so only you can read it
mkdir -p "$profile/config/linphone" "$profile/data/linphone" "$profile/cache"
# Written fresh every time, so a changed setting can't break it.
cat > "$profile/config/linphone/linphonerc" <<EOF
[sip]
sip_port=5070
sip_tcp_port=5070
sip_tls_port=-1
media_encryption=none
default_proxy=0

[proxy_0]
reg_proxy=<sip:127.0.0.1;transport=udp>
reg_identity=sip:6001@127.0.0.1
reg_expires=600
reg_sendregister=1
publish=0

[auth_info_0]
username=6001
passwd=$(sed -n 's/^password=//p' "$config")
realm=asterisk
domain=127.0.0.1
EOF

echo "Starting Linphone as 6001. Call 101 first, then 100. Press Ctrl+C here to quit."
export XDG_CONFIG_HOME="$profile/config" XDG_DATA_HOME="$profile/data" XDG_CACHE_HOME="$profile/cache"
# A private D-Bus session lets it open even if another Linphone is running.
exec dbus-run-session -- "$app" > "$profile/output.log" 2>&1
