#!/command/with-contenv bashio
set -euo pipefail

bashio::config.require 'device_endpoint'
bashio::config.require 'device_identity'
bashio::config.require 'device_credential'

export ROBOROCK_HOST="$(bashio::config 'device_endpoint')"
export ROBOROCK_DUID="$(bashio::config 'device_identity')"
export ROBOROCK_LOCAL_KEY="$(bashio::config 'device_credential')"
export ROBOROCK_BIND="$(bashio::config 'bind_address')"
export ROBOROCK_PORT="$(bashio::config 'port')"
export ROBOROCK_BASE="$(bashio::config 'maps_dir')"
# The add-on binds inside the Supervisor network; no host port is published.
export ROBOROCK_ALLOW_LAN=1

mkdir -p "${ROBOROCK_BASE}/maps"
chmod 700 "${ROBOROCK_BASE}" || true

exec python3 -u /app/readonly_bridge.py
