from contextlib import redirect_stdout
from io import StringIO

# The table file prints its details when it is imported, so hide that output here.
with redirect_stdout(StringIO()):
    from parser_tables import action_table, goto_table, productions

from parser_connection import scanner_to_parser_tokens


def parse_tokens(tokens):
    stack = [0]
    tree_stack = []
    trace = []
    position = 0
    step = 1

    while position < len(tokens):
        state = stack[-1]
        token = tokens[position]
        symbol = token["type"]
        action = action_table.get(state, {}).get(symbol)

        trace.append({
            "Step": step,
            "Stack": str(stack),
            "Input": " ".join(t["type"] for t in tokens[position:]),
            "Action": action if action else "error"
        })
        step += 1

        if action and action.startswith("shift"):
            next_state = int(action.split()[1])
            stack.append(symbol)
            stack.append(next_state)
            tree_stack.append({"name": token["lexeme"], "children": []})
            position += 1

        elif action and action.startswith("reduce"):
            rule_number = int(action.split()[1])
            lhs, rhs = productions[rule_number]
            children = []

            for _ in rhs:
                stack.pop()
                stack.pop()
                children.insert(0, tree_stack.pop())

            tree_stack.append({"name": lhs, "children": children})
            next_state = goto_table[stack[-1]][lhs]
            stack.append(lhs)
            stack.append(next_state)

        elif action == "accept":
            tree = tree_stack[-1] if tree_stack else None
            return {"success": True, "trace": trace, "tree": tree, "error": None}

        else:
            expected = sorted(action_table.get(state, {}).keys())
            expected_text = ", ".join(expected) if expected else "no valid token"
            error_message = (
                f"Line {token['line']}: I expected {expected_text}, "
                f"but found {token['lexeme']}."
            )
            return {"success": False, "trace": trace, "tree": None, "error": error_message}

    return {"success": False, "trace": trace, "tree": None,
            "error": "Syntax error: input ended before the parser accepted the program."}


def parse_source(source):
    tokens, errors = scanner_to_parser_tokens(source)
    if errors:
        messages = [f"Line {e['line']}: {e['message']}" for e in errors]
        return {"success": False, "trace": [], "tree": None,
                "error": "\n".join(messages)}
    return parse_tokens(tokens)


def print_tree(node, level=0):
    if node is None:
        return
    print("  " * level + node["name"])
    for child in node["children"]:
        print_tree(child, level + 1)


if __name__ == "__main__":
    source = '''analysis report
show "hello"
end'''
    result = parse_source(source)

    print("Trace Table:")
    print("Step | Stack | Input | Action")
    for row in result["trace"]:
        print(row["Step"], "|", row["Stack"], "|", row["Input"], "|", row["Action"])

    if result["success"]:
        print("\nParsing successful")
        print("Parse Tree:")
        print_tree(result["tree"])
    else:
        print("\n" + result["error"])
