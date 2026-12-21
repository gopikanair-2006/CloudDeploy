#!/bin/bash
# usage: apply_firewall.sh <rules-file>
FILE="$1"
if ! grep -qx "22" "$FILE"; then
  echo "ERROR: port 22 must be in $FILE or SSH would be locked out"
  exit 1
fi
sudo ufw --force reset
sudo ufw default deny incoming
sudo ufw default allow outgoing
while read -r p || [ -n "$p" ]; do
  case "$p" in
    ''|*[!0-9]*) ;;
    *) sudo ufw allow "$p"/tcp ;;
  esac
done < "$FILE"
sudo ufw --force enable
sudo ufw status