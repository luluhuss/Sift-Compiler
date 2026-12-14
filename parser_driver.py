"""Sift SLR(1) parser driver.

Uses the project's ACTION/GOTO tables and returns structured results for Streamlit.
"""
from contextlib import redirect_stdout
from io import StringIO

# Hide the diagnostic table output when importing parser_tables into the GUI.
with redirect_stdout(StringIO()):
    from parser_tables import productions, action_table, goto_table

from parser_connection import scanner_to_parser_tokens


class Node:
    """A node in the parse tree."""
    def __init__(self, symbol, children=None, line=1):
        self.symbol = symbol
        self.children = children if children is not None else []
        self.line = line


def print_parse_tree(node, level=0):
    """Print a parse tree as indented text (useful when running this file directly)."""
    if node is None:
        return
    print("  " * level + node.symbol)
    for child in node.children:
        print_parse_tree(child, level + 1)


def print_tree(node, level=0):
    """Compatibility helper for the existing app.py import."""
    if node is None:
        return
    if isinstance(node, dict):
        print("  " * level + node["name"])
        for child in node["children"]:
            print_tree(child, level + 1)
    else:
        print_parse_tree(node, level)


def _node_to_dict(node):
    """Convert Node objects to the dictionary format used by the Streamlit GUI."""
    if node is None:
        return None
    return {
        "name": node.symbol,
        "line": node.line,
        "children": [_node_to_dict(child) for child in node.children]
    }


def parse(tokens):
    """Parse parser tokens and return success, trace, tree, and first error."""
    if not tokens:
        return {
            "success": False,
            "trace": [],
            "tree": None,
            "error": "Syntax error: no input tokens were provided."
        }

    # Do not modify the token list supplied by the caller.
    input_tokens = [dict(token) for token in tokens]
    if input_tokens[-1].get("type") != "$":
        last_line = input_tokens[-1].get("line", 1)
        input_tokens.append({"type": "$", "lexeme": "$", "line": last_line})

    state_stack = [0]
    symbol_stack = []
    node_stack = []
    trace = []
    position = 0
    step = 1

    while True:
        # Reaching the end unexpectedly should be reported, not crash the parser.
        if position >= len(input_tokens):
            return {
                "success": False,
                "trace": trace,
                "tree": None,
                "error": "Syntax error: input ended before the parser accepted the program."
            }

        current_state = state_stack[-1]
        current_token = input_tokens[position]
        token_type = current_token.get("type", "UNKNOWN")
        action = action_table.get(current_state, {}).get(token_type)

        stack_view = [0]
        for symbol, state in zip(symbol_stack, state_stack[1:]):
            stack_view.extend([symbol, state])
        remaining_input = " ".join(
            token.get("type", "UNKNOWN") for token in input_tokens[position:]
        )

        trace.append({
            "Step": step,
            "Stack": str(stack_view),
            "Input": remaining_input,
            "Action": action if action is not None else "error"
        })
        step += 1

        if action == "accept":
            tree = node_stack[-1] if node_stack else None
            return {
                "success": True,
                "trace": trace,
                "tree": _node_to_dict(tree),
                "error": None
            }

        if action is None:
            expected = sorted(action_table.get(current_state, {}).keys())
            expected_text = ", ".join(expected) if expected else "no valid token"
            found = current_token.get("lexeme", token_type)
            line = current_token.get("line", 1)
            return {
                "success": False,
                "trace": trace,
                "tree": None,
                "error": (
                    f"Line {line}: I expected {expected_text}, "
                    f"but found {found}."
                )
            }

        if action.startswith("shift"):
            next_state = int(action.split()[1])
            lexeme = current_token.get("lexeme", token_type)
            node_stack.append(Node(f"{token_type} ({lexeme})", line=current_token.get("line", 1)))
            symbol_stack.append(token_type)
            state_stack.append(next_state)
            position += 1

        elif action.startswith("reduce"):
            production_number = int(action.split()[1])
            lhs, rhs = productions[production_number]
            children = []

            for _ in rhs:
                if not state_stack or not symbol_stack or not node_stack:
                    return {
                        "success": False,
                        "trace": trace,
                        "tree": None,
                        "error": "Parser error: invalid stack during reduction."
                    }
                state_stack.pop()
                symbol_stack.pop()
                children.insert(0, node_stack.pop())

            node_line = next((child.line for child in children if child is not None), 1)
            node_stack.append(Node(lhs, children, line=node_line))
            symbol_stack.append(lhs)

            next_state = goto_table.get(state_stack[-1], {}).get(lhs)
            if next_state is None:
                return {
                    "success": False,
                    "trace": trace,
                    "tree": None,
                    "error": f"Parser error: missing GOTO entry for state {state_stack[-1]} and {lhs}."
                }
            state_stack.append(next_state)

        else:
            return {
                "success": False,
                "trace": trace,
                "tree": None,
                "error": f"Parser error: unsupported ACTION entry '{action}'."
            }


def parse_source(source):
    """Run the scanner-to-parser connection, then parse the resulting tokens."""
    tokens, errors = scanner_to_parser_tokens(source)
    if errors:
        messages = [f"Line {error['line']}: {error['message']}" for error in errors]
        return {
            "success": False,
            "trace": [],
            "tree": None,
            "error": "\n".join(messages)
        }
    return parse(tokens)


if __name__ == "__main__":
    sample = '''analysis report
show "hello"
end'''
    result = parse_source(sample)
    print("Parsing Trace:")
    print("Step | Stack | Input | Action")
    for row in result["trace"]:
        print(row["Step"], "|", row["Stack"], "|", row["Input"], "|", row["Action"])

    if result["success"]:
        print("\nParsing successful!")
        print("\nParse Tree:")
        def print_tree_dict(node, level=0):
            if node is None:
                return
            print("  " * level + node["name"])
            for child in node["children"]:
                print_tree_dict(child, level + 1)
        print_tree_dict(result["tree"])
    else:
        print("\n" + result["error"])
