class TypeChecker:
    def __init__(self, symbol_table):
        self.symbol_table = symbol_table
        self.errors = []
        self.variable_scopes = [{}]

    def _error(self, message, line=1):
        self.errors.append({
            "line": line,
            "message": message
        })

    def _line(self, node):
        return node.get("line", 1) if node else 1

    def _children(self, node):
        return node.get("children", []) if isinstance(node, dict) else []

    def _name(self, node):
        return node.get("name", "") if node else ""

    def _lexeme(self, node):
        name = self._name(node)

        if " (" in name:
            return name.rsplit(" (", 1)[1].rstrip(")")

        return name

    def _is_declared(self, variable):
        for scope in reversed(self.variable_scopes):
            if variable in scope:
                return True

        symbol = self.symbol_table.lookup(variable)

        return symbol is not None and symbol.kind == "variable"

    def _lookup_type(self, variable):
        for scope in reversed(self.variable_scopes):
            if variable in scope:
                return scope[variable]

        symbol = self.symbol_table.lookup(variable)

        if symbol and symbol.kind == "variable":
            return symbol.data_type

        return "unknown"

    def _expression_type(self, node):
        if not node:
            return "unknown"

        name = self._name(node)
        children = self._children(node)

        if name.startswith("NUMLIT ("):
            return "number"

        if name.startswith("STRLIT ("):
            return "text"

        if name.startswith("ID ("):
            variable = self._lexeme(node)

            if not self._is_declared(variable):
                self._error(
                    f"Variable '{variable}' is not declared.",
                    self._line(node)
                )
                return "unknown"

            return self._lookup_type(variable)

        if len(children) == 3 and self._name(children[0]).startswith("("):
            return self._expression_type(children[1])

        if len(children) == 3:
            left_type = self._expression_type(children[0])
            operator = self._name(children[1]).split("(")[0].strip()
            right_type = self._expression_type(children[2])

            if operator in {"+", "-", "*", "/"}:
                if "unknown" in {left_type, right_type}:
                    return "unknown"

                if left_type != "number" or right_type != "number":
                    self._error(
                        "Arithmetic operations require number values.",
                        self._line(node)
                    )
                    return "unknown"

                return "number"

        if len(children) == 1:
            return self._expression_type(children[0])

        return "unknown"

    def _check_condition(self, condition):
        children = self._children(condition)

        if len(children) != 3:
            return

        left_type = self._expression_type(children[0])
        right_type = self._expression_type(children[2])

        if "unknown" in {left_type, right_type}:
            return

        if left_type != right_type:
            self._error(
                "Comparison requires values of compatible types.",
                self._line(condition)
            )

    def _check_block(self, statements):
        self.variable_scopes.append({})
        self._check_statements(statements)
        self.variable_scopes.pop()

    def _check_statements(self, node):
        if not node:
            return

        name = self._name(node)
        children = self._children(node)

        if name == "stmts":
            for child in children:
                self._check_statements(child)
            return

        if name == "stmt" and children:
            first = self._name(children[0])

            if first.startswith("LET ("):
                variable = self._lexeme(children[1])
                expression_type = self._expression_type(children[3])
                self.variable_scopes[-1][variable] = expression_type
                return

            if first.startswith("ID (") and len(children) >= 3:
                variable = self._lexeme(children[0])
                expression_type = self._expression_type(children[2])

                if not self._is_declared(variable):
                    self._error(
                        f"Variable '{variable}' is not declared.",
                        self._line(children[0])
                    )
                    return

                old_type = self._lookup_type(variable)

                if (
                    old_type != "unknown"
                    and expression_type != "unknown"
                    and expression_type != old_type
                ):
                    self._error(
                        f"Cannot assign {expression_type} to variable "
                        f"'{variable}' of type {old_type}.",
                        self._line(node)
                    )

                return

            if first.startswith("IF ("):
                condition = children[1]
                self._check_condition(condition)

                then_block = children[3]
                self._check_block(then_block)

                if len(children) == 7:
                    otherwise_block = children[5]
                    self._check_block(otherwise_block)

                return

        for child in children:
            self._check_statements(child)

    def check(self, tree):
        self.errors = []
        self.variable_scopes = [{}]

        if not tree:
            self._error("No parse tree was provided.")
            return self.errors

        self._check_statements(tree)

        return self.errors


def check_types(tree, symbol_table):
    checker = TypeChecker(symbol_table)
    errors = checker.check(tree)

    return {
        "success": not errors,
        "errors": errors
    }