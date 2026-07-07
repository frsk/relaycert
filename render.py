#!/usr/bin/env python3
import argparse
import sys

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined, UndefinedError, TemplateNotFound


def main():
    parser = argparse.ArgumentParser(description="Render a Jinja2 template with a YAML config.")
    parser.add_argument("template", help="Path to the Jinja2 template file")
    parser.add_argument("config", help="Path to the YAML config file")
    parser.add_argument("-o", "--output", help="Path to write rendered output (default: STDOUT)")
    args = parser.parse_args()

    try:
        with open(args.config, "r") as f:
            context = yaml.safe_load(f) or {}
    except FileNotFoundError:
        sys.exit(f"Config file not found: {args.config}")
    except yaml.YAMLError as e:
        sys.exit(f"Failed to parse YAML config: {e}")

    context.setdefault("fqdn", [])

    template_dir = "." if "/" not in args.template else args.template.rsplit("/", 1)[0]
    template_name = args.template.rsplit("/", 1)[-1]

    env = Environment(loader=FileSystemLoader(template_dir), undefined=StrictUndefined)

    try:
        template = env.get_template(template_name)
    except TemplateNotFound:
        sys.exit(f"Template file not found: {args.template}")

    try:
        rendered = template.render(**context)
    except UndefinedError as e:
        sys.exit(f"Missing required variable in config: {e}")

    if args.output:
        with open(args.output, "w") as f:
            f.write(rendered)
    else:
        print(rendered)


if __name__ == "__main__":
    main()
