import re


# ==========================================
# SIFT SCANNER - PHASE 1
# Scanner + Tokenization + Symbol Table
# ==========================================

class SiftScanner:

    # 22 Reserved Keywords
    KEYWORDS = {
        "analysis", "end", "load", "from", "with",
        "let", "keep", "where", "sort", "by",
        "asc", "desc", "show", "plot", "bar",
        "line", "if", "then", "otherwise", "done",
        "number", "text"
    }

    # Operators (longest first)
    OPERATORS = [
        "==", "!=", "<=", ">=",
        "=", "+", "-", "*", "/",
        "<", ">"
    ]

    # Delimiters
    DELIMITERS = ["(", ")", ",", "."]

    # Regular Expressions
    IDENTIFIER_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
    NUMBER_PATTERN = re.compile(r"[0-9]+(?:\.[0-9]+)?")

    def __init__(self):
        self.tokens = []
        self.symbol_table = {}
        self.errors = []

    # Add a token
    def add_token(self, token_type, line, lexeme):
        self.tokens.append({
            "type": token_type,
            "line": line,
            "lexeme": lexeme
        })

    # Add an error
    def add_error(self, line, message):
        self.errors.append({
            "line": line,
            "message": message
        })

    # Scan the source code
    def scan(self, source):

        self.tokens = []
        self.symbol_table = {}
        self.errors = []

        lines = source.splitlines()

        for line_number, line in enumerate(lines, start=1):
            self.scan_line(line, line_number)

        return self.tokens

    # Scan one line
    def scan_line(self, line, line_number):

        i = 0
        length = len(line)

        while i < length:

            char = line[i]

            # Skip spaces and tabs
            if char.isspace():
                i += 1
                continue

            # Comments
            if char == "#":
                break

            # Text
            if char == '"':
                start = i
                i += 1

                while i < length and line[i] != '"':
                    i += 1

                if i >= length:
                    self.add_error(
                        line_number,
                        "Unclosed text: missing closing double quote"
                    )
                    break

                lexeme = line[start:i + 1]

                self.add_token(
                    "TEXT",
                    line_number,
                    lexeme
                )

                i += 1
                continue

            # Number and malformed number
            if char.isdigit():

                start = i

                while i < length and (
                    line[i].isalnum()
                    or line[i] in "._"
                ):
                    i += 1

                lexeme = line[start:i]

                if self.NUMBER_PATTERN.fullmatch(lexeme):

                    integer_part = lexeme.split(".")[0]
                    decimal_part = (
                        lexeme.split(".")[1]
                        if "." in lexeme else ""
                    )

                    if (
                        len(integer_part) > 10
                        or len(decimal_part) > 10
                    ):
                        self.add_error(
                            line_number,
                            f"Malformed number: {lexeme}"
                        )
                    else:
                        self.add_token(
                            "NUMBER",
                            line_number,
                            lexeme
                        )

                else:
                    self.add_error(
                        line_number,
                        f"Malformed number: {lexeme}"
                    )

                continue

            # Identifier or Keyword
            if char.isascii() and char.isalpha():

                match = self.IDENTIFIER_PATTERN.match(
                    line[i:]
                )

                lexeme = match.group()
                normalized = lexeme.lower()

                i += len(lexeme)

                if len(lexeme) > 16:

                    self.add_error(
                        line_number,
                        f"Long identifier: {lexeme} "
                        "(maximum 16 characters)"
                    )

                elif normalized in self.KEYWORDS:

                    self.add_token(
                        "KEYWORD",
                        line_number,
                        normalized
                    )

                else:

                    self.add_token(
                        "IDENTIFIER",
                        line_number,
                        normalized
                    )

                    # Store first appearance only
                    if normalized not in self.symbol_table:
                        self.symbol_table[normalized] = line_number

                continue

            # Operators
            operator_found = False

            for operator in self.OPERATORS:

                if line.startswith(operator, i):

                    self.add_token(
                        "OPERATOR",
                        line_number,
                        operator
                    )

                    i += len(operator)
                    operator_found = True
                    break

            if operator_found:
                continue

            # Delimiters
            if char in self.DELIMITERS:

                self.add_token(
                    "DELIMITER",
                    line_number,
                    char
                )

                i += 1
                continue

            # Unknown symbol
            self.add_error(
                line_number,
                f"Unknown symbol: {char}"
            )

            i += 1

    # Print token list
    def print_tokens(self):

        print("\n========== TOKEN LIST ==========")

        for token in self.tokens:

            print(
                f"<{token['type']}, "
                f"{token['line']}, "
                f"{token['lexeme']}>"
            )

        print("\nTotal number of tokens:", len(self.tokens))

    # Print symbol table
    def print_symbol_table(self):

        print("\n========== SYMBOL TABLE ==========")

        print(f"{'Identifier':<20} {'First Line'}")
        print("-" * 35)

        for name, line in self.symbol_table.items():

            print(f"{name:<20} {line}")

        print("Total identifiers:", len(self.symbol_table))

    # Print lexical errors
    def print_errors(self):

        print("\n========== LEXICAL ERRORS ==========")

        if not self.errors:
            print("No lexical errors found.")

        else:
            for error in self.errors:

                print(
                    f"Line {error['line']}: "
                    f"{error['message']}"
                )

        print("Total lexical errors:", len(self.errors))


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    print("===================================")
    print("       SIFT SCANNER - PHASE 1")
    print("===================================")

    filename = input(
        "\nEnter Sift file name (default: program.sift): "
    ).strip()

    if not filename:
        filename = "program.sift"

    try:
        with open(filename, "r", encoding="utf-8") as file:
            source_code = file.read()

    except FileNotFoundError:
        print("\nError: File not found:", filename)
        print("Please create the Sift program file first.")
        return

    scanner = SiftScanner()

    scanner.scan(source_code)

    scanner.print_tokens()
    scanner.print_symbol_table()
    scanner.print_errors()


if __name__ == "__main__":
    main()