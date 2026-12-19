"""Sift compiler window."""
import pandas as pd
import streamlit as st
from scanner import SiftScanner
from parser_driver import parse_source, print_tree
from checker import check_program
from type_checker import check_types
from code_generator import CodeGenerator, CodeGenerationError
from sift_runtime import run_python

st.set_page_config(page_title="Sift", layout="wide")
st.title("Sift")

SAMPLE = '''# Who passed, and how hard did they study?
analysis Grades
 load students from "students.csv" with (name text, score number, hours number)
 let total = count(students)
 keep students where score >= 60
 let passed = count(students)
 let avg = mean(students.score)
 show "Passed: " + passed + " of " + total
 show "Average score of passing students: " + avg
 if avg > 80 then
 show "Great class!"
 otherwise
 show "Room to improve."
 done
 sort students by score desc
 show students
 plot bar students score by name
end
'''

code = st.text_area("Sift program", value=SAMPLE, height=350)
uploaded = st.file_uploader("CSV file (optional)", type="csv")

if st.button("Run"):
    scanner = SiftScanner()
    try:
        scanner.scan(code)
    except Exception as exc:
        st.write("Scanner error:", exc)
        st.stop()

    # Stop at the first phase that reports an error.
    if scanner.errors:
        parse_result = None
    else:
        parse_result = parse_source(code)

    semantic_result = None
    type_result = None
    generated_code = None
    generation_error = None
    runtime_result = None

    # Section 5.3: generate and execute only after both checks succeed.
    if parse_result and parse_result["success"]:
        tree = parse_result["tree"]
        semantic_result = check_program(tree)
        if semantic_result["success"]:
            type_result = check_types(tree, semantic_result["symbol_table"])
            if type_result["success"]:
                generator = CodeGenerator()
                try:
                    generated_code = generator.generate(tree)
                except CodeGenerationError as exc:
                    generation_error = str(exc)
                else:
                    files = {}
                    if uploaded is not None:
                        files[uploaded.name] = uploaded.getvalue()
                    runtime_result = run_python(
                        generated_code,
                        uploaded_files=files,
                        line_map=generator.line_map,
                    )

    tab_results, tab_python, tab_tok, tab_parse, tab_sym, tab_err = st.tabs(
        ["Results", "Python Code", "Tokens", "Parse", "Symbol table", "Problems"]
    )

    with tab_results:
        if runtime_result is None:
            st.info("The program could not run. Open Problems to see the errors.")
        else:
            # Preserve the order of SHOW and PLOT statements, even on a later error.
            for kind, value in runtime_result["outputs"]:
                if kind == "text":
                    st.text(value)
                elif kind == "table":
                    st.dataframe(value, hide_index=True, use_container_width=True)
                elif kind == "chart":
                    st.pyplot(value)

            if not runtime_result["success"]:
                st.error(runtime_result["error"])
            elif not runtime_result["outputs"]:
                st.info("Program finished without output. Use show or plot to display a result.")

    with tab_python:
        if generated_code is None:
            st.info("No Python code was generated. See Problems for details.")
        else:
            st.code(generated_code, language="python")

    with tab_tok:
        st.write("Total tokens:", len(scanner.tokens))
        df = pd.DataFrame(scanner.tokens).rename(
            columns={"type": "Type", "line": "Line", "lexeme": "Lexeme"}
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

    with tab_parse:
        if scanner.errors:
            st.write("Parsing stopped because the scanner found an error.")
        elif parse_result["trace"]:
            st.write("Trace Table")
            st.dataframe(pd.DataFrame(parse_result["trace"]),
                         use_container_width=True, hide_index=True)
            if parse_result["success"]:
                st.write("Parsing successful")
                st.write("Parse Tree")
                lines = []

                def add_tree_lines(node, level=0):
                    lines.append("  " * level + node["name"])
                    for child in node["children"]:
                        add_tree_lines(child, level + 1)

                add_tree_lines(parse_result["tree"])
                st.code("\n".join(lines), language="text")
            else:
                st.write(parse_result["error"])
        else:
            st.write(parse_result["error"])

    with tab_sym:
        st.subheader("Scanner identifiers")
        st.write("Total identifiers:", len(scanner.symbol_table))
        st.dataframe(
            pd.DataFrame(list(scanner.symbol_table.items()),
                         columns=["Identifier", "First line"]),
            use_container_width=True, hide_index=True
        )
        if semantic_result is not None:
            st.subheader("Semantic Symbol Table")
            symbols = semantic_result["symbol_table"].all_visible_symbols()
            rows = [
                {"Name": sym.name, "Kind": sym.kind, "Type": sym.data_type,
                 "Scope": sym.scope, "Declaration line": sym.line}
                for sym in symbols.values()
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with tab_err:
        if scanner.errors:
            for error in scanner.errors:
                st.write(f"Line {error['line']}: {error['message']}")
        elif parse_result and not parse_result["success"]:
            st.write(parse_result["error"])
        elif not semantic_result["success"]:
            for error in semantic_result["errors"]:
                st.error(f"Line {error['line']}: {error['message']}")
        elif not type_result["success"]:
            for error in type_result["errors"]:
                st.error(f"Line {error['line']}: {error['message']}")
        elif generation_error:
            st.error(generation_error)
        elif not runtime_result["success"]:
            st.error(runtime_result["error"])
        else:
            st.success("No errors")

    if uploaded is not None and runtime_result and runtime_result["success"]:
        try:
            uploaded.seek(0)
            preview = pd.read_csv(uploaded, nrows=10)
        except (ValueError, OSError) as exc:
            st.warning(f"Cannot preview CSV: {exc}")
        else:
            with st.expander("Uploaded CSV preview"):
                st.dataframe(preview)
