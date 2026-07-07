# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Structure
- `template.mobileconfig.j2` — Jinja2 template for an Apple `.mobileconfig` profile (Managed Relay + PKCS#12 certificate payload).
- `render.py` — renders `template.mobileconfig.j2` (or any Jinja2 template) against a YAML config. Usage: `python3 render.py <template.j2> <config.yaml> [-o output_file]`; prints to STDOUT if `-o` is omitted.
- `config.example.yaml` — example YAML config for `render.py`, showing the required fields and the optional fields with their template defaults commented out.

## Design Decisions
- `render.py` uses Jinja2's `StrictUndefined`: any template variable without a config value and without a `| default(...)` in the template raises a clear error (e.g. missing `relay_url` or `certificate_payload`).
- Exception: `fqdn` and `subdomain` are not defaulted by `render.py` and not required. The template wraps `MatchFQDNs` in `{% if fqdn is defined %}` and `MatchDomains` in `{% if subdomain is defined %}`, so omitting either from the config drops that key entirely instead of rendering an empty `<array/>`. Do not add a `setdefault(...)` for either in `render.py` — it would make the variable always "defined" and break the conditional. (`MatchDomains` used to always render two hardcoded domains — it's now driven entirely by `subdomain`.)
- `certificate_payload` is passed through as-is; the YAML config is expected to already contain the base64-encoded PKCS#12 data (no file-reading/encoding is done by the script).
- Dependencies (`jinja2`, `pyyaml`) are assumed to be installed separately (no bundled requirements.txt or inline script metadata).

## Behavioral Rules
1. **Never Assume:** If a requirement is ambiguous, ask for clarification before writing code.
2. **Plan before implementing:** For any feature request or non-trivial change, present a plan and wait for explicit confirmation before writing or modifying any code.
3. **Minimal Changes:** Only touch files absolutely necessary to solve the active task.
4. **Surface Trade-offs:** If there are multiple ways to implement a feature, briefly explain the pros/cons before proceeding.
5. **Learn from Mistakes:** If a bug requires heavy debugging, document the root cause and add the fix to this file.
6. **Keep CLAUDE.md current:** After every non-trivial change to the codebase, update this file to reflect the new state — file structure, design decisions, and any lessons learned. If a change modifies something already documented here (e.g. a file description, a design decision, a known pitfall), update that entry in place rather than appending a duplicate.
7. **Commit after changes:** After completing a task (including the CLAUDE.md update), make a single-line git commit using [Conventional Commits](https://www.conventionalcommits.org/) format: `type(scope): description` — e.g. `feat(departures): add 30s auto-refresh`. No multi-line bodies.
