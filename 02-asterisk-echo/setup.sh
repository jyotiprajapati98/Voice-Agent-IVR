#!/usr/bin/env bash
# Creates asterisk/pjsip.conf with a random password. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")/asterisk"
if [ -e pjsip.conf ]; then
    echo "asterisk/pjsip.conf already exists, leaving it alone."
else
    password=$(python3 -c 'import secrets; print(secrets.token_hex(10))')
    sed "s/CHANGE_ME/$password/" pjsip.conf.example > pjsip.conf
    echo "Created asterisk/pjsip.conf"
fi
echo "Server:   $(ip route get 1.1.1.1 | sed -n 's/.* src \([0-9.]*\).*/\1/p')"
echo "Username: 6001"
echo "Password: $(sed -n 's/^password=//p' pjsip.conf)"
