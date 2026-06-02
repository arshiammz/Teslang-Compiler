import sys

from lexer import Lexer
from errors import LexicalError


def main():
    source = sys.stdin.read()
    lexer = Lexer(source)

    try:
        tokens = lexer.tokenize()

        print("Line  Column  Token              Value")
        print("------------------------------------------")

        for token in tokens:
            print(token)

    except LexicalError as error:
        print(error, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()