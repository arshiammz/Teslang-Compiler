from tokens import Token
from token_type import (
    TokenType,
    KEYWORDS,
    MULTI_CHAR_TOKENS,
    SINGLE_CHAR_TOKENS,
)
from errors import LexicalError


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens = []

    def is_at_end(self) -> bool:
        return self.pos >= len(self.source)

    def current_char(self):
        if self.is_at_end():
            return None
        return self.source[self.pos]

    def peek(self, offset=1):
        index = self.pos + offset
        if index >= len(self.source):
            return None
        return self.source[index]

    def advance(self):
        ch = self.current_char()

        if ch is None:
            return None

        self.pos += 1

        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

        return ch

    def add_token(self, token_type: TokenType, value: str, line: int, column: int):
        token = Token(token_type, value, line, column)
        self.tokens.append(token)

    def skip_whitespace(self):
        while not self.is_at_end():
            ch = self.current_char()

            if ch in (" ", "\t", "\r", "\n"):
                self.advance()
            else:
                break

    def is_identifier_start(self, ch) -> bool:
        return ch is not None and (
            ("a" <= ch <= "z") or
            ("A" <= ch <= "Z") or
            ch == "_"
        )

    def is_identifier_part(self, ch) -> bool:
        return ch is not None and (
            ("a" <= ch <= "z") or
            ("A" <= ch <= "Z") or
            ("0" <= ch <= "9") or
            ch == "_"
        )

    def read_identifier_or_keyword(self):
        start_line = self.line
        start_column = self.column
        value = ""

        while self.is_identifier_part(self.current_char()):
            value += self.advance()

        token_type = KEYWORDS.get(value, TokenType.ID)
        self.add_token(token_type, value, start_line, start_column)

    def is_digit(self, ch) -> bool:
        return ch is not None and ch.isdigit()

    def read_number(self):
        start_line = self.line
        start_column = self.column
        value = ""

        while self.is_digit(self.current_char()):
            value += self.advance()

        self.add_token(TokenType.NUMBER, value, start_line, start_column)

    def read_operator_or_symbol(self) -> bool:
        start_line = self.line
        start_column = self.column

        two_chars = self.current_char()
        next_char = self.peek()

        if next_char is not None:
            two_chars += next_char

            if two_chars in MULTI_CHAR_TOKENS:
                self.advance()
                self.advance()
                self.add_token(
                    MULTI_CHAR_TOKENS[two_chars],
                    two_chars,
                    start_line,
                    start_column
                )
                return True

        ch = self.current_char()

        if ch in SINGLE_CHAR_TOKENS:
            self.advance()
            self.add_token(
                SINGLE_CHAR_TOKENS[ch],
                ch,
                start_line,
                start_column
            )
            return True

        return False

    def skip_comment(self):
        start_line = self.line
        start_column = self.column

        self.advance()
        self.advance()

        depth = 1

        while depth > 0:
            if self.is_at_end():
                raise LexicalError(
                    "Unterminated comment",
                    start_line,
                    start_column
                )

            ch = self.current_char()
            next_char = self.peek()

            if ch == "<" and next_char == "/":
                self.advance()
                self.advance()
                depth += 1

            elif ch == "/" and next_char == ">":
                self.advance()
                self.advance()
                depth -= 1

            else:
                self.advance()

    def read_string(self):
        start_line = self.line
        start_column = self.column

        quote = self.current_char()
        value = ""

        self.advance()

        while not self.is_at_end():
            ch = self.current_char()

            if ch == quote:
                self.advance()
                self.add_token(TokenType.STRING, value, start_line, start_column)
                return

            if ch == "\n":
                raise LexicalError(
                    "Unterminated string",
                    start_line,
                    start_column
                )

            if ch == "\\":
                value += self.advance()

                if self.is_at_end():
                    raise LexicalError(
                        "Unterminated string",
                        start_line,
                        start_column
                    )

                value += self.advance()
                continue

            value += self.advance()

        raise LexicalError(
            "Unterminated string",
            start_line,
            start_column
        )

    def read_multiline_string(self):
        start_line = self.line
        start_column = self.column
        value = ""

        self.advance()
        self.advance()
        self.advance()

        while not self.is_at_end():
            ch = self.current_char()

            if ch == '"' and self.peek() == '"' and self.peek(2) == '"':
                self.advance()
                self.advance()
                self.advance()
                self.add_token(TokenType.MSTRING, value, start_line, start_column)
                return

            value += self.advance()

        raise LexicalError(
            "Unterminated multi-line string",
            start_line,
            start_column
        )

    def tokenize(self):
        while not self.is_at_end():
            self.skip_whitespace()

            if self.is_at_end():
                break

            ch = self.current_char()
            start_line = self.line
            start_column = self.column

            if ch == "<" and self.peek() == "/":
                self.skip_comment()
                continue

            if ch == '"' and self.peek() == '"' and self.peek(2) == '"':
                self.read_multiline_string()
                continue

            if ch == '"' or ch == "'":
                self.read_string()
                continue

            if self.is_identifier_start(ch):
                self.read_identifier_or_keyword()
                continue

            if self.is_digit(ch):
                self.read_number()
                continue

            if self.read_operator_or_symbol():
                continue

            raise LexicalError(
                f"Unexpected character '{ch}'",
                start_line,
                start_column
            )

        self.add_token(TokenType.EOF, "", self.line, self.column)
        return self.tokens