from dataclasses import dataclass
from token_type import TokenType


@dataclass(frozen=True)
class Token:
    type: TokenType
    value: str
    line: int
    column: int

    def display_value(self) -> str:
        return (
            self.value
            .replace("\\", "\\\\")
            .replace("\n", "\\n")
            .replace("\t", "\\t")
            .replace("\r", "\\r")
        )

    def __str__(self) -> str:
        return f"{self.line:<5} {self.column:<7} {self.type.name:<18} {self.display_value()}"