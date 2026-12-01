import argparse
import sys
from pathlib import Path

from . import Assembler, AssemblyError


def main(argv: list[str] | None = None) -> int:
    cli = argparse.ArgumentParser(description="Assemble a Hack .asm file into .hack machine code.")
    cli.add_argument("source", type=Path, help="input .asm file")
    cli.add_argument("-o", "--output", type=Path, help="output path (default: source with .hack suffix)")
    args = cli.parse_args(argv)

    source = args.source
    if source.suffix.lower() != ".asm":
        cli.error("source path must end in .asm")
    output = args.output if args.output is not None else source.with_suffix(".hack")
    try:
        if output.exists() and source.samefile(output):
            cli.error("input and output must be different files")
        words = Assembler().assemble(source.read_text(encoding="utf-8-sig"))
        output.write_text("".join(f"{word}\n" for word in words), encoding="ascii", newline="\n")
    except AssemblyError as error:
        print(f"Error: {source}:{error}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
