#!/bin/bash
# FloatTwin 4.0 - InfluxDB v2 Initialization Script
set -e

echo "Initializing InfluxDB 2.x for FloatTwin 4.0..."

# Configuration variables
ORG="floattwin_org"
BUCKET="floattwin_telemetry"
RETENTION="30d"
TOKEN="floattwin-super-secret-admin-token-2026"

# Create primary organization and bucket if not existing
influx org find -n ${ORG} || influx org create -n ${ORG}
influx bucket find -n ${BUCKET} || influx bucket create -n ${BUCKET} -o ${ORG} -r ${RETENTION}

echo "InfluxDB initialized successfully with bucket '${BUCKET}' and retention ${RETENTION}."
