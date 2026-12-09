productions = {
    0: ("S'", ["program"]),

    1: ("program", ["ANALYSIS", "ID", "stmts", "END"]),
    2: ("stmts", ["stmts", "stmt"]),
    3: ("stmts", []),

    4: ("stmt", ["LOAD", "ID", "FROM", "STRLIT", "WITH", "(", "cols", ")"]),
    5: ("stmt", ["LET", "ID", "ASSIGN", "expr"]),
    6: ("stmt", ["ID", "ASSIGN", "expr"]),
    7: ("stmt", ["KEEP", "ID", "WHERE", "cond"]),
    8: ("stmt", ["SORT", "ID", "BY", "ID", "order"]),
    9: ("stmt", ["SHOW", "expr"]),
    10: ("stmt", ["PLOT", "kind", "ID", "ID", "BY", "ID"]),
    11: ("stmt", ["IF", "cond", "THEN", "stmts", "DONE"]),
    12: ("stmt", ["IF", "cond", "THEN", "stmts", "OTHERWISE", "stmts", "DONE"]),

    13: ("cols", ["cols", ",", "col"]),
    14: ("cols", ["col"]),
    15: ("col", ["ID", "type"]),
    16: ("type", ["NUMBER_T"]),
    17: ("type", ["TEXT_T"]),
    18: ("order", ["ASC"]),
    19: ("order", ["DESC"]),
    20: ("kind", ["BAR"]),
    21: ("kind", ["LINE"]),
    22: ("cond", ["expr", "RELOP", "expr"]),

    23: ("expr", ["expr", "+", "term"]),
    24: ("expr", ["expr", "-", "term"]),
    25: ("expr", ["term"]),
    26: ("term", ["term", "*", "factor"]),
    27: ("term", ["term", "/", "factor"]),
    28: ("term", ["factor"]),
    29: ("factor", ["NUMLIT"]),
    30: ("factor", ["STRLIT"]),
    31: ("factor", ["ID"]),
    32: ("factor", ["ID", "(", "ID", ".", "ID", ")"]),
    33: ("factor", ["ID", "(", "ID", ")"]),
    34: ("factor", ["(", "expr", ")"])
}
# Get all non-terminals
non_terminals = set()

for lhs, rhs in productions.values():
    non_terminals.add(lhs)


# Get all terminals
terminals = set()

for lhs, rhs in productions.values():
    for symbol in rhs:
        if symbol not in non_terminals:
            terminals.add(symbol)

terminals.add("$")


print("Number of productions:", len(productions))
print("Non-terminals:", sorted(non_terminals))
print("Terminals:", sorted(terminals))
# Group productions by non-terminal
productions_by_lhs = {}

for number, (lhs, rhs) in productions.items():
    if lhs not in productions_by_lhs:
        productions_by_lhs[lhs] = []

    productions_by_lhs[lhs].append(number)


# Closure function
def closure(items):
    result = set(items)

    changed = True

    while changed:
        changed = False

        for number, dot in list(result):
            lhs, rhs = productions[number]

            if dot < len(rhs):
                symbol = rhs[dot]

                if symbol in non_terminals:
                    for rule in productions_by_lhs[symbol]:
                        item = (rule, 0)

                        if item not in result:
                            result.add(item)
                            changed = True

    return frozenset(result)


# GOTO function
def goto(items, symbol):
    moved_items = set()

    for number, dot in items:
        lhs, rhs = productions[number]

        if dot < len(rhs) and rhs[dot] == symbol:
            moved_items.add((number, dot + 1))

    if moved_items:
        return closure(moved_items)

    return frozenset()


# Get all grammar symbols in order
symbols = []

for lhs, rhs in productions.values():
    for symbol in rhs:
        if symbol not in symbols:
            symbols.append(symbol)


# Build LR(0) states
states = [closure({(0, 0)})]
transitions = {}

index = 0

while index < len(states):
    current_state = states[index]

    for symbol in symbols:
        next_state = goto(current_state, symbol)

        if next_state:
            if next_state not in states:
                states.append(next_state)

            destination = states.index(next_state)
            transitions[(index, symbol)] = destination

    index += 1


print("Number of LR(0) states:", len(states))
print("Number of GOTO transitions:", len(transitions))
# Calculate FIRST sets
first = {}

for symbol in terminals:
    if symbol != "$":
        first[symbol] = {symbol}

for symbol in non_terminals:
    first[symbol] = set()

changed = True

while changed:
    changed = False

    for lhs, rhs in productions.values():
        if not rhs:
            if "ε" not in first[lhs]:
                first[lhs].add("ε")
                changed = True
            continue

        nullable = True

        for symbol in rhs:
            before = len(first[lhs])
            first[lhs].update(first[symbol] - {"ε"})

            if len(first[lhs]) != before:
                changed = True

            if "ε" not in first[symbol]:
                nullable = False
                break

        if nullable and "ε" not in first[lhs]:
            first[lhs].add("ε")
            changed = True


# Calculate FOLLOW sets
follow = {symbol: set() for symbol in non_terminals}
follow["S'"].add("$")

changed = True

while changed:
    changed = False

    for lhs, rhs in productions.values():
        for i, symbol in enumerate(rhs):

            if symbol in non_terminals:
                beta = rhs[i + 1:]

                first_beta = set()
                nullable = True

                for item in beta:
                    first_beta.update(first[item] - {"ε"})

                    if "ε" not in first[item]:
                        nullable = False
                        break

                before = len(follow[symbol])
                follow[symbol].update(first_beta)

                if nullable:
                    follow[symbol].update(follow[lhs])

                if len(follow[symbol]) != before:
                    changed = True


print("\nFOLLOW sets:")

for symbol in sorted(follow):
    print(symbol, ":", sorted(follow[symbol]))
    # Build ACTION and GOTO tables

action_table = {}
goto_table = {}
conflicts = []

for state_number, state in enumerate(states):
    action_table[state_number] = {}
    goto_table[state_number] = {}

    for number, dot in state:
        lhs, rhs = productions[number]

        # Accept
        if number == 0 and dot == len(rhs):
            action_table[state_number]["$"] = "accept"

        # Reduce
        elif dot == len(rhs):
            for symbol in follow[lhs]:
                action = f"reduce {number}"

                if symbol in action_table[state_number]:
                    conflicts.append(
                        (state_number, symbol,
                         action_table[state_number][symbol], action)
                    )
                else:
                    action_table[state_number][symbol] = action

    # Shift and GOTO
    for (source, symbol), destination in transitions.items():
        if source == state_number:

            if symbol in terminals:
                action = f"shift {destination}"

                if symbol in action_table[state_number]:
                    conflicts.append(
                        (state_number, symbol,
                         action_table[state_number][symbol], action)
                    )
                else:
                    action_table[state_number][symbol] = action

            elif symbol in non_terminals and symbol != "S'":
                goto_table[state_number][symbol] = destination


print("\nACTION Table entries:", sum(len(row) for row in action_table.values()))
print("GOTO Table entries:", sum(len(row) for row in goto_table.values()))

print("\nConflicts:", len(conflicts))

for conflict in conflicts:
    print(conflict)
    # Print ACTION Table

print("\n========== ACTION TABLE ==========")

for state_number, row in action_table.items():
    print(f"State {state_number}: {row}")


# Print GOTO Table

print("\n========== GOTO TABLE ==========")

for state_number, row in goto_table.items():
    if row:
        print(f"State {state_number}: {row}")