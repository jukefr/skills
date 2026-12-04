#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob

if [ "$#" -gt 0 ]; then
  case "$1" in
    -h|--help)
      cat <<'EOF'
Usage: ./install.sh

Symlink every top-level skill directory containing SKILL.md into
~/.agents/skills and ~/.gemini/config/skills, and prune broken symlinks
pointing into this repository.
EOF
      exit 0
      ;;
    *)
      echo "Error: unknown argument: $1" >&2
      echo "Usage: ./install.sh [--help]" >&2
      exit 2
      ;;
  esac
fi

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGETS=(
  "${HOME}/.agents/skills"
  "${HOME}/.gemini/config/skills"
)

for target in "${TARGETS[@]}"; do
  mkdir -p "${target}"
  # Remove broken symlinks that still point into this repository (for example after renaming a skill).
  for existing in "${target}"/*; do
    if [ -L "${existing}" ] && [ ! -e "${existing}" ]; then
      link_target="$(readlink "${existing}")"
      case "${link_target}" in
        "${REPO_DIR}/"*)
          rm -f "${existing}"
          echo "PRUNE ${existing} (broken link to ${link_target})"
          ;;
      esac
    fi
  done
done

found=0
for skill_md in "${REPO_DIR}"/*/SKILL.md; do
  [ -f "${skill_md}" ] || continue
  skill_dir="$(dirname "${skill_md}")"
  skill_name="$(basename "${skill_dir}")"
  found=1

  for target in "${TARGETS[@]}"; do
    dest="${target}/${skill_name}"
    if [ -e "${dest}" ] && [ ! -L "${dest}" ]; then
      echo "SKIP ${dest} (exists and is not a symlink; move or remove it first)" >&2
      continue
    fi
    ln -sfn "${skill_dir}" "${dest}"
    echo "LINK ${dest} -> ${skill_dir}"
  done
done

if [ "${found}" -eq 0 ]; then
  echo "No skill directories with SKILL.md found in ${REPO_DIR}" >&2
  exit 1
fi
