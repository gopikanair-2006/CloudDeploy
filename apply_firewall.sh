#!/bin/bash
# usage: apply_firewall.sh <rules-file>    apply the ports in the file with UFW
#        apply_firewall.sh off             switch the firewall off
if [ "$1" = "off" ]; then
  sudo ufw --force disable
  sudo ufw status
  exit 0
fi

FILE="$1"
if [ ! -f "$FILE" ]; then
  echo "ERROR: rules file '$FILE' not found"
  exit 1
fi
if ! grep -qx "22" "$FILE"; then
  echo "ERROR: port 22 must be in $FILE or SSH would be locked out"
  exit 1
fi

sudo ufw --force reset
sudo ufw default deny incoming
sudo ufw default allow outgoing
while read -r p; do
  case "$p" in
    ''|*[!0-9]*) ;;
    *) sudo ufw allow "$p"/tcp ;;
  esac
done < "$FILE"
sudo ufw --force enable
sudo ufw status
