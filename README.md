# Sift Compiler

## Overview

Sift is a simple programming language designed for data scientists and data analysts with little coding experience. It allows users to perform common data analysis tasks using short and readable statements, without requiring extensive programming knowledge.

With Sift, users can:
- Load data from CSV files.
- Filter and sort datasets.
- Calculate averages, totals, minimums, and maximums.
- Count records in a dataset.
- Display analysis results.
- Create bar charts and line charts.

Sift aims to make data analysis more accessible by allowing analysts to write simple programs, often in about ten readable lines.

The Sift Compiler processes source programs through different compilation stages. It translates Sift programs into Python code using **pandas** for data processing and **matplotlib** for chart generation.

## Features

- **Lexical Analysis:** Reads the source code and converts it into tokens.
- **Syntax Analysis:** Checks whether the source code follows the Sift language grammar.
- **Semantic Analysis:** Checks the correctness and meaning of the program.
- **Symbol Table Management:** Stores information about identifiers and manages different scopes.
- **Name and Type Checking:** Detects undeclared identifiers, duplicate declarations, and type-related errors.
- **Error Detection and Reporting:** Identifies errors and reports them with relevant line numbers.
- **Code Generation:** Translates Sift programs into Python code.
- **Data Processing:** Uses pandas to perform data operations.
- **Chart Generation:** Uses matplotlib to create visual representations of data.
- **Graphical User Interface:** Provides an interactive interface for writing and running Sift programs.

## Supported Language Operations

| Operation | Description |
|---|---|
| `load` | Loads data from a CSV file. |
| `let` | Declares variables. |
| `keep` | Filters rows based on a condition. |
| `sort` | Sorts table data. |
| `show` | Displays values or table contents. |
| `plot` | Creates bar or line charts. |
| `if / otherwise` | Executes conditional statements. |
| `mean`, `sum`, `min`, `max` | Performs calculations on numeric columns. |
| `count` | Counts rows in a table. |

## Technologies Used

- Python
- Streamlit
- pandas
- matplotlib

## Getting Started

### Prerequisites

Make sure Python is installed on your system.

### 1. Clone the Repository

```bash
git clone https://github.com/luluhuss/Sift-Compiler.git
```

### 2. Navigate to the Project Directory

```bash
cd Sift-Compiler
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run the Application

```bash
python -m streamlit run app.py
```

The application will open in your default web browser.

## Project Structure

The project consists of multiple components, each responsible for a specific part of the compiler:

- `app.py`: Provides the graphical user interface.
- `scanner.py`: Performs lexical analysis and tokenization.
- `parser_driver.py`: Manages the parsing process.
- `parser_connection.py`: Connects the parser components.
- `parser_tables.py`: Contains the parsing tables.
- `checker.py`: Handles semantic checking.
- `symbol_table.py`: Manages identifiers and scopes.
- `requirements.txt`: Contains the required Python dependencies.

## Project Team

Developed collaboratively by:

- Lulua
- Lna
- Leen

As part of a university Computer Science course project.

## Repository

[GitHub – Sift Compiler](https://github.com/luluhuss/Sift-Compiler)
