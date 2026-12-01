class AssemblyError(ValueError):
    """An invalid instruction or address in the source program."""

    def __init__(self, line: int, message: str) -> None:
        super().__init__(f"{line}: {message}")
        self.line = line
