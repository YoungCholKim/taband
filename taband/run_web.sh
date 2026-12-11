#!/usr/bin/env sh
# TaBand web server (macOS / Linux). Add --lan to allow phones on the same Wi-Fi.
cd "$(dirname "$0")" && exec python3 serve.py --open "$@"
