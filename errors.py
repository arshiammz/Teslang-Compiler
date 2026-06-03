class LexicalError(Exception):
    def __init__(self, message: str, line: int, column: int):
        self.message = message
        self.line = line
        self.column = column

        super().__init__(
            f"LexicalError at line {line}, column {column}: {message}"
        )


class ParserError(Exception):
    def __init__(self, message: str, line: int, column: int):
        self.message = message
        self.line = line
        self.column = column

        super().__init__(
            f"ParserError at line {line}, column {column}: {message}"
        )


class SemanticError(Exception):
    def __init__(self, message: str, line: int, column: int):
        self.message = message
        self.line = line
        self.column = column

        super().__init__(
            f"SemanticError at line {line}, column {column}: {message}"
        )


class CodeGenError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(f"CodeGenError: {message}")