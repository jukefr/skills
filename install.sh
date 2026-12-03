#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGETS=(
  "${HOME}/.agents/skills"
  "${HOME}/.gemini/config/skills"
)

for target in "${TARGETS[@]}"; do
  mkdir -p "${target}"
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
