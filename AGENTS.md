# AGENTS.md

Stdlib-only Python 3 and POSIX shell repository (no package manager or venv required).

## Commands
- Validate all skills: `python3 scripts/validate_skills.py --strict .`
- Run full test suite: `python3 -m unittest discover -s tests -v`
- Run single test file: `python3 -m unittest tests/<file>.py -v`
- Audit README and badges: `python3 readme-md/scripts/audit_readme.py --check-badges --strict .`
- Audit AGENTS.md: `python3 agents-md/scripts/audit_agents_md.py --strict .`

## Guardrails
- Keep every skill compliant with `agentskills.io` (`name` matches folder, single-line `description` <= 1024 chars, standard frontmatter keys only, relative paths, no hardcoded `/home/<user>` paths).
- Store static scaffold templates in `<skill>/assets/`, prose docs in `<skill>/references/` (with `## Contents` when >100 lines), and executable code in `<skill>/scripts/` (`chmod +x`).
- Keep all Python scripts zero-dependency (stdlib only) and emit strict RFC 8259 JSON (`allow_nan=False`).
- Do not add `SKILL.md` outside top-level skill folders (`install.sh` globs `*/SKILL.md`).
