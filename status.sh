#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
# Appointment Booking Platform — Status Script
PRODUCT_ID="J1K-MS-ABP-001"
DATA_DIR="${HOME}/.java1kind/${PRODUCT_ID}"
if [ -f "$DATA_DIR/app.pid" ] && kill -0 "$(cat "$DATA_DIR/app.pid")" 2>/dev/null; then
    echo "Appointment Booking Platform is RUNNING (PID: $(cat $DATA_DIR/app.pid))"
else
    echo "Appointment Booking Platform is STOPPED"
fi
# Copyright © Devin B. Royal. All Rights Reserved.
