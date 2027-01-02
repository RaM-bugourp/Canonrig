"""A small, useful greeting command with a stable output contract."""
import argparse


def greeting(name):
    name = name.strip()
    if not name or any(ord(char) < 32 or ord(char) == 127 for char in name):
        raise ValueError("name must be nonempty and contain no control characters")
    return f"Hello, {name}!"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="@@DIST@@")
    parser.add_argument("--name", default="world")
    args = parser.parse_args(argv)
    try:
        print(greeting(args.name))
    except ValueError as error:
        parser.error(str(error))
    return 0
