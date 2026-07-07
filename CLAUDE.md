# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Structure
- `template.mobileconfig.j2` — Jinja2 template for an Apple `.mobileconfig` profile (Managed Relay + PKCS#12 certificate payload).
- `render.py` — CLI that renders `template.mobileconfig.j2` (or any Jinja2 template) against a YAML config. Usage: `python3 render.py <template.j2> <config.yaml> [-o output_file]`; prints to STDOUT if `-o` is omitted. Also exposes `render_template(template_path, context) -> str` (raises `jinja2.TemplateNotFound` / `jinja2.UndefinedError`), imported by `issue.py` so both scripts share one Jinja setup.
- `config.example.yaml` — example YAML config, showing the required fields and the optional fields with their template defaults commented out.
- `config.yaml` — real static config for `issue.py` (currently a placeholder copy of `config.example.yaml` minus the per-run-generated fields — needs real values filled in). Holds everything except `certificate_payload`, `payload_identifier`, `certificate_uuid`, `payload_uuid`, which `issue.py` generates fresh each run.
- `issue.py` — issues a client certificate from Vault and produces a ready-to-install `.mobileconfig`. Usage: `python3 issue.py --email <email> [--ttl 24h] [--config config.yaml] [--output-dir .]`. Writes `<sanitized-email>.mobileconfig` to `--output-dir` and prints the PKCS12 password (and output path) to stderr — the password is not stored anywhere else, so capture it from the run.

## Design Decisions
- `render.py` uses Jinja2's `StrictUndefined`: any template variable without a config value and without a `| default(...)` in the template raises a clear error (e.g. missing `relay_url` or `certificate_payload`).
- Exception: `fqdn` and `subdomain` are not defaulted by `render.py`/`issue.py` and not required. The template wraps `MatchFQDNs` in `{% if fqdn is defined %}` and `MatchDomains` in `{% if subdomain is defined %}`, so omitting either from the config drops that key entirely instead of rendering an empty `<array/>`. Do not add a `setdefault(...)` for either — it would make the variable always "defined" and break the conditional. (`MatchDomains` used to always render two hardcoded domains — it's now driven entirely by `subdomain`.)
- `certificate_payload` is a base64-encoded PKCS#12 blob. `render.py` takes it as-is from the YAML config (BYO cert). `issue.py` instead builds it at runtime: it calls `vault write -format=json mtls/issue/personal common_name=<email> ttl=<ttl> alt_names=<email> format=pem_bundle`, gets PEM `certificate`/`private_key`/`ca_chain` (falling back to `issuing_ca` if `ca_chain` is absent) back, writes them to a `tempfile.TemporaryDirectory` (auto-cleaned), and shells out to `openssl pkcs12 -export` with a randomly generated password (`secrets.token_urlsafe`) to produce the `.p12`, which is then base64-encoded. The password is printed to stderr, not persisted — there is currently no way to recover a lost password short of re-issuing.
- `issue.py` generates fresh `uuid4()` values for `payload_identifier`, `certificate_uuid`, and `payload_uuid` on every run rather than reading them from config, so each issued profile gets unique payload/cert identifiers.
- Dependencies (`jinja2`, `pyyaml`) are assumed to be installed separately (no bundled requirements.txt or inline script metadata). `issue.py` additionally shells out to the `vault` and `openssl` CLIs, which must be installed and (for `vault`) authenticated against the right address (`VAULT_ADDR`/`VAULT_TOKEN` env vars) — `issue.py` does not manage vault auth itself.

## Behavioral Rules
1. **Never Assume:** If a requirement is ambiguous, ask for clarification before writing code.
2. **Plan before implementing:** For any feature request or non-trivial change, present a plan and wait for explicit confirmation before writing or modifying any code.
3. **Minimal Changes:** Only touch files absolutely necessary to solve the active task.
4. **Surface Trade-offs:** If there are multiple ways to implement a feature, briefly explain the pros/cons before proceeding.
5. **Learn from Mistakes:** If a bug requires heavy debugging, document the root cause and add the fix to this file.
6. **Keep CLAUDE.md current:** After every non-trivial change to the codebase, update this file to reflect the new state — file structure, design decisions, and any lessons learned. If a change modifies something already documented here (e.g. a file description, a design decision, a known pitfall), update that entry in place rather than appending a duplicate.
7. **Commit after changes:** After completing a task (including the CLAUDE.md update), make a single-line git commit using [Conventional Commits](https://www.conventionalcommits.org/) format: `type(scope): description` — e.g. `feat(departures): add 30s auto-refresh`. No multi-line bodies.
