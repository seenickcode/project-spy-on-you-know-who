#!/bin/zsh
# Double-click to run. caffeinate keeps the Mac and its display awake.
cd "$(dirname "$0")"
exec caffeinate -dims python3 server.py
