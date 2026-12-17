from pprint import pprint
from parser_driver import parse_source
from checker import check_program
from type_checker import check_types


source = """
analysis report
LOAD sales FROM "sales.csv" WITH (
    age number,
    name text
)
SHOW mean(sales.name)
end
"""

result = parse_source(source)

print("Parser:", result["success"])

if result["success"]:

    print("\n===== PARSE TREE =====")
    pprint(result["tree"])

    # Semantic Checker
    semantic = check_program(result["tree"])

    print("\nSemantic:", semantic["success"])
    print("Semantic Errors:", semantic["errors"])

    # Type Checker (runs independently)
    type_result = check_types(
        result["tree"],
        semantic["symbol_table"]
    )

    print("\nType Checker:", type_result["success"])
    print("Type Errors:", type_result["errors"])

else:
    print("Parser Error:", result["error"])
