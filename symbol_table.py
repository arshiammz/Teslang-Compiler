from dataclasses import dataclass
from typing import List, Optional, Any


@dataclass
class Symbol:
    name: str
    symbol_type: str
    kind: str
    initialized: bool = True
    params: Optional[List[str]] = None
    node: Optional[Any] = None


class SymbolTable:
    def __init__(self):
        self.scopes = [{}]

    def push_scope(self):
        self.scopes.append({})

    def pop_scope(self):
        if len(self.scopes) == 1:
            raise RuntimeError("Cannot pop global scope")
        self.scopes.pop()

    def define(self, symbol: Symbol) -> bool:
        current_scope = self.scopes[-1]

        if symbol.name in current_scope:
            return False

        current_scope[symbol.name] = symbol
        return True

    def lookup(self, name: str) -> Optional[Symbol]:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]

        return None

    def lookup_current_scope(self, name: str) -> Optional[Symbol]:
        return self.scopes[-1].get(name)