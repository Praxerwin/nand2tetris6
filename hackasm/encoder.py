from .errors import AssemblyError
from .parser import CInstruction


class Encoder:
    # Canonicalize register order while rejecting repeated registers.
    _dest = {
        name: bits for bits, name in enumerate(("", "M", "D", "DM", "A", "AM", "AD", "ADM"))
    }
    _jump = {
        name: bits for bits, name in enumerate(("", "JGT", "JEQ", "JGE", "JLT", "JNE", "JLE", "JMP"))
    }
    _comp = {
        "0": "0101010",
        "1": "0111111",
        "-1": "0111010",
        "D": "0001100",
        "A": "0110000",
        "!D": "0001101",
        "!A": "0110001",
        "-D": "0001111",
        "-A": "0110011",
        "D+1": "0011111",
        "A+1": "0110111",
        "D-1": "0001110",
        "A-1": "0110010",
        "D+A": "0000010",
        "D-A": "0010011",
        "A-D": "0000111",
        "D&A": "0000000",
        "D|A": "0010101",
        "M": "1110000",
        "!M": "1110001",
        "-M": "1110011",
        "M+1": "1110111",
        "M-1": "1110010",
        "D+M": "1000010",
        "D-M": "1010011",
        "M-D": "1000111",
        "D&M": "1000000",
        "D|M": "1010101",
    }

    @staticmethod
    def encode_a(address: int) -> str:
        return f"{address:016b}"

    def encode_c(self, instruction: CInstruction) -> str:
        if instruction.comp not in self._comp:
            raise AssemblyError(instruction.line, f"unknown comp {instruction.comp!r}")
        dest_registers = "".join(sorted(instruction.dest))
        if dest_registers not in self._dest:
            raise AssemblyError(instruction.line, f"unknown dest {instruction.dest!r}")
        if instruction.jump not in self._jump:
            raise AssemblyError(instruction.line, f"unknown jump {instruction.jump!r}")

        comp = self._comp[instruction.comp]
        dest = self._dest[dest_registers]
        jump = self._jump[instruction.jump]
        return f"111{comp}{dest:03b}{jump:03b}"
