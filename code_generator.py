"""Translate the existing Sift parse tree into executable Python.

The scanner, SLR parser and semantic checkers must run before this module.
No Sift source is reparsed here: the generator visits the parser's nodes.
"""
import keyword
from dataclasses import dataclass


def children(node):
    return node["children"]


def token(node):
    """Extract the lexeme from a leaf, e.g. ID (score) -> score."""
    return node["name"].split(" (", 1)[1][:-1]


def symbol(node):
    return node["name"].split(" (", 1)[0]


def statements(node):
    # stmts -> stmts stmt | epsilon
    if children(node):
        yield from statements(children(node)[0])
        yield children(node)[1]


def column_list(node):
    # cols -> cols , col | col
    parts = children(node)
    if len(parts) == 3:
        yield from column_list(parts[0])
    col = children(parts[-1])
    yield token(col[0]), token(children(col[1])[0])


@dataclass
class Expression:
    code: str
    data_type: str
    is_column: bool = False


@dataclass
class Binding:
    python_name: str
    data_type: str
    columns: dict = None


class CodeGenerationError(ValueError):
    pass


class CodeGenerator:
    def __init__(self):
        self.lines = []
        self.line_map = {}
        self.indent = 0
        self.scopes = [{}]
        self.next_local = 0

    def error(self, node, message):
        raise CodeGenerationError(f"Line {node.get('line', 1)}: {message}")

    def emit(self, code, node):
        self.lines.append("    " * self.indent + code)
        self.line_map[len(self.lines)] = node.get("line", 1)

    def declare(self, name, data_type, columns=None):
        # The existing symbol table puts tables in the global scope.
        scope = self.scopes[0] if columns is not None else self.scopes[-1]
        # Avoid Python keywords, runtime helper names, and block shadowing.
        reserved = {"pd", "plt", "str", "len", "show", "plot", "load_csv"}
        if scope is not self.scopes[0]:
            self.next_local += 1
            python_name = f"_sift_local_{self.next_local}_{name}"
        elif keyword.iskeyword(name) or name in reserved:
            python_name = f"_sift_var_{name}"
        else:
            python_name = name
        binding = Binding(python_name, data_type, columns)
        scope[name] = binding
        return binding

    def lookup(self, name, node):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        self.error(node, f"No Python binding for '{name}'.")

    def table(self, node):
        binding = self.lookup(token(node), node)
        if binding.data_type != "table":
            self.error(node, f"'{token(node)}' is not a table.")
        return binding

    def expression(self, node, table=None):
        """Recursively generate an expression and track its type for '+'. """
        name = symbol(node)
        parts = children(node)
        if name == "NUMLIT":
            value = token(node)
            # Python does not allow leading zeroes in decimal integers.
            value = float(value) if "." in value else int(value)
            return Expression(repr(value), "number")
        if name == "STRLIT":
            # Sift text has surrounding quotes, but no Python escape syntax.
            return Expression(repr(token(node)[1:-1]), "text")
        if name == "ID":
            identifier = token(node)
            # In keep, the current table's columns have priority.
            if table is not None and identifier in table.columns:
                return Expression(
                    f"{table.python_name}[{identifier!r}]",
                    table.columns[identifier], True
                )
            binding = self.lookup(identifier, node)
            return Expression(binding.python_name, binding.data_type)

        if len(parts) == 1:
            return self.expression(parts[0], table)

        if name == "factor" and len(parts) in (4, 6):
            function = token(parts[0])
            target = self.table(parts[2])
            if function == "count" and len(parts) == 4:
                return Expression(f"len({target.python_name})", "number")
            if function in {"mean", "sum", "min", "max"} and len(parts) == 6:
                col = token(parts[4])
                if col not in target.columns:
                    self.error(parts[4], f"Unknown column '{col}'.")
                # Only supported numeric aggregate calls have a Python mapping.
                if target.columns[col] != "number":
                    self.error(parts[4], f"{function} requires a number column, but '{col}' is text.")
                return Expression(
                    f"{target.python_name}[{col!r}].{function}()", "number"
                )
            self.error(node, f"Unsupported function or arguments: {function}.")

        if len(parts) == 3:
            if symbol(parts[0]) == "(":
                value = self.expression(parts[1], table)
                return Expression(f"({value.code})", value.data_type, value.is_column)
            left = self.expression(parts[0], table)
            right = self.expression(parts[2], table)
            operator = token(parts[1])
            vector = left.is_column or right.is_column
            if operator == "+" and "text" in (left.data_type, right.data_type):
                # str() for scalars; convert a Series element-by-element.
                a = f"_sift_text({left.code})" if left.is_column else f"str({left.code})"
                b = f"_sift_text({right.code})" if right.is_column else f"str({right.code})"
                return Expression(f"({a} + {b})", "text", vector)
            if operator in {"+", "-", "*", "/"}:
                return Expression(f"({left.code} {operator} {right.code})", "number", vector)
        self.error(node, f"Cannot generate expression '{name}'.")

    def condition(self, node, table=None):
        left, operator, right = children(node)
        a = self.expression(left, table)
        b = self.expression(right, table)
        # Relational operators can only originate from the accepted grammar.
        return Expression(f"{a.code} {token(operator)} {b.code}", "condition",
                          a.is_column or b.is_column)

    def block(self, node):
        self.indent += 1
        self.scopes.append({})
        before = len(self.lines)
        for stmt in statements(node):
            self.statement(stmt)
        if len(self.lines) == before:
            self.emit("pass", node)
        self.scopes.pop()
        self.indent -= 1

    def statement(self, node):
        p = children(node)
        action = symbol(p[0])

        if action == "LOAD":
            filename = token(p[3])[1:-1]
            columns = dict(column_list(p[6]))
            target = self.declare(token(p[1]), "table", columns)
            self.emit(f"{target.python_name} = load_csv({filename!r}, {columns!r})", node)
        elif action == "LET":
            value = self.expression(p[3])
            target = self.declare(token(p[1]), value.data_type)
            self.emit(f"{target.python_name} = {value.code}", node)
        elif action == "ID":  # assignment
            target = self.lookup(token(p[0]), p[0])
            value = self.expression(p[2])
            self.emit(f"{target.python_name} = {value.code}", node)
        elif action == "KEEP":
            target = self.table(p[1])
            condition = self.condition(p[3], target)
            t = target.python_name
            if condition.is_column:
                self.emit(f"{t} = {t}[{condition.code}]", node)
            else:
                self.emit(f"{t} = {t} if {condition.code} else {t}.iloc[:0]", node)
        elif action == "SORT":
            target = self.table(p[1])
            column = token(p[3])
            ascending = token(children(p[4])[0]) == "asc"
            self.emit(f"{target.python_name} = {target.python_name}.sort_values({column!r}, ascending={ascending})", node)
        elif action == "SHOW":
            self.emit(f"show({self.expression(p[1]).code})", node)
        elif action == "PLOT":
            kind = token(children(p[1])[0])
            target = self.table(p[2])
            y_col, x_col = token(p[3]), token(p[5])
            self.emit(f"plot({kind!r}, {target.python_name}, {y_col!r}, {x_col!r})", node)
        elif action == "IF":
            self.emit(f"if {self.condition(p[1]).code}:", node)
            self.block(p[3])
            if len(p) == 7:
                self.emit("else:", p[4])
                self.block(p[5])
        else:
            self.error(node, f"Cannot generate statement '{action}'.")

    def generate(self, tree):
        """Return Python source; line_map maps generated lines back to Sift."""
        self.__init__()
        if not tree or tree.get("name") != "program":
            raise CodeGenerationError("An accepted program parse tree is required.")
        for stmt in statements(children(tree)[2]):
            self.statement(stmt)
        if not self.lines:
            self.emit("pass", tree)
        return "\n".join(self.lines)


def generate_code(tree):
    """Convenient entry point for callers who only need the generated code."""
    return CodeGenerator().generate(tree)
