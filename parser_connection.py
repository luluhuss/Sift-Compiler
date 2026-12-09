from scanner import SiftScanner


def scanner_to_parser_tokens(source):
    scanner = SiftScanner()
    scanner.scan(source)

    if scanner.errors:
        return None, scanner.errors

    parser_tokens = []

    for token in scanner.tokens:
        token_type = token["type"]
        lexeme = token["lexeme"]
        line = token["line"]

        if token_type == "KEYWORD":
            if lexeme == "number":
                symbol = "NUMBER_T"
            elif lexeme == "text":
                symbol = "TEXT_T"
            else:
                symbol = lexeme.upper()

        elif token_type == "IDENTIFIER":
            symbol = "ID"

        elif token_type == "NUMBER":
            symbol = "NUMLIT"

        elif token_type == "TEXT":
            symbol = "STRLIT"

        elif token_type == "OPERATOR":
            if lexeme == "=":
                symbol = "ASSIGN"
            elif lexeme in ("==", "!=", "<", ">", "<=", ">="):
                symbol = "RELOP"
            else:
                symbol = lexeme

        elif token_type == "DELIMITER":
            symbol = lexeme

        else:
            continue

        parser_tokens.append({
            "type": symbol,
            "lexeme": lexeme,
            "line": line
        })

    last_line = parser_tokens[-1]["line"] if parser_tokens else 1

    parser_tokens.append({
        "type": "$",
        "lexeme": "$",
        "line": last_line
    })

    return parser_tokens, []


if __name__ == "__main__":
    source = """analysis
report
show "hello"
end"""



    tokens, errors = scanner_to_parser_tokens(source)

    if errors:
        print("Lexical Errors:", errors)
    else:
        print("Tokens sent to Parser:")

        for token in tokens:
            print(token)