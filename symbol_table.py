"""Symbol table with global, block, and per-table column scopes for Sift."""


class Symbol:
    def __init__(self, name, kind, data_type, scope, line):
        self.name = name
        self.kind = kind
        self.data_type = data_type
        self.scope = scope
        self.line = line

    def __repr__(self):
        return (f"Symbol(name={self.name}, kind={self.kind}, type={self.data_type}, "
                f"scope={self.scope}, line={self.line})")


class Scope:
    def __init__(self, name, parent=None):
        self.name = name
        self.parent = parent
        self.symbols = {}

    def insert(self, symbol):
        if symbol.name in self.symbols:
            raise ValueError(
                 f"{symbol.name} is already declared in this scope."
            )
        self.symbols[symbol.name] = symbol

    def lookup(self, name):
        scope = self
        while scope is not None:
            if name in scope.symbols:
                return scope.symbols[name]
            scope = scope.parent
        return None


class SymbolTable:
    def __init__(self):
        self.global_scope = Scope("global")
        self.current_scope = self.global_scope
        self.block_count = 0
        self.table_columns = {}

    def declare_table(self, name, columns, line):
        self.global_scope.insert(Symbol(name, "table", "dataframe", "global", line))
        column_scope = Scope(name)
        for column in columns:
            if len(column) == 2:
                column_name, column_type = column
                column_line = line
            else:
                column_name, column_type, column_line = column
            column_scope.insert(Symbol(column_name, "column", column_type, name, column_line))
        self.table_columns[name] = column_scope

    def declare_variable(self, name, data_type, line):
        self.current_scope.insert(
            Symbol(name, "variable", data_type, self.current_scope.name, line)
        )

    def enter_scope(self):
        self.block_count += 1
        self.current_scope = Scope(f"block_{self.block_count}", self.current_scope)

    def exit_scope(self):
        if self.current_scope is self.global_scope:
            raise ValueError("Cannot exit the global scope.")
        self.current_scope = self.current_scope.parent

    def lookup(self, name):
        return self.current_scope.lookup(name)

    def lookup_column(self, table_name, column_name):
        table = self.lookup(table_name)
        if table is None or table.kind != "table":
            return None
        columns = self.table_columns.get(table_name)
        return columns.symbols.get(column_name) if columns else None

    def lookup_in_table_or_variables(self, table_name, name):
        column = self.lookup_column(table_name, name)
        if column is not None:
            return column
        symbol = self.lookup(name)
        return symbol if symbol is not None and symbol.kind == "variable" else None

    def all_visible_symbols(self):
        result = {}
        chain = []
        scope = self.current_scope
        while scope is not None:
            chain.append(scope)
            scope = scope.parent
        for scope in reversed(chain):
            result.update(scope.symbols)
        for table_name, columns in self.table_columns.items():
            result.update({f"{table_name}.{n}": s for n, s in columns.symbols.items()})
        return result
