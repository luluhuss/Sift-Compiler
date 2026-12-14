
from symbol_table import SymbolTable

st = SymbolTable()

passed = 0
failed = 0


def test(name, condition):
    global passed, failed

    if condition:
        print(f"[PASS] {name}")
        passed += 1
    else:
        print(f"[FAIL] {name}")
        failed += 1


print("\n===== SYMBOL TABLE TESTS =====\n")

# 1. Global Scope
st.declare_table(
    "students",
    [("name", "string"), ("age", "number")],
    1
)
st.declare_variable("x", "number", 2)

test("Table declaration", st.lookup("students") is not None)
test("Global variable declaration", st.lookup("x") is not None)

# 2. Column Scope
test("Existing column lookup",
     st.lookup_column("students", "age") is not None)

test("Non-existing column lookup",
     st.lookup_column("students", "grade") is None)

# 3. Duplicate Declaration
try:
    st.declare_variable("x", "string", 3)
    duplicate_global = False
except ValueError:
    duplicate_global = True

test("Prevent duplicate declaration in same scope",
     duplicate_global)

# 4. Block Scope
st.enter_scope()
st.declare_variable("y", "string", 4)

test("Block variable declaration", st.lookup("y") is not None)
test("Access global variable from block", st.lookup("x") is not None)

# 5. Same name in different scopes
st.declare_variable("x", "string", 5)

test("Allow same name in different scopes",
     st.lookup("x").data_type == "string")

st.exit_scope()

test("Block variable unavailable after exit",
     st.lookup("y") is None)

test("Global variable accessible after exit",
     st.lookup("x").data_type == "number")

# 6. KEEP lookup: column first, then variable
st.declare_variable("age", "string", 6)

keep_age = st.lookup_in_table_or_variables("students", "age")
keep_x = st.lookup_in_table_or_variables("students", "x")
keep_unknown = st.lookup_in_table_or_variables("students", "unknown")

test("KEEP prefers column over variable",
     keep_age is not None and keep_age.kind == "column")

test("KEEP falls back to variable",
     keep_x is not None and keep_x.kind == "variable")

test("KEEP rejects undeclared name",
     keep_unknown is None)

# 7. SORT / PLOT: columns only
sort_age = st.lookup_column("students", "age")
sort_x = st.lookup_column("students", "x")

test("SORT/PLOT accepts table column",
     sort_age is not None and sort_age.kind == "column")

test("SORT/PLOT rejects variable",
     sort_x is None)

# 8. Final Results
print("\n===== FINAL RESULTS =====")
print(f"Passed: {passed}")
print(f"Failed: {failed}")
print(f"Total:  {passed + failed}")

if failed == 0:
    print("\nAll tests passed!")
else:
    print("\nSome tests failed. Check the results above.")
