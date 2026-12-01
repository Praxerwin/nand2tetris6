from .errors import AssemblyError
from .parser import Label


class SymbolTable:
    _screen_address = 16384

    def __init__(self) -> None:
        self._addresses = {f"R{index}": index for index in range(16)}
        self._addresses.update(
            SP=0, LCL=1, ARG=2, THIS=3, THAT=4, SCREEN=self._screen_address, KBD=24576
        )
        self._next_variable = 16

    def define_label(self, label: Label, address: int) -> None:
        if label.name in self._addresses:
            raise AssemblyError(label.line, f"symbol {label.name!r} is already defined")
        if address >= 32768:
            raise AssemblyError(label.line, "label address exceeds ROM capacity")
        self._addresses[label.name] = address

    def resolve(self, name: str, line: int) -> int:
        if name not in self._addresses:
            if self._next_variable == self._screen_address:
                raise AssemblyError(line, "no RAM addresses left for variables")
            self._addresses[name] = self._next_variable
            self._next_variable += 1
        return self._addresses[name]
