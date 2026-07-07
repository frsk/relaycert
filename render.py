#!/usr/bin/env python3
import argparse
import sys

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined, UndefinedError, TemplateNotFound


def render_template(template_path, context):
    """Render a Jinja2 template file against a context dict.

    Raises jinja2.TemplateNotFound if the template file doesn't exist, and
    jinja2.UndefinedError if a variable without a `| default(...)` is missing
    from the context.
    """
    template_dir = "." if "/" not in template_path else template_path.rsplit("/", 1)[0]
    template_name = template_path.rsplit("/", 1)[-1]

    env = Environment(loader=FileSystemLoader(template_dir), undefined=StrictUndefined)
    template = env.get_template(template_name)
    return template.render(**context)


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

    try:
        rendered = render_template(args.template, context)
    except TemplateNotFound:
        sys.exit(f"Template file not found: {args.template}")
    except UndefinedError as e:
        sys.exit(f"Missing required variable in config: {e}")

    if args.output:
        with open(args.output, "w") as f:
            f.write(rendered)
    else:
        print(rendered)


if __name__ == "__main__":
    main()
