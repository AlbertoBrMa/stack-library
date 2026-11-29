#!/usr/bin/env bash
# Regla 7 de RULES.md: ningún fichero de código supera MAX_FILE_LINES líneas.
# Uso: check-file-length.sh fichero... (pre-commit le pasa los ficheros preparados para el commit).
set -uo pipefail

readonly MAX_FILE_LINES="${MAX_FILE_LINES:-250}"

failed=0
for file in "$@"; do
    [[ -f "$file" ]] || continue
    lines=$(wc -l <"$file")
    if ((lines > MAX_FILE_LINES)); then
        echo "$file: $lines líneas (máximo $MAX_FILE_LINES, regla 7 de RULES.md)" >&2
        failed=1
    fi
done
exit "$failed"
