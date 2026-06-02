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

    def current_char(self):
        pass

    def peek(self, offset=1):
        pass

    def advance(self):
        pass

    def add_token(self, token_type, value, line, column):
        pass

    def tokenize(self):
        pass