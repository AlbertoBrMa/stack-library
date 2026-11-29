#!/usr/bin/env bash
# Hook PostToolUse de Claude Code: pasa el linter (ruff o eslint) y la comprobación de longitud
# solo sobre el fichero editado.
# Sale con código 2 para que Claude reciba los errores por stderr y los corrija.
set -uo pipefail

project_dir="${CLAUDE_PROJECT_DIR:?CLAUDE_PROJECT_DIR no definido}"
file=$(jq -r '.tool_input.file_path // .tool_response.filePath // empty')
[[ -n "$file" && -f "$file" ]] || exit 0

case "$file" in
    "$project_dir"/.venv/* | "$project_dir"/.venv-*/* | "$project_dir"/dist/* | "$project_dir"/node_modules/*) exit 0 ;;
esac

output=""
case "$file" in
    *.py)
        output+=$("$project_dir/.venv/bin/ruff" check --quiet --config "$project_dir/pyproject.toml" "$file" 2>&1) || true
        ;;
    *.ts | *.astro | *.js | *.mjs)
        output+=$(cd "$project_dir" && mise x -- npx --no-install eslint --quiet "$file" 2>&1 | grep -v projectService) || true
        ;;
esac
case "$file" in
    *.py | *.ts | *.astro | *.js | *.mjs | *.css | *.sh)
        output+=$("$project_dir/scripts/check-file-length.sh" "$file" 2>&1) || true
        ;;
esac

if [[ -n "$output" ]]; then
    echo "$output" >&2
    exit 2
fi
exit 0
