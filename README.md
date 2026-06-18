# TesLang Compiler

This project implements a compiler pipeline for TesLang:

1. Lexer
2. Parser / AST builder
3. Semantic analyzer
4. TSVM IR generator

TSVM is the provided target virtual machine and is used only for running the generated IR.

## Requirements

- Python 3.10+
- The provided TSVM executable/source for running generated IR

## Usage

Read TesLang source code from standard input.

```bash
python3 main.py --tokens < input.tes
python3 main.py --parse < input.tes
python3 main.py --semantic < input.tes
python3 main.py --check < input.tes
python3 main.py --ir < input.tes > out.ir
```

Default mode is IR generation:

```bash
python3 main.py < input.tes > out.ir
```

## Examples

```bash
python3 main.py --tokens < tests/comments.tes
python3 main.py --check < tests/step2_full_valid.tes
python3 main.py --ir < tests/step3_arithmetic.tes > out.ir
```

Run the generated IR with TSVM:

```bash
./tsvm-master/tsvm out.ir
```

If the bundled TSVM binary is not compatible with your OS/CPU, rebuild it from the provided source:

```bash
cd tsvm-master
make clean
make
```

## Semantic rules covered

- Duplicate function definitions
- Built-in function name conflicts
- Required `main` function
- `main` must not have parameters
- `main` return type must be `int` or `null`
- Duplicate parameters
- Duplicate variables in the same scope
- Undefined variables
- Use of variables before definite initialization
- Function call argument count checking
- Function call argument type checking
- Return type checking
- Valid conditions for `if`, `while`, `do-while`, and ternary expressions
- Valid vector indexing and indexed assignment
- Valid built-in calls: `scan`, `print`, `list`, `length`, `exit`

## Important backend notes

TesLang recognizes `str` and `mstr` in the lexer/parser/semantic analyzer, but the provided TSVM backend only supports integer-like values, vectors stored in memory, and integer I/O. Therefore, IR generation rejects `str`/`mstr` programs with a clear `CodeGenError`.

`exit(n)` is allowed only inside `main`. In the TSVM backend it is emitted as:

```asm
mov r0, n
ret
```

This correctly terminates `main` with return code `n`.

For compatibility with the project PDF examples, `funk <null> main()` is allowed to use `return 0;`. Other `null` functions still cannot return a value.
