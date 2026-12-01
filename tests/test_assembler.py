import unittest

from hackasm import Assembler, AssemblyError


class AssemblerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.assembler = Assembler()

    def test_numeric_addresses_include_both_boundaries(self) -> None:
        source = "@0\n@00042\n@32767\n"
        self.assertEqual(self.assembler.assemble(source), [
            "0000000000000000", "0000000000101010", "0111111111111111",
        ])

    def test_predefined_symbols(self) -> None:
        source = "\n".join([
            *(f"@R{index}" for index in range(16)),
            "@SP", "@LCL", "@ARG", "@THIS", "@THAT", "@SCREEN", "@KBD",
        ])
        addresses = [*range(16), 0, 1, 2, 3, 4, 16384, 24576]
        self.assertEqual(self.assembler.assemble(source), [f"{address:016b}" for address in addresses])

    def test_c_instruction_forms(self) -> None:
        cases = {
            "D": "1110001100000000",
            "D=A": "1110110000010000",
            "D;JGT": "1110001100000001",
            "AMD=D|M;JLE": "1111010101111110",
            "MD=D-1": "1110001110011000",
            "DM=D-1": "1110001110011000",
            "AM=M+1": "1111110111101000",
            "AD=D&A;JGE": "1110000000110011",
            "A=!A;JLT": "1110110001100100",
            "M=-M;JNE": "1111110011001101",
            "0;JMP": "1110101010000111",
            "D;JEQ": "1110001100000010",
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(self.assembler.assemble(source), [expected])

    def test_two_passes_resolve_forward_labels_and_repeated_variables(self) -> None:
        source = """
            // Сохраняем число в первой переменной.
            @3
            D = A
            @item.$:1
            M = D // RAM[16] = 3
            @DONE
            0 ; JMP
            (DONE)
            (ALIAS)
            @count
            @item.$:1
            @ALIAS
            @DONE
        """
        self.assertEqual(self.assembler.assemble(source), [
            "0000000000000011", "1110110000010000", "0000000000010000",
            "1110001100001000", "0000000000000110", "1110101010000111",
            "0000000000010001", "0000000000010000", "0000000000000110",
            "0000000000000110",
        ])

    def test_symbols_are_case_sensitive_and_reset_for_each_program(self) -> None:
        self.assertEqual(self.assembler.assemble("@tmp\n@Tmp"), [
            "0000000000010000", "0000000000010001",
        ])
        self.assertEqual(self.assembler.assemble("@Tmp"), ["0000000000010000"])

    def test_empty_and_comment_only_source(self) -> None:
        self.assertEqual(self.assembler.assemble(""), [])
        self.assertEqual(self.assembler.assemble("\r\n\t // комментарий\r\n"), [])

    def test_invalid_source_reports_physical_line_number(self) -> None:
        cases = {
            "@32768": "address must be in 0..32767",
            "@" + "9" * 5000: "address must be in 0..32767",
            "@-1": "invalid A-instruction operand",
            "@42name": "invalid A-instruction operand",
            "@": "invalid A-instruction operand",
            "(1LOOP)": "invalid label",
            "(LOOP": "invalid label",
            "(R0)": "already defined",
            "D=": "invalid C-instruction",
            "D;": "invalid C-instruction",
            "D=A=1": "invalid C-instruction",
            "D;JMP;JNE": "invalid C-instruction",
            "D=Q": "unknown comp",
            "X=D": "unknown dest",
            "DD=M": "unknown dest",
            "D;JXX": "unknown jump",
        }
        for source, message in cases.items():
            with self.subTest(source=source[:30]):
                with self.assertRaises(AssemblyError) as caught:
                    self.assembler.assemble(f"@0\n// comment\n\n{source}\n")
                self.assertEqual(caught.exception.line, 4)
                self.assertIn(message, str(caught.exception))

    def test_duplicate_label_is_reported_at_second_definition(self) -> None:
        with self.assertRaisesRegex(AssemblyError, "^3: symbol 'LOOP' is already defined$"):
            self.assembler.assemble("(LOOP)\n@0\n(LOOP)")

    def test_rom_capacity(self) -> None:
        source = "@0\n" * 32768
        self.assertEqual(len(self.assembler.assemble(source)), 32768)
        with self.assertRaisesRegex(AssemblyError, "^32769: program exceeds ROM capacity$"):
            self.assembler.assemble(source + "@0\n")
        with self.assertRaisesRegex(AssemblyError, "^32769: label address exceeds ROM capacity$"):
            self.assembler.assemble(source + "(END)\n")

    def test_variables_cannot_overlap_screen_memory(self) -> None:
        source = "".join(f"@var{index}\n" for index in range(16384 - 16))
        self.assertEqual(self.assembler.assemble(source)[-1], "0011111111111111")
        with self.assertRaisesRegex(AssemblyError, "no RAM addresses left for variables"):
            self.assembler.assemble(source + "@overflow\n")
