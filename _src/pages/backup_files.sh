#!/usr/bin/env bash
set -euo pipefail

shopt -s nullglob

for file in *; do
  # Skip directories and already-renamed .bak files
  if [[ -f "$file" && "$file" != *.bak ]]; then
    mv -- "$file" "$file.bak"
    echo "Renamed: $file -> $file.bak"
  fi
done
