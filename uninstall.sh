#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
# Appointment Booking Platform — Uninstall Script
set -euo pipefail
PRODUCT_ID="J1K-MS-ABP-001"
DATA_DIR="${HOME}/.java1kind/${PRODUCT_ID}"
./stop.sh 2>/dev/null || true
rm -rf "$DATA_DIR"
echo "Appointment Booking Platform uninstalled."
# Copyright © Devin B. Royal. All Rights Reserved.
