#!/bin/bash
# Builds the firewall rule files for one deployment.
# Opens: 22 (SSH), the application port, and any extra ports from the dashboard.
# Inputs (environment): APP_PORT (default 5000), FIREWALL_PORTS (comma separated, optional)
PORTS="22,${APP_PORT:-5000},${FIREWALL_PORTS}"
echo "$PORTS" | tr ',' '\n' | grep -E '^[0-9]+$' | sort -un > fw-custom.txt
cp fw-custom.txt firewall-public.txt
cp fw-custom.txt firewall-private.txt
# keep Jenkins reachable on the private VM
grep -qx 8080 firewall-private.txt || echo 8080 >> firewall-private.txt
echo "Firewall ports to open:"
cat fw-custom.txt
