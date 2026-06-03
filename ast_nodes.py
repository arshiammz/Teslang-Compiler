from dataclasses import dataclass
from typing import List, Optional, Any


@dataclass
class Program:
    functions: List[Any]


@dataclass
class FunctionDecl:
    name: str
    return_type: str
    params: List[Any]
    body: List[Any]
    line: int
    column: int


@dataclass
class Param:
    name: str
    param_type: str
    line: int
    column: int


@dataclass
class VarDecl:
    name: str
    var_type: str
    initializer: Optional[Any]
    line: int
    column: int


@dataclass
class ReturnStmt:
    value: Optional[Any]
    line: int
    column: int


@dataclass
class ExprStmt:
    expr: Any
    line: int
    column: int


@dataclass
class BlockStmt:
    statements: List[Any]
    line: int
    column: int


@dataclass
class IfStmt:
    condition: Any
    then_body: List[Any]
    else_body: Optional[List[Any]]
    line: int
    column: int


@dataclass
class WhileStmt:
    condition: Any
    body: List[Any]
    line: int
    column: int


@dataclass
class DoWhileStmt:
    body: List[Any]
    condition: Any
    line: int
    column: int


@dataclass
class ForStmt:
    iterator: str
    start_expr: Any
    end_expr: Any
    body: List[Any]
    line: int
    column: int


@dataclass
class Assignment:
    name: str
    value: Any
    line: int
    column: int


@dataclass
class IndexAssignment:
    target: Any
    index: Any
    value: Any
    line: int
    column: int


@dataclass
class BinaryExpr:
    left: Any
    operator: str
    right: Any
    line: int
    column: int


@dataclass
class TernaryExpr:
    condition: Any
    true_expr: Any
    false_expr: Any
    line: int
    column: int


@dataclass
class UnaryExpr:
    operator: str
    operand: Any
    line: int
    column: int


@dataclass
class Literal:
    value: Any
    literal_type: str
    line: int
    column: int


@dataclass
class Identifier:
    name: str
    line: int
    column: int


@dataclass
class FunctionCall:
    name: str
    args: List[Any]
    line: int
    column: int


@dataclass
class IndexExpr:
    target: Any
    index: Any
    line: int
    column: int


@dataclass
class ListExpr:
    elements: List[Any]
    line: int
    column: int