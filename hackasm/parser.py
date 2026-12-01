import re
from dataclasses import dataclass

from .errors import AssemblyError


@dataclass(frozen=True)
class AInstruction:
    line: int
    operand: int | str


@dataclass(frozen=True)
class CInstruction:
    line: int
    dest: str
    comp: str
    jump: str


@dataclass(frozen=True)
class Label:
    line: int
    name: str


class Parser:
    _symbol = re.compile(r"[A-Za-z_.$:][A-Za-z0-9_.$:]*")
    _decimal = re.compile(r"[0-9]+")
    _c_instruction = re.compile(r"(?:([^=;]+)=)?([^=;]+)(?:;([^=;]+))?")

    def parse(self, source: str) -> list[AInstruction | CInstruction | Label]:
        instructions = []
        for line, raw in enumerate(source.splitlines(), start=1):
            code = "".join(raw.partition("//")[0].split())
            if code:
                instructions.append(self._parse_line(code, line))
        return instructions

    def _parse_line(self, code: str, line: int) -> AInstruction | CInstruction | Label:
        if code.startswith("@"):
            operand = code[1:]
            if self._decimal.fullmatch(operand):
                digits = operand.lstrip("0") or "0"
                if len(digits) > 5 or int(digits) > 32767:
                    raise AssemblyError(line, "A-instruction address must be in 0..32767")
                return AInstruction(line, int(digits))
            if not self._symbol.fullmatch(operand):
                raise AssemblyError(line, f"invalid A-instruction operand {operand!r}")
            return AInstruction(line, operand)

        if code.startswith("("):
            name = code[1:-1]
            if not code.endswith(")") or not self._symbol.fullmatch(name):
                raise AssemblyError(line, f"invalid label {code!r}")
            return Label(line, name)

        match = self._c_instruction.fullmatch(code)
        if not match:
            raise AssemblyError(line, f"invalid C-instruction {code!r}")
        dest, comp, jump = match.groups(default="")
        return CInstruction(line, dest, comp, jump)
