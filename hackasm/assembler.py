from .encoder import Encoder
from .errors import AssemblyError
from .parser import AInstruction, Label, Parser
from .symbols import SymbolTable


class Assembler:
    """Translate Hack assembly into one 16-bit binary string per instruction."""

    def __init__(self) -> None:
        self._parser = Parser()
        self._encoder = Encoder()

    def assemble(self, source: str) -> list[str]:
        instructions = self._parser.parse(source)
        symbols = SymbolTable()

        rom_address = 0
        for instruction in instructions:
            if isinstance(instruction, Label):
                symbols.define_label(instruction, rom_address)
            else:
                if rom_address == 32768:
                    raise AssemblyError(instruction.line, "program exceeds ROM capacity")
                rom_address += 1

        words = []
        for instruction in instructions:
            if isinstance(instruction, AInstruction):
                address = instruction.operand
                if isinstance(address, str):
                    address = symbols.resolve(address, instruction.line)
                words.append(self._encoder.encode_a(address))
            elif not isinstance(instruction, Label):
                words.append(self._encoder.encode_c(instruction))
        return words
