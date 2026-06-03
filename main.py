import sys

from lexer import Lexer
from parser import Parser
from semantic import SemanticAnalyzer
from errors import LexicalError, ParserError, SemanticError


def print_tokens(tokens):
    print("Line  Column  Token              Value")
    print("------------------------------------------")

    for token in tokens:
        print(token)


def run_check(tokens):
    program = Parser(tokens).parse()
    SemanticAnalyzer().analyze(program)


def main():
    source = sys.stdin.read()

    try:
        tokens = Lexer(source).tokenize()

        mode = None
        if len(sys.argv) > 1:
            mode = sys.argv[1]

        # Debug lexer output
        if mode == "--tokens":
            print_tokens(tokens)
            return

        # Debug parser only
        if mode == "--parse":
            program = Parser(tokens).parse()
            print(f"Parse OK. Functions: {len(program.functions)}")
            return

        # Debug semantic with explicit message
        if mode == "--semantic":
            run_check(tokens)
            print("Semantic OK")
            return

        # Final validation mode
        if mode == "--check" or mode is None:
            run_check(tokens)
            print("OK")
            return

        print(f"Unknown option: {mode}", file=sys.stderr)
        print("Usage:", file=sys.stderr)
        print("  python3 main.py              # lexer + parser + semantic", file=sys.stderr)
        print("  python3 main.py --check      # same as default", file=sys.stderr)
        print("  python3 main.py --tokens     # print lexer tokens", file=sys.stderr)
        print("  python3 main.py --parse      # run lexer + parser", file=sys.stderr)
        print("  python3 main.py --semantic   # run lexer + parser + semantic", file=sys.stderr)
        sys.exit(1)

    except (LexicalError, ParserError, SemanticError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()