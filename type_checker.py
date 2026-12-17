class TypeChecker:

    def __init__(self, symbol_table):
        self.symbol_table = symbol_table
        self.errors = []
        self.variable_scopes = [{}]

    def _error(self, message, line):
        self.errors.append({
            "message": message,
            "line": line
        })

    def _lexeme(self, node):
        name = node.get("name", "")
        if "(" in name and ")" in name:
            return name.split("(", 1)[1].rsplit(")", 1)[0]
        return name

    def _line(self, node):
        return node.get("line", 0)

    def _expression_type(self, node, table_name=None):

        if not isinstance(node, dict):
            return "unknown"

        name = node.get("name", "")
        children = node.get("children", [])

        if name.startswith("NUMLIT"):
            return "number"

        if name.startswith("STRLIT"):
            return "text"

        if name.startswith("ID ("):
            variable = self._lexeme(node)

            if table_name:
                column = self.symbol_table.lookup_column(
                    table_name, variable
                )
                if column:
                    return column.data_type

            for scope in reversed(self.variable_scopes):
                if variable in scope:
                    return scope[variable]

            return "unknown"

        if name == "factor":

            # Handle expressions inside parentheses
            if (
                len(children) == 3
                and children[0].get("name", "").startswith("( ")
            ):
                return self._expression_type(
                    children[1], table_name
                )

            # Rule 5: Aggregate functions
            if len(children) == 6:
                function = self._lexeme(children[0])
                table = self._lexeme(children[2])
                column_name = self._lexeme(children[4])

                column = self.symbol_table.lookup_column(
                    table, column_name
                )

                if function in ("mean", "sum", "min", "max"):
                    if column and column.data_type != "number":
                        self._error(
                            f"Function '{function}' requires a numeric column.",
                            self._line(node)
                        )
                        return "unknown"

                    return "number"

            # Check count() argument
            if len(children) == 4:
                function = self._lexeme(children[0])
                table = self._lexeme(children[2])

                if function == "count":
                    table_symbol = self.symbol_table.lookup(table)

                    if (
                        table_symbol is None
                        or table_symbol.kind != "table"
                    ):
                        self._error(
                            "Function 'count' requires a valid table name.",
                            self._line(node)
                        )
                        return "unknown"

                    return "number"

        if len(children) == 1:
            return self._expression_type(children[0], table_name)

        # Rule 4: Text concatenation using +
        if len(children) == 3:
            left = self._expression_type(children[0], table_name)
            operator = self._lexeme(children[1])
            right = self._expression_type(children[2], table_name)

            if operator == "+":
                if left == "text" or right == "text":
                    return "text"
                return "number"

            if left != "number" or right != "number":
                self._error(
                    "Arithmetic operations require numeric values.",
                    self._line(node)
                )
                return "unknown"

            return "number"

        return "unknown"

    # Rule 7: Check condition types
    def _check_condition(self, condition, table_name=None):

        children = condition.get("children", [])

        if len(children) == 3:
            left = self._expression_type(children[0], table_name)
            operator = self._lexeme(children[1])
            right = self._expression_type(children[2], table_name)

            if left == "unknown" or right == "unknown":
                return

            if left != right:
                self._error(
                    "Comparison requires values of compatible types.",
                    self._line(condition)
                )
                return

            if (
                left == "text"
                and operator in ("<", ">", "<=", ">=")
            ):
                self._error(
                    "Text values can only be compared using == or !=.",
                    self._line(condition)
                )

    def _check_block(self, node):
        self.variable_scopes.append({})
        self._check_statements(node)
        self.variable_scopes.pop()

    def _check_statements(self, node):

        if not isinstance(node, dict):
            return

        children = node.get("children", [])
        first = node.get("name", "")

        if first.startswith("stmts"):
            for child in children:
                self._check_statements(child)
            return

        if first == "stmt" and children:
            first = children[0].get("name", "")

        # LET declaration
        if first.startswith("LET (") and len(children) >= 4:
            variable_name = self._lexeme(children[1])
            expression_type = self._expression_type(children[3])

            self.variable_scopes[-1][variable_name] = expression_type
            return

        # Assignment
        if first.startswith("ID (") and len(children) == 3:
            variable_name = self._lexeme(children[0])
            expression_type = self._expression_type(children[2])

            declared_type = None

            for scope in reversed(self.variable_scopes):
                if variable_name in scope:
                    declared_type = scope[variable_name]
                    break

            if declared_type is None:
                self._error(
                    f"Variable '{variable_name}' is not declared.",
                    self._line(node)
                )

            elif (
                expression_type != "unknown"
                and declared_type != expression_type
            ):
                self._error(
                    f"Cannot assign {expression_type} to variable "
                    f"'{variable_name}' of type {declared_type}.",
                    self._line(node)
                )

            return

        # Rule 7: KEEP condition
        if first.startswith("KEEP (") and len(children) >= 4:
            table_name = self._lexeme(children[1])
            condition = children[3]

            self._check_condition(condition, table_name)
            return

        # Rule 8: PLOT Y-axis must be numeric
        if first.startswith("PLOT (") and len(children) == 6:
            table_name = self._lexeme(children[2])
            y_column_name = self._lexeme(children[3])

            y_column = self.symbol_table.lookup_column(
                table_name, y_column_name
            )

            if y_column and y_column.data_type != "number":
                self._error(
                    "PLOT requires a numeric Y-axis column.",
                    self._line(node)
                )

            return

        # Check expression inside SHOW
        if first.startswith("SHOW (") and len(children) >= 2:
            self._expression_type(children[1])
            return

        # IF statement
        if first.startswith("IF (") and len(children) >= 4:
            self._check_condition(children[1])
            self._check_block(children[3])

            if len(children) == 7:
                self._check_block(children[5])

            return

        for child in children:
            self._check_statements(child)

    def check(self, tree):
        self.errors = []
        self.variable_scopes = [{}]

        self._check_statements(tree)

        return {
            "success": len(self.errors) == 0,
            "errors": self.errors
        }


def check_types(tree, symbol_table):
    checker = TypeChecker(symbol_table)
    return checker.check(tree)
