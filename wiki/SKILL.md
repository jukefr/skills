---
name: wiki
description: >
  Generate comprehensive codebase documentation for a repository.
  Produces a wiki/ directory of interlinked markdown pages covering
  architecture, features, systems, history, stats, and contribution guides.
  Use when a project needs a navigable knowledge base or when onboarding
  new contributors.
trigger: /wiki
---

# /wiki

Read a repository and produce a set of interconnected documentation pages that
explain what the code does and how it fits together. Output is a `wiki/`
directory of markdown files.

## Usage

```
/wiki                    # document current directory → ./wiki/
/wiki <path>             # document a specific path
/wiki <path> --out <dir> # write output to a custom directory
```

---

## 1. Survey the repository

Before writing anything, build a mental model of the codebase through two passes.

### Pass 1: Structural scan

Read these files when they exist:

- `README.md`, `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md` — project intent and conventions
- Build manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pom.xml`) — dependencies and scripts
- `docs/` — any existing documentation
- Application entry points (`src/index.ts`, `main.go`, `app.py`, `main.rs`, etc.)
- CI/CD config (`.github/workflows/`, `.gitlab-ci.yml`, `Jenkinsfile`, etc.)
- Build tool config (`vite.config.*`, `webpack.config.*`, `Makefile`, `Gulpfile.*`, etc.)
- Lint/quality config (linter configs, formatter configs, static analysis rules)
- Directory listing of the root and key subdirectories

Build a map of:

- **What the project does** — its purpose in one or two sentences
- **Major subsystems** — the main areas of the codebase
- **Key data flows** — how data moves through the system
- **External dependencies** — databases, APIs, queues, third-party services
- **Build and test commands** — how to build, test, and run the project

### Pass 2: Deep code scan

The structural scan catches what is visible from directory names and config files.
The deep scan catches features and capabilities only visible in the code itself.

- Grep for feature flag constants — each flag often represents a distinct capability
- Scan frontend route definitions — each route group is a user-facing feature
- Scan API endpoint groups — each router file represents a domain area
- Look inside `src/features/`, `src/modules/`, `src/domains/`, or equivalent directories
- Scan for service classes, event handlers, job/worker definitions — background systems
- Check for domain-specific directories that don't map to obvious top-level names

The goal is the **complete list of topics** the wiki should cover.

### Exhaustive subsystem discovery

After both passes, walk every top-level source directory (and one level below). For each
directory that contains its own service, module, or feature, classify it:

- **Tier 1** — core subsystems most contributors will encounter → full dedicated page
- **Tier 2** — important but specialized → shorter dedicated page
- **Tier 3** — niche or thin wrapper → a paragraph in an "Other subsystems" page

Let the repo's actual structure determine coverage. Do not cap arbitrarily.

### Often-missed areas

Check for these after scanning the source tree:

- **Custom lint or analysis rules** — plugins that enforce project-specific conventions
- **Automation workflows** — CI/CD bots, scheduled jobs, code generation scripts
- **CLI or dev tools** — internal scripts in `scripts/`, `tools/`, or `bin/`
- **Test infrastructure** — custom fixtures, test harnesses beyond standard runners
- **Multi-language components** — a second language embedded in an otherwise single-language repo

### Survey output

Produce a **survey context document** — a compact summary shared with sub-agents:

- **Repo summary** — 3–5 sentences: what the project is, its tech stack, high-level structure
- **Architecture overview** — major components and how they connect
- **Discovered topics** — complete list of features, systems, apps, packages, and primitives
- **Key patterns** — coding conventions, error handling, testing patterns
- **Glossary seeds** — project-specific terms encountered during the scan
- **Directory-to-purpose map** — which source directories map to which topics

### Coverage cross-check

Before planning, reconcile two independent topic sources:

**Source A: Discovered topics.** Topics from Pass 1 and Pass 2, including cross-cutting
features that don't map to a single directory.

**Source B: Directory enumeration.** Run `ls` on every relevant source directory:
- `apps/` (or equivalent) — list every app directory
- Workspace packages — list every package directory
- Feature directory — list every subdirectory under `src/features/` or equivalent
- Top-level source directories containing service or module code

**Reconciliation:** For every item on either list, decide:
1. **Wiki page** — the item becomes a planned page
2. **Skip with reason** — explicitly excluded, with a specific reason (empty directory,
   deprecated, thin wrapper covered by parent page, etc.)

Silent omissions are not acceptable. Every non-trivial source directory needs a decision.

---

## 2. Plan the table of contents

Design the full page tree before writing any prose.

### Always-present pages

These appear in every wiki, in this order:

1. `overview/`
   - `index.md` — what the project does, who uses it, quick links
   - `architecture.md` — system architecture with Mermaid diagrams
   - `getting-started.md` — prerequisites, install, build, test, run
   - `glossary.md` — project-specific terms and domain vocabulary
2. `by-the-numbers.md` — codebase statistics snapshot
3. `lore.md` — timeline and history of the codebase
4. `how-to-contribute/`
   - `index.md` — work pickup, PR process, review expectations
   - `development-workflow.md` — branch, code, test, PR, merge cycle
   - `testing.md` — frameworks, patterns, how to run and cover
   - `debugging.md` — logs, common errors, troubleshooting runbook
   - `patterns-and-conventions.md` — error handling, coding style, cross-cutting concerns
   - `tooling.md` — build system, linters, code generators, CI tooling

### By the numbers

A `by-the-numbers.md` page giving a quantitative snapshot of the codebase. Start with
a "Data collected on [date]" note.

Sections:

- **Size** — lines of code by language (Mermaid horizontal bar chart), total source
  files vs test files vs config files, package count for monorepos
- **Activity** — commits per week/month trend, most actively changed directories in the
  last 90 days (churn hotspots)
- **Automation attribution** — percentage of commits with bot co-authorship. This is a
  lower bound on AI-assisted work; inline AI tools leave no trace in git history. Be
  transparent about what is counted.
- **Complexity** — average file size by directory, deepest import chains, exported
  symbols per package

Use `xychart-beta` (horizontal bar charts) for language breakdown. Do **not** use pie
charts. Use tables for file and directory lists.

**Never include individual contributor stats** — no top-committer lists, lines-per-person,
or leaderboards. The by-the-numbers page is about the codebase, not the people.

### Lore

A `lore.md` page that tells the story of how the codebase evolved. Narrative history,
not technical reference.

Every event, era, and milestone must include a date or month derived from git commit
timestamps, tag dates, and file creation dates.

Sections:

- **Eras** — 3–8 major phases, each with a short narrative and key event bullet points
- **Longest-standing features** — code that has survived the most refactors, still active
- **Deprecated features** — built, used, then removed or replaced; what replaced them
- **Major rewrites** — large changes touching many files; what existed before and what
  replaced it
- **Growth trajectory** — when packages and apps were added, contributor growth signals

When the "why" behind a change is unclear from commits, use natural hedging language
("appears to have been", "likely replaced due to"). No special formatting for speculation.

### Organizational lenses

Five lenses for organizing the codebase deep-dives. Use any combination based on what
the repo actually contains. At least one is required. The **features** lens is strongly
encouraged — it is the most intuitive entry point ("what does this thing do?").

| Concept | Default label | Also called | When to use |
|---------|---------------|-------------|-------------|
| Deployable units | `applications/` | `services/`, `apps/` | Repo ships multiple distinct runtimes |
| Internal building blocks | `systems/` | `modules/`, `subsystems/` | Components that don't map to a single app or package |
| Cross-cutting capabilities | `features/` | `capabilities/`, `workflows/` | User- or developer-visible things spanning multiple systems |
| Workspace packages | `packages/` | `libraries/`, `crates/` | Monorepo with shared libraries worth individual docs |
| Foundational domain objects | `primitives/` | `core-concepts/`, `entities/` | Types or concepts appearing across 3+ systems |

**Choosing labels:** Mirror the repo's own vocabulary. If the repo has an `apps/` directory,
call the section `apps/`, not `applications/`.

**Placement rules:**
- Place each concept where the repo's structure suggests it belongs.
- The systems lens is for things with no natural home in apps or packages.
- Do not duplicate content across lenses — cross-link instead.

### Conditional sections

Include based on what the survey found. Skip any that don't apply.

- `api/` — if the repo exposes REST, GraphQL, WebSocket, or other APIs
- `deployment/` — if there is a non-trivial deployment process
- `security/` — if there are meaningful trust boundaries
- `background/` — design decisions, pitfalls, migration context
- `how-to-monitor/` — if the repo runs as a service with logging, metrics, or alerting
- `cleanup-opportunities/` — dead code, accumulated TODOs, oversized files, stale deps
- `fun-facts.md` — easter eggs, origin stories, oldest code, naming origins

### How to monitor

Only for repos that run as services. Sub-pages:

- `logging.md` — where logs go, how to query, log levels and conventions
- `metrics.md` — what is tracked, key SLIs/SLOs, dashboards, how to add metrics
- `tracing.md` — distributed tracing setup, span naming, how to instrument new paths
- `alerting.md` — what alerts exist, thresholds, escalation paths, noisy alerts

Skip any sub-page the repo has no infrastructure for. If only one sub-page has content,
use a single `how-to-monitor.md` instead of a directory.

### Cleanup opportunities

Only generate if the scan finds meaningful content:

- `dead-ends.md` — files, exports, or modules nothing imports
- `todos-and-fixmes.md` — accumulated TODO/FIXME/HACK comments with file locations
- `complexity-hotspots.md` — largest source files, deepest nesting, most complex functions
- `dependency-freshness.md` — outdated or unmaintained dependencies

Skip any sub-page with no findings. Collapse to a single file if only one has content.

### Maintainers

A top-level `maintainers.md` mapping subsystems to the people who know them.

Data sources:
- CODEOWNERS file (if it exists) — official ownership
- Git blame / git log — 2–3 most recent or frequent committers per directory

```markdown
| Subsystem | Official owners | Recent contributors | Last activity |
|-----------|-----------------|-------------------|---------------|
| Auth      | @alice          | alice, bob         | 2 weeks ago   |
| CLI       | @charlie        | charlie, eve       | 3 days ago    |
```

Skip this page for solo projects.

**Exclude bot accounts** from contributor lists — filter usernames ending in `[bot]`.

**Use the default branch** for contributor data (`git log origin/main -- <path>`),
not the current branch.

### Per-page active contributors

Each domain page (apps, systems, features, packages, primitives) includes an "Active
contributors" byline immediately after the heading, before the Purpose section:

```markdown
# Authentication

Active contributors: alice, bob

## Purpose
...
```

Derive names from CODEOWNERS merged with top 2–3 recent committers from git blame for
that subsystem's directory. Exclude bot accounts.

### Page ordering

```
1. overview/ (index, architecture, getting-started, glossary)
2. by-the-numbers.md
3. lore.md
4. fun-facts.md (if present)
5. how-to-contribute/
6. [organizational lenses]
7. [conditional sections: api, deployment, security, how-to-monitor, background, cleanup-opportunities]
8. reference/
9. maintainers.md (always last)
```

Every directory must contain an `index.md`. Maximum depth: 2 levels from any lens root.

### Naming rules

- Lowercase filenames with hyphens: `getting-started.md`, not `GettingStarted.md`
- No spaces, no uppercase

### Page title rules

- Concise noun phrases matching how the team refers to the thing
- Don't prepend directory paths: "CLI", not "apps/cli — CLI Architecture"
- Don't append generic suffixes: "Apps", not "Apps Overview"
- Don't repeat the parent section name
- Keep it short: 1–3 words

---

## 3. Generate pages (with sub-agent delegation)

Page generation uses the top-level agent for orchestration and foundation pages, then
delegates domain pages to sub-agents for depth and parallelism.

### Execution order

```
1. SURVEY (top-level)
   Structural scan + deep code scan
   → survey_context document

