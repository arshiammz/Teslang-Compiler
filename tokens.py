from dataclasses import dataclass
from token_type import TokenType


@dataclass(frozen=True)
class Token:
    type: TokenType
    value: str
    line: int
    column: int

    def __str__(self) -> str:
        return f"{self.line:<5} {self.column:<7} {self.type.name:<18} {self.value}"