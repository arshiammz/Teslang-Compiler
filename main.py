import sys

from lexer import Lexer
from parser import Parser
from semantic import SemanticAnalyzer
from codegen import CodeGenerator
from errors import LexicalError, ParserError, SemanticError, CodeGenError


def print_tokens(tokens):
    print("Line  Column  Token              Value")
    print("------------------------------------------")

    for token in tokens:
        print(token)


def build_program(tokens):
    program = Parser(tokens).parse()
    SemanticAnalyzer().analyze(program)
    return program


def run_check(tokens):
    build_program(tokens)


def generate_ir(tokens):
    program = build_program(tokens)
    return CodeGenerator().generate(program)


def main():
    source = sys.stdin.read()

    try:
        tokens = Lexer(source).tokenize()

        mode = None
        if len(sys.argv) > 1:
            mode = sys.argv[1]

        if mode == "--tokens":
            print_tokens(tokens)
            return

        if mode == "--parse":
            program = Parser(tokens).parse()
            print(f"Parse OK. Functions: {len(program.functions)}")
            return

        if mode == "--semantic":
            run_check(tokens)
            print("Semantic OK")
            return

        if mode == "--check":
            run_check(tokens)
            print("OK")
            return

        if mode == "--ir" or mode is None:
            print(generate_ir(tokens), end="")
            return

        print(f"Unknown option: {mode}", file=sys.stderr)
        print("Usage:", file=sys.stderr)
        print("  python3 main.py              # generate TSVM IR", file=sys.stderr)
        print("  python3 main.py --ir         # generate TSVM IR", file=sys.stderr)
        print("  python3 main.py --check      # lexer + parser + semantic", file=sys.stderr)
        print("  python3 main.py --tokens     # print lexer tokens", file=sys.stderr)
        print("  python3 main.py --parse      # run lexer + parser", file=sys.stderr)
        print("  python3 main.py --semantic   # run lexer + parser + semantic", file=sys.stderr)
        sys.exit(1)

    except (LexicalError, ParserError, SemanticError, CodeGenError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()