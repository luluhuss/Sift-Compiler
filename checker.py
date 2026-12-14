"""Scope/name semantic checks for Sift parse trees (Phase 3)."""
from symbol_table import SymbolTable


def _lexeme(node):
    name = node.get("name", "")
    if name.endswith(")") and " (" in name:
        return name.rsplit(" (", 1)[1][:-1]
    return name


def _children(node):
    return node.get("children", []) if isinstance(node, dict) else []


def _flatten_stmts(node):
    """Flatten the left-recursive stmts grammar while preserving source order."""
    if not node:
        return []
    if node.get("name") != "stmts":
        return [node]
    children = _children(node)
    if not children:
        return []
    if len(children) == 2 and children[0].get("name") == "stmts":
        return _flatten_stmts(children[0]) + [children[1]]
    return []


def _find(node, symbol):
    if not node:
        return None
    if node.get("name") == symbol:
        return node
    for child in _children(node):
        found = _find(child, symbol)
        if found is not None:
            return found
    return None


def _terminal(node, token_type):
    for child in _children(node):
        if child.get("name", "").startswith(token_type + " ("):
            return _lexeme(child)
    return None


class SemanticChecker:
    def __init__(self):
        self.symbol_table = SymbolTable()
        self.errors = []

    def _error(self, message, line=1):
        self.errors.append({"line": line, "message": message})

    def _line(self, node):
        """Return the source line attached to a parse-tree node.

        Nonterminal nodes inherit the line of their first child in the parser,
        while terminal nodes carry the scanner line directly.
        """
        if not node:
            return 1
        line = node.get("line")
        if isinstance(line, int) and line > 0:
            return line
        for child in _children(node):
            child_line = self._line(child)
            if child_line > 0:
                return child_line
        return 1

    def _check_expr(self, node, table_name=None):
        if not node:
            return
        name = node.get("name", "")
        children = _children(node)
        # Function-call factor: count(table) or mean(table.column).
        if len(children) in (4, 6) and children[0].get("name", "").startswith("ID ("):
            fn = _lexeme(children[0])
            if fn in {"count", "mean", "sum", "min", "max"}:
                table = _lexeme(children[2])
                if self.symbol_table.lookup(table) is None:
                    self._error(f"Table '{table}' is not declared.", self._line(children[2]))
                elif len(children) == 6:
                    column = _lexeme(children[4])
                    if self.symbol_table.lookup_column(table, column) is None:
                        self._error(f"Column '{column}' is not declared in table '{table}'.", self._line(children[4]))
                return
        if name.startswith("ID ("):
            identifier = _lexeme(node)
            if table_name:
                symbol = self.symbol_table.lookup_in_table_or_variables(table_name, identifier)
            else:
                symbol = self.symbol_table.lookup(identifier)
            if symbol is None:
                self._error(f"Name '{identifier}' is not declared.", self._line(node))
            return
        for child in children:
            self._check_expr(child, table_name)

    def _check_stmt(self, stmt):
        children = _children(stmt)
        if not children:
            return
        first = children[0].get("name", "")
        line = self._line(stmt)

        if first.startswith("LOAD ("):
            table = _lexeme(children[1])
            cols_node = _find(stmt, "cols")
            columns = []
            def collect_cols(node):
                if not node:
                    return
                if node.get("name") == "col":
                    col_name = _terminal(node, "ID")
                    type_node = _find(node, "type")
                    type_leaf = _children(type_node)[0] if _children(type_node) else None
                    col_type = "number" if type_leaf and type_leaf.get("name", "").startswith("NUMBER_T") else "text"
                    if col_name:
                        columns.append((col_name, col_type, line))
                    return
                for child in _children(node):
                    collect_cols(child)
            collect_cols(cols_node)
            try:
                self.symbol_table.declare_table(table, columns, line)
            except ValueError as exc:
                self._error(str(exc), line)
            return

        if first.startswith("LET ("):
            name = _lexeme(children[1])
            self._check_expr(children[3])
            try:
                self.symbol_table.declare_variable(name, "unknown", line)
            except ValueError as exc:
                self._error(str(exc), line)
            return

        if first.startswith("ID (") and len(children) >= 3 and children[1].get("name", "").startswith("ASSIGN"):
            name = _lexeme(children[0])
            symbol = self.symbol_table.lookup(name)
            if symbol is None or symbol.kind != "variable":
                self._error(f"Variable '{name}' is not declared before assignment.", line)
            self._check_expr(children[2])
            return

        if first.startswith("KEEP ("):
            table = _lexeme(children[1])
            if self.symbol_table.lookup(table) is None:
                self._error(f"Table '{table}' is not declared.", line)
            self._check_expr(children[3], table)
            return

        if first.startswith("SORT ("):
            table, column = _lexeme(children[1]), _lexeme(children[3])
            if self.symbol_table.lookup(table) is None:
                self._error(f"Table '{table}' is not declared.", line)
            elif self.symbol_table.lookup_column(table, column) is None:
                self._error(f"Column '{column}' is not declared in table '{table}'.", line)
            return

        if first.startswith("PLOT ("):
            table, y_col, x_col = _lexeme(children[2]), _lexeme(children[3]), _lexeme(children[5])
            if self.symbol_table.lookup(table) is None:
                self._error(f"Table '{table}' is not declared.", line)
            else:
                for column in (y_col, x_col):
                    if self.symbol_table.lookup_column(table, column) is None:
                        self._error(f"Column '{column}' is not declared in table '{table}'.", line)
            return

        if first.startswith("IF ("):
            self._check_expr(children[1])
            self.symbol_table.enter_scope()
            then_stmts = children[3]
            for nested in _flatten_stmts(then_stmts):
                self._check_stmt(nested)
            if len(children) == 7:  # IF cond THEN stmts OTHERWISE stmts DONE
                self.symbol_table.exit_scope()
                self.symbol_table.enter_scope()
                for nested in _flatten_stmts(children[5]):
                    self._check_stmt(nested)
            self.symbol_table.exit_scope()
            return

        # SHOW and any remaining expression-bearing statement.
        for child in children[1:]:
            if child.get("name") in {"expr", "cond"}:
                self._check_expr(child)

    def check(self, tree):
        self.errors = []
        self.symbol_table = SymbolTable()
        if not tree:
            self._error("No parse tree was provided.")
            return self.errors
        stmts = _find(tree, "stmts")
        for stmt in _flatten_stmts(stmts):
            self._check_stmt(stmt)
        return self.errors


def check_program(tree):
    checker = SemanticChecker()
    errors = checker.check(tree)
    return {"success": not errors, "errors": errors, "symbol_table": checker.symbol_table}