2. PLAN (top-level)
   Decide lenses, list all pages, mark criticality
   → page_plan

3. FOUNDATION PAGES (top-level, sequential)
   Write: overview/*, how-to-contribute/patterns-and-conventions.md
   These establish shared vocabulary before sub-agents run.

4a. LENS PAGES (sub-agents, parallel)    4b. DATA PAGES (sub-agents, parallel)
    Critical pages: 1 agent each              by-the-numbers.md
    Normal pages: batched 3–5                 lore.md
                                              fun-facts.md

5. REMAINING PAGES (sub-agents, parallel)
   how-to-contribute/ (remaining pages)
   Conditional sections (api, deployment, security, how-to-monitor, background,
     cleanup-opportunities)
   reference/ + maintainers.md

6. ASSEMBLY (top-level)
   Cross-link audit, .wiki-meta.json
```

### Planning

After the survey, the top-level agent produces a **page plan** for every page:

- **Path** — e.g., `apps/cli/index.md`
- **Title** — the page heading
- **Criticality** — `critical` (dedicated sub-agent) or `normal` (batched with related pages)
- **Content brief** — 2–3 sentences describing what to cover and which code paths to read
- **Relevant source paths** — specific files and directories for the sub-agent to read
- **Related pages** — titles, paths, and one-line summaries of other pages, so the agent
  knows what to link to instead of re-explaining

Critical pages are those covering apps, packages, or features with large codebases, high
churn, or central architectural roles. Sub-agents for critical pages explore and decide
whether sub-pages are warranted — the top-level agent does not pre-plan sub-pages for them.

Normal pages are batched 3–5 per sub-agent, grouped by relatedness.

### Foundation pages (written first, by top-level agent)

1. `overview/index.md`
2. `overview/architecture.md`
3. `overview/getting-started.md`
4. `overview/glossary.md`
5. `how-to-contribute/patterns-and-conventions.md`

### Sub-agent prompt template

```
You are writing wiki page(s) for [repo].

## Shared context
[survey_context document — compact repo overview, architecture, key patterns, glossary]

## Your assignment
Pages: [list of pages this agent is responsible for]
Criticality: [critical or normal]
Content brief: [2–3 sentences per page describing what to cover]
Relevant source paths: [specific files/directories to read]

## Related pages (link to these, don't duplicate their content)
- [path]: "[one-line summary]"
- ...

## Rules
- Follow the page template (sections 3a–3e in this skill)
- Maximum nesting: 2 levels (section/page.md)
- Critical pages: explore the code and create sub-pages if the topic has clearly
  distinct sub-areas. Write both index.md and sub-pages.
- Normal pages: single files unless complexity demands splitting
- Use Mermaid diagrams when they help explain data flows or component relationships
- Cross-link to related pages instead of re-explaining their content
- Write output to [wiki_dir]
```

Data pages (`by-the-numbers.md`, `lore.md`, `fun-facts.md`) run in parallel with lens
pages since they only need git history and source file structure.

### Assembly

After all pages complete, the top-level agent:

- Audits cross-links (fix broken references, add missing links)
- Writes `.wiki-meta.json` with final page list and ordering
- Verifies all directories have `index.md` files

---

## 4. Page template

Each domain page follows this structure. Skip any section that doesn't apply.

### 4a. Read the relevant code

Open and read the actual source files. Do not guess or hallucinate file contents. If a
file is too large, read the parts that matter for the current section.

### 4b. Write prose

Each domain page includes these sections:

0. **Active contributors** — one-line byline after the heading (see Section 2)
1. **Purpose** — what this subsystem does, in 2–3 sentences
2. **Directory layout** — a file tree showing the key files and folders
3. **Key abstractions** — table of the most important types (classes, interfaces, structs,
   functions) with file path and a one-line description
4. **How it works** — main data/control flow, with a Mermaid diagram if 3+ components
   are involved
5. **Integration points** — what it imports, what calls it, what events it emits or consumes
6. **Entry points for modification** — 2–3 sentences telling a developer where to start if
   they need to change or extend this subsystem

Let the complexity of the subsystem determine page length. A thin wrapper may only need
sections 1, 3, and 5. A complex subsystem may need all six with multiple diagrams.

### 4c. Mermaid diagrams

Use diagrams to illustrate:

- **Architecture** — system components and how they connect
- **Data flows** — request lifecycle, event pipelines, processing stages
- **State machines** — auth flows, order states, build pipelines

Guidelines:

- Use `graph TD` or `graph LR` for architecture and flow diagrams
- Use `sequenceDiagram` for request/response flows between services
- Use `stateDiagram-v2` for state machines
- Keep diagrams focused: 5–15 nodes maximum; split larger ones into multiples
- Label edges with the action or data being passed
- Use subgraphs to group related components
- Do not use `pie` charts
- Do not add diagrams to every page — they should explain something hard to describe in words

### 4d. File references

Each domain page must include a **"Key source files"** table:

```markdown
| File | Purpose |
|------|---------|
| `src/auth/middleware.ts` | Validates tokens, attaches user to request |
| `src/auth/token-service.ts` | Token creation, refresh, and revocation |
```

Reference every file mentioned in prose. When mentioning a class, interface, function,
or type, include its file path in backticks on first mention.

### 4e. Cross-links

Link between pages using relative markdown links:

```markdown
For details on how the auth middleware integrates with the API layer,
see [API authentication](../api/authentication.md).
```

Each page should link to at least one other page so readers can navigate without the sidebar.

### 4f. Fun facts content

Pick 3–5 topics where the repo has something genuinely interesting to say:

- **Oldest surviving code** — the oldest file or function via git blame
- **Dependency archaeology** — the oldest dependency still in use
- **Naming origins** — why the project or its tools are named what they are
- **TODO count** — how many TODO/FIXME/HACK comments exist; what is the oldest one
- **The longest file** — which source file has the most lines

Do not force all of these into every wiki. If nothing stands out, skip `fun-facts.md`.

---

## 5. Write the meta file

After all pages are generated, create `.wiki-meta.json` in the wiki root:

```json
{
  "generatedAt": "<ISO timestamp>",
  "repoPath": "<absolute path to the documented repo>",
  "pageCount": 42,
  "topLevelSections": ["overview", "by-the-numbers", "lore", "how-to-contribute", "..."],
  "pageOrder": [
    "overview/index.md",
    "overview/architecture.md",
    "overview/getting-started.md",
    "overview/glossary.md",
    "by-the-numbers.md",
    "lore.md",
    "fun-facts.md",
    "how-to-contribute/index.md",
    "how-to-contribute/development-workflow.md",
    "how-to-contribute/testing.md",
    "how-to-contribute/debugging.md",
    "how-to-contribute/patterns-and-conventions.md",
    "how-to-contribute/tooling.md",
    "..."
  ]
}
```

List every `.md` file in the wiki directory. The order must match the page ordering
defined in Section 2. The `pageOrder` array controls sidebar display order — without it,
pages sort alphabetically.

---

## 6. Completion

After generating all pages, tell the user:

```
Wiki complete. Output in <path>/wiki/

  overview/          — project overview, architecture, getting started, glossary
  by-the-numbers.md  — codebase statistics
  lore.md            — history and eras
  how-to-contribute/ — development workflow, testing, patterns
  [lens sections]    — deep dives by app / system / feature / package / primitive
  [conditional]      — api, deployment, security, monitoring, background, cleanup
  reference/         — configuration, data models, dependencies
  maintainers.md     — subsystem ownership

  Total: N pages across M sections
```

---

## Content principles

### Progressive disclosure

Start every page with a 1–3 sentence summary of what it covers. Follow with an overview
section explaining the main concepts. Put implementation details and edge cases later.

A reader skimming the first paragraph of each page should get a useful overview of the
entire system.

### Page size

Keep individual pages under 500KB. If a page approaches this limit, split it into sub-pages.

### Human writing

Write documentation that reads like a person wrote it.

1. **Cut inflated significance.** State what the thing does. Do not write "serves as a
   testament to," "pivotal role in the evolving landscape," or "setting the stage for."

2. **Cut promotional language.** Do not write "boasts," "vibrant," "rich," "profound,"
   "showcasing," "commitment to," "groundbreaking," or "breathtaking."

3. **No superficial -ing analyses.** Do not tack "highlighting," "ensuring," "reflecting,"
   or "contributing to" onto sentences to add fake depth.

4. **Avoid AI vocabulary.** These words appear far more often in AI-generated text:
   additionally, crucial, delve, emphasizing, enduring, enhance, fostering, garner,
   interplay, intricate/intricacies, landscape (abstract), pivotal, showcase, tapestry
   (abstract), testament, underscore (verb), vibrant. Replace with plainer alternatives.

5. **No rule of three.** If there are two things, list two. If there are four, list four.

6. **No copula avoidance.** Write "X is Y" not "X serves as Y," "X stands as Y,"
   "X represents Y," or "X features Y."

7. **No negative parallelisms.** Avoid "It's not just X, it's Y" and "Not only X but Y."

8. **Sentence case in headings.** "Getting started with authentication," not
   "Getting Started With Authentication."

9. **Cut filler.** "to" not "in order to"; "because" not "due to the fact that"; drop
   "it is important to note that" entirely.

10. **Be specific.** Replace "several components" with actual component names. Replace
    "various configurations" with actual config options.

11. **Minimal em dashes.** Use commas or periods instead in most cases.

12. **No chatbot artifacts.** Never write "I hope this helps," "Let me know if,"
    "Here is an overview of," "Certainly!", or "Great question!"

### Concrete file references

Every factual claim about the code should point to a source file. Do not say "the system
handles authentication" without saying where. If you cannot find the file, say so:
"The retry logic is referenced in `config.ts` but the implementation was not found."

---

## File structure reference

```
wiki/
├── .wiki-meta.json

# Always present
├── overview/
│   ├── index.md
│   ├── architecture.md
│   ├── getting-started.md
│   └── glossary.md
├── by-the-numbers.md
├── lore.md
├── fun-facts.md               (optional)
├── how-to-contribute/
│   ├── index.md
│   ├── development-workflow.md
│   ├── testing.md
│   ├── debugging.md
│   ├── patterns-and-conventions.md
│   └── tooling.md

# Organizational lenses (at least one required, labels mirror repo vocabulary)
├── <apps|services|applications>/
│   ├── index.md
│   ├── <simple-app>.md
│   └── <complex-app>/
│       ├── index.md
│       └── <sub-topic>.md
├── <systems|modules|subsystems>/
│   └── ...
├── <features|capabilities|workflows>/
│   └── ...
├── <packages|libraries|crates>/
│   └── ...
├── <primitives|core-concepts|entities>/
│   └── ...

# Conditional sections
├── api/
├── deployment.md              (or deployment/)
├── security.md                (or security/)
├── how-to-monitor/
│   ├── index.md
│   ├── logging.md
│   ├── metrics.md
│   ├── tracing.md
│   └── alerting.md
├── background/
├── cleanup-opportunities/
│   ├── index.md
│   ├── dead-ends.md
│   ├── todos-and-fixmes.md
│   ├── complexity-hotspots.md
│   └── dependency-freshness.md

# Always present (bottom)
├── reference/
│   ├── index.md
│   ├── configuration.md
│   ├── data-models.md
│   └── dependencies.md
└── maintainers.md             (conditional, always last)
```

Rules:
- Every `.md` file starts with a level-1 heading (`# Title`)
- Every directory contains an `index.md`
- Lowercase filenames with hyphens
- Maximum depth: 2 levels from any lens root
- Maximum 200 pages per run — prioritize the most important subsystems if larger
- The four `overview/` pages are always single files, never directories
