#!/usr/bin/env python3
import argparse
import base64
import json
import secrets
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

import yaml
from jinja2 import TemplateNotFound, UndefinedError

from render import render_template

TEMPLATE_PATH = "template.mobileconfig.j2"


def issue_certificate(email, ttl):
    result = subprocess.run(
        [
            "vault", "write", "-format=json", "mtls/issue/personal",
            f"common_name={email}",
            f"ttl={ttl}",
            f"alt_names={email}",
            "format=pem_bundle",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        sys.exit(f"vault command failed:\n{result.stderr}")

    try:
        data = json.loads(result.stdout)["data"]
    except (json.JSONDecodeError, KeyError) as e:
        sys.exit(f"Failed to parse vault output: {e}")

    try:
        certificate = data["certificate"]
        private_key = data["private_key"]
        expiration = int(data["expiration"])
    except KeyError as e:
        sys.exit(f"Vault response missing expected field: {e}")

    ca_chain = data.get("ca_chain") or [data["issuing_ca"]]
    return certificate, private_key, ca_chain, expiration


def build_pkcs12(certificate, private_key, ca_chain, friendly_name):
    password = secrets.token_urlsafe(16)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        cert_path = tmpdir / "cert.pem"
        key_path = tmpdir / "key.pem"
        chain_path = tmpdir / "chain.pem"
        p12_path = tmpdir / "cert.p12"

        cert_path.write_text(certificate)
        key_path.write_text(private_key)
        chain_path.write_text("\n".join(ca_chain))

        result = subprocess.run(
            [
                "openssl", "pkcs12", "-export", "-legacy",
                "-out", str(p12_path),
                "-inkey", str(key_path),
                "-in", str(cert_path),
                "-certfile", str(chain_path),
                "-passout", f"pass:{password}",
                "-name", friendly_name,
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            sys.exit(f"openssl pkcs12 export failed:\n{result.stderr}")

        p12_bytes = p12_path.read_bytes()

    return p12_bytes, password


def sanitize_filename(email):
    return "".join(c if c.isalnum() or c in ".-" else "_" for c in email)


def main():
    parser = argparse.ArgumentParser(description="Issue a certificate via vault and render a mobileconfig profile.")
    parser.add_argument("--email", required=True, help="Email address for the certificate (common_name/alt_names)")
    parser.add_argument("--ttl", default="24h", help="Certificate TTL passed to vault (default: 24h)")
    parser.add_argument("--config", default="config.yaml", help="Path to the static YAML config (default: config.yaml)")
    parser.add_argument("--output-dir", default=".", help="Directory to write the .mobileconfig file to (default: .)")
    args = parser.parse_args()

    try:
        with open(args.config, "r") as f:
            context = yaml.safe_load(f) or {}
    except FileNotFoundError:
        sys.exit(f"Config file not found: {args.config}")
    except yaml.YAMLError as e:
        sys.exit(f"Failed to parse YAML config: {e}")

    certificate, private_key, ca_chain, expiration = issue_certificate(args.email, args.ttl)
    p12_bytes, password = build_pkcs12(certificate, private_key, ca_chain, args.email)

    context["certificate_payload"] = base64.b64encode(p12_bytes).decode("ascii")
    context["payload_identifier"] = str(uuid.uuid4())
    context["certificate_uuid"] = str(uuid.uuid4())
    context["payload_uuid"] = str(uuid.uuid4())
    context["removal_date"] = datetime.fromtimestamp(expiration, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    try:
        rendered = render_template(TEMPLATE_PATH, context)
    except TemplateNotFound:
        sys.exit(f"Template file not found: {TEMPLATE_PATH}")
    except UndefinedError as e:
        sys.exit(f"Missing required variable in config: {e}")

    timestamp = datetime.now(tz=timezone.utc).strftime("%Y%m%d%H%M")
    stem = f"{timestamp}_{sanitize_filename(args.email)}"
    output_path = Path(args.output_dir) / f"{stem}.mobileconfig"
    p12_path = Path(args.output_dir) / f"{stem}.p12"
    output_path.write_text(rendered)
    p12_path.write_bytes(p12_bytes)

    print(f"Wrote {output_path}", file=sys.stderr)
    print(f"Wrote {p12_path}", file=sys.stderr)
    print(f"PKCS12 password: {password}", file=sys.stderr)


if __name__ == "__main__":
    main()
