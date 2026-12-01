# AgenX Custom Coding Guidelines
These rules MUST be enforced strictly by the AI Code Review system on all incoming Pull Requests.

## 1. Print Statements
Under NO circumstances are raw `print()` statements allowed in production code. All logging must use the standard Python `logging` module.
Violation of this rule is considered a **WARNING** severity.

## 2. Hardcoded Secrets
API keys, database passwords, and personal access tokens (like `github_pat_` or `gsk_`) must NEVER be hardcoded into Python files. They must be loaded using `os.getenv()`.
Violation of this rule is considered a **CRITICAL** severity.

## 3. Database Queries
String formatting or f-strings must NEVER be used to construct SQL queries. This leads to SQL Injection vulnerabilities. Always use parameterized queries (e.g., `execute("SELECT * FROM users WHERE name=?", (name,))`).
Violation of this rule is considered a **CRITICAL** severity.

## 4. Loops and Performance
Avoid using nested `for` loops (O(N^2) complexity) when processing large datasets. Prefer using Python dictionaries or Sets for O(1) lookups.
Violation of this rule is considered a **WARNING** severity.
