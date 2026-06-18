from errors import SemanticError
from symbol_table import SymbolTable, Symbol
from ast_nodes import (
    Program,
    FunctionDecl,
    VarDecl,
    ReturnStmt,
    ExprStmt,
    BlockStmt,
    IfStmt,
    WhileStmt,
    DoWhileStmt,
    ForStmt,
    Assignment,
    IndexAssignment,
    BinaryExpr,
    TernaryExpr,
    UnaryExpr,
    Literal,
    Identifier,
    FunctionCall,
    IndexExpr,
    ListExpr,
)


class SemanticAnalyzer:
    def __init__(self):
        self.symbol_table = SymbolTable()
        self.functions = {}
        self.current_function = None
        self.current_return_type = None

        self.builtins = {
            "scan": {
                "return_type": "int",
                "params": [],
                "variadic": False,
            },
            "print": {
                "return_type": "null",
                "params": ["printable"],
                "variadic": False,
            },
            "list": {
                "return_type": "vector",
                "params": ["int"],
                "variadic": False,
            },
            "length": {
                "return_type": "int",
                "params": ["vector"],
                "variadic": False,
            },
            "exit": {
                "return_type": "null",
                "params": ["int"],
                "variadic": False,
            },
        }

        self.printable_types = {"int", "bool", "str", "mstr"}

    def normalize_type(self, type_name: str) -> str:
        if type_name == "void":
            return "null"
        return type_name

    def analyze(self, program: Program):
        self.collect_functions(program)
        self.check_main_function()

        for function in program.functions:
            self.visit_function(function)

    def snapshot_initialization(self):
        """
        Capture the initialized/uninitialized state of all currently visible
        symbols.  This is used for definite-assignment analysis around control
        flow.  Declarations inside temporary branch/loop scopes are intentionally
        ignored when the snapshot is restored or merged.
        """
        snapshot = {}

        for scope in self.symbol_table.scopes:
            for symbol in scope.values():
                snapshot[id(symbol)] = (symbol, symbol.initialized)

        return snapshot

    def restore_initialization(self, snapshot):
        for symbol, initialized in snapshot.values():
            symbol.initialized = initialized

    def get_initialized_from_snapshot(self, snapshot, symbol_id, default=False):
        if symbol_id not in snapshot:
            return default
        return snapshot[symbol_id][1]

    def analyze_scoped_statements_from_snapshot(self, statements, snapshot):
        """
        Analyze a branch/loop body from a known incoming initialization state.
        The caller receives the outgoing state, but the global analyzer state is
        restored to the incoming state afterwards.
        """
        self.restore_initialization(snapshot)
        self.symbol_table.push_scope()

        has_return = False
        for statement in statements:
            if self.visit_statement(statement):
                has_return = True

        outgoing_snapshot = self.snapshot_initialization()
        self.symbol_table.pop_scope()
        self.restore_initialization(snapshot)

        return has_return, outgoing_snapshot

    def merge_if_initialization(
        self,
        incoming_snapshot,
        then_snapshot,
        else_snapshot,
        then_returns,
        else_returns,
    ):
        """
        Merge definite-assignment information after an if/else.

        A variable is definitely initialized after the if only if it is
        initialized on every path that can continue past the if.  If one branch
        always returns, only the other branch contributes to the continuing
        state.  If there is no else branch, the implicit else path is the
        incoming state.
        """
        for symbol_id, (symbol, incoming_initialized) in incoming_snapshot.items():
            then_initialized = self.get_initialized_from_snapshot(
                then_snapshot,
                symbol_id,
                incoming_initialized,
            )
            else_initialized = self.get_initialized_from_snapshot(
                else_snapshot,
                symbol_id,
                incoming_initialized,
            )

            if then_returns and else_returns:
                symbol.initialized = incoming_initialized
            elif then_returns:
                symbol.initialized = else_initialized
            elif else_returns:
                symbol.initialized = then_initialized
            else:
                symbol.initialized = then_initialized and else_initialized

    def collect_functions(self, program: Program):
        for function in program.functions:
            if function.name in self.functions:
                raise SemanticError(
                    f"Function '{function.name}' is already defined",
                    function.line,
                    function.column,
                )

            if function.name in self.builtins:
                raise SemanticError(
                    f"Function name '{function.name}' conflicts with built-in function",
                    function.line,
                    function.column,
                )

            return_type = self.normalize_type(function.return_type)
            param_types = [
                self.normalize_type(param.param_type)
                for param in function.params
            ]

            self.functions[function.name] = {
                "return_type": return_type,
                "params": param_types,
                "node": function,
            }

    def check_main_function(self):
        if "main" not in self.functions:
            raise SemanticError(
                "Program must contain a 'main' function",
                0,
                0,
            )

        main_signature = self.functions["main"]
        main_node = main_signature["node"]

        if len(main_signature["params"]) != 0:
            raise SemanticError(
                "Function 'main' must not have parameters",
                main_node.line,
                main_node.column,
            )

        if main_signature["return_type"] not in ("int", "null"):
            raise SemanticError(
                "Function 'main' return type must be 'int' or 'null'",
                main_node.line,
                main_node.column,
            )

    def visit_function(self, function: FunctionDecl):
        previous_function = self.current_function
        previous_return_type = self.current_return_type

        self.current_function = function
        self.current_return_type = self.normalize_type(function.return_type)

        self.symbol_table.push_scope()

        seen_params = set()

        for param in function.params:
            if param.name in seen_params:
                raise SemanticError(
                    f"Parameter '{param.name}' is already defined",
                    param.line,
                    param.column,
                )

            seen_params.add(param.name)

            self.symbol_table.define(
                Symbol(
                    name=param.name,
                    symbol_type=self.normalize_type(param.param_type),
                    kind="param",
                    initialized=True,
                    node=param,
                )
            )

        has_return = False

        for statement in function.body:
            if self.visit_statement(statement):
                has_return = True

        if self.current_return_type != "null" and not has_return:
            raise SemanticError(
                f"Function '{function.name}' must return a value of type '{self.current_return_type}'",
                function.line,
                function.column,
            )

        self.symbol_table.pop_scope()

        self.current_function = previous_function
        self.current_return_type = previous_return_type

    def visit_statement(self, statement) -> bool:
        if isinstance(statement, VarDecl):
            self.visit_var_decl(statement)
            return False

        if isinstance(statement, ReturnStmt):
            self.visit_return(statement)
            return True

        if isinstance(statement, ExprStmt):
            self.evaluate_expr(statement.expr)
            return False

        if isinstance(statement, BlockStmt):
            self.symbol_table.push_scope()

            has_return = False
            for stmt in statement.statements:
                if self.visit_statement(stmt):
                    has_return = True

            self.symbol_table.pop_scope()
            return has_return

        if isinstance(statement, IfStmt):
            condition_type = self.evaluate_expr(statement.condition)

            if condition_type != "bool":
                raise SemanticError(
                    "If condition must be bool",
                    statement.line,
                    statement.column,
                )

            incoming_snapshot = self.snapshot_initialization()
            then_returns, then_snapshot = self.analyze_scoped_statements_from_snapshot(
                statement.then_body,
                incoming_snapshot,
            )

            else_returns = False
            else_snapshot = incoming_snapshot
            if statement.else_body is not None:
                else_returns, else_snapshot = self.analyze_scoped_statements_from_snapshot(
                    statement.else_body,
                    incoming_snapshot,
                )

            self.merge_if_initialization(
                incoming_snapshot,
                then_snapshot,
                else_snapshot,
                then_returns,
                else_returns,
            )

            return then_returns and else_returns

        if isinstance(statement, WhileStmt):
            condition_type = self.evaluate_expr(statement.condition)

            if condition_type != "bool":
                raise SemanticError(
                    "While condition must be bool",
                    statement.line,
                    statement.column,
                )

            incoming_snapshot = self.snapshot_initialization()
            self.analyze_scoped_statements_from_snapshot(
                statement.body,
                incoming_snapshot,
            )
            self.restore_initialization(incoming_snapshot)
            return False

        if isinstance(statement, DoWhileStmt):
            self.visit_scoped_statements(statement.body)

            condition_type = self.evaluate_expr(statement.condition)

            if condition_type != "bool":
                raise SemanticError(
                    "Do-while condition must be bool",
                    statement.line,
                    statement.column,
                )

            return False

        if isinstance(statement, ForStmt):
            start_type = self.evaluate_expr(statement.start_expr)
            end_type = self.evaluate_expr(statement.end_expr)

            if start_type != "int" or end_type != "int":
                raise SemanticError(
                    "For range expressions must be int",
                    statement.line,
                    statement.column,
                )

            incoming_snapshot = self.snapshot_initialization()
            self.symbol_table.push_scope()

            self.symbol_table.define(
                Symbol(
                    name=statement.iterator,
                    symbol_type="int",
                    kind="var",
                    initialized=True,
                    node=statement,
                )
            )

            has_return = False
            for stmt in statement.body:
                if self.visit_statement(stmt):
                    has_return = True

            self.symbol_table.pop_scope()
            self.restore_initialization(incoming_snapshot)
            return has_return

        if isinstance(statement, FunctionDecl):
            raise SemanticError(
                "Nested function declarations are not allowed",
                statement.line,
                statement.column,
            )

        raise SemanticError(
            f"Unknown statement type: {type(statement).__name__}",
            0,
            0,
        )

    def visit_scoped_statements(self, statements) -> bool:
        self.symbol_table.push_scope()

        has_return = False

        for statement in statements:
            if self.visit_statement(statement):
                has_return = True

        self.symbol_table.pop_scope()

        return has_return

    def visit_var_decl(self, statement: VarDecl):
        if self.symbol_table.lookup_current_scope(statement.name) is not None:
            raise SemanticError(
                f"Variable '{statement.name}' is already defined in this scope",
                statement.line,
                statement.column,
            )

        var_type = self.normalize_type(statement.var_type)
        initialized = statement.initializer is not None

        if statement.initializer is not None:
            initializer_type = self.evaluate_expr(statement.initializer)

            if not self.is_assignable(var_type, initializer_type):
                raise SemanticError(
                    f"Cannot assign value of type '{initializer_type}' to variable '{statement.name}' of type '{var_type}'",
                    statement.line,
                    statement.column,
                )

        self.symbol_table.define(
            Symbol(
                name=statement.name,
                symbol_type=var_type,
                kind="var",
                initialized=initialized,
                node=statement,
            )
        )

    def visit_return(self, statement: ReturnStmt):
        expected_type = self.current_return_type

        if statement.value is None:
            if expected_type != "null":
                raise SemanticError(
                    f"Function '{self.current_function.name}' must return a value of type '{expected_type}'",
                    statement.line,
                    statement.column,
                )

            return

        value_type = self.evaluate_expr(statement.value)

        if expected_type == "null":
            if (
                self.current_function is not None
                and self.current_function.name == "main"
                and value_type == "int"
            ):
                return

            raise SemanticError(
                "Null function cannot return a value",
                statement.line,
                statement.column,
            )

        if not self.is_assignable(expected_type, value_type):
            raise SemanticError(
                f"Return type mismatch: expected '{expected_type}', got '{value_type}'",
                statement.line,
                statement.column,
            )

    def evaluate_expr(self, expr) -> str:
        if isinstance(expr, Literal):
            return self.normalize_type(expr.literal_type)

        if isinstance(expr, Identifier):
            symbol = self.symbol_table.lookup(expr.name)

            if symbol is None:
                raise SemanticError(
                    f"Variable '{expr.name}' is not defined",
                    expr.line,
                    expr.column,
                )

            if not symbol.initialized:
                raise SemanticError(
                    f"Variable '{expr.name}' is used before initialization",
                    expr.line,
                    expr.column,
                )

            return symbol.symbol_type

        if isinstance(expr, Assignment):
            symbol = self.symbol_table.lookup(expr.name)

            if symbol is None:
                raise SemanticError(
                    f"Variable '{expr.name}' is not defined",
                    expr.line,
                    expr.column,
                )

            value_type = self.evaluate_expr(expr.value)

            if not self.is_assignable(symbol.symbol_type, value_type):
                raise SemanticError(
                    f"Cannot assign value of type '{value_type}' to variable '{expr.name}' of type '{symbol.symbol_type}'",
                    expr.line,
                    expr.column,
                )

            symbol.initialized = True
            return symbol.symbol_type

        if isinstance(expr, IndexAssignment):
            return self.evaluate_index_assignment(expr)

        if isinstance(expr, BinaryExpr):
            return self.evaluate_binary_expr(expr)

        if isinstance(expr, UnaryExpr):
            return self.evaluate_unary_expr(expr)

        if isinstance(expr, TernaryExpr):
            condition_type = self.evaluate_expr(expr.condition)

            if condition_type != "bool":
                raise SemanticError(
                    "Ternary condition must be bool",
                    expr.line,
                    expr.column,
                )

            true_type = self.evaluate_expr(expr.true_expr)
            false_type = self.evaluate_expr(expr.false_expr)

            if not self.is_assignable(true_type, false_type):
                raise SemanticError(
                    f"Ternary branches must have same type, got '{true_type}' and '{false_type}'",
                    expr.line,
                    expr.column,
                )

            return true_type

        if isinstance(expr, FunctionCall):
            return self.evaluate_function_call(expr)

        if isinstance(expr, IndexExpr):
            target_type = self.evaluate_expr(expr.target)
            index_type = self.evaluate_expr(expr.index)

            if index_type != "int":
                raise SemanticError(
                    "Index expression must be int",
                    expr.line,
                    expr.column,
                )

            if target_type == "vector":
                return "int"

            if target_type in ("str", "mstr"):
                return "str"

            raise SemanticError(
                f"Type '{target_type}' is not indexable",
                expr.line,
                expr.column,
            )

        if isinstance(expr, ListExpr):
            for element in expr.elements:
                element_type = self.evaluate_expr(element)

                if element_type != "int":
                    raise SemanticError(
                        "Vector elements must be int",
                        expr.line,
                        expr.column,
                    )

            return "vector"

        raise SemanticError(
            f"Unknown expression type: {type(expr).__name__}",
            0,
            0,
        )

    def evaluate_index_assignment(self, expr: IndexAssignment) -> str:
        target_type = self.evaluate_expr(expr.target)
        index_type = self.evaluate_expr(expr.index)

        if index_type != "int":
            raise SemanticError(
                "Index expression must be int",
                expr.line,
                expr.column,
            )

        value_type = self.evaluate_expr(expr.value)

        if target_type == "vector":
            expected_type = "int"

        elif target_type == "mstr":
            expected_type = "str"

        elif target_type == "str":
            raise SemanticError(
                "Type 'str' does not support indexed assignment",
                expr.line,
                expr.column,
            )

        else:
            raise SemanticError(
                f"Type '{target_type}' does not support indexed assignment",
                expr.line,
                expr.column,
            )

        if not self.is_assignable(expected_type, value_type):
            raise SemanticError(
                f"Cannot assign value of type '{value_type}' to indexed element of type '{expected_type}'",
                expr.line,
                expr.column,
            )

        return expected_type

    def evaluate_binary_expr(self, expr: BinaryExpr) -> str:
        left_type = self.evaluate_expr(expr.left)
        right_type = self.evaluate_expr(expr.right)
        op = expr.operator

        if op in ("+", "-", "*", "/", "%"):
            if left_type == "int" and right_type == "int":
                return "int"

            raise SemanticError(
                f"Operator '{op}' requires int operands",
                expr.line,
                expr.column,
            )

        if op in (">", ">=", "<", "<="):
            if left_type == "int" and right_type == "int":
                return "bool"

            raise SemanticError(
                f"Operator '{op}' requires int operands",
                expr.line,
                expr.column,
            )

        if op in ("==", "!="):
            if self.is_assignable(left_type, right_type):
                return "bool"

            raise SemanticError(
                f"Operator '{op}' requires operands of same type",
                expr.line,
                expr.column,
            )

        if op in ("&&", "||"):
            if left_type == "bool" and right_type == "bool":
                return "bool"

            raise SemanticError(
                f"Operator '{op}' requires bool operands",
                expr.line,
                expr.column,
            )

        raise SemanticError(
            f"Unknown binary operator '{op}'",
            expr.line,
            expr.column,
        )

    def evaluate_unary_expr(self, expr: UnaryExpr) -> str:
        operand_type = self.evaluate_expr(expr.operand)
        op = expr.operator

        if op in ("+", "-"):
            if operand_type == "int":
                return "int"

            raise SemanticError(
                f"Unary operator '{op}' requires int operand",
                expr.line,
                expr.column,
            )

        if op == "!":
            if operand_type == "bool":
                return "bool"

            raise SemanticError(
                "Unary operator '!' requires bool operand",
                expr.line,
                expr.column,
            )

        raise SemanticError(
            f"Unknown unary operator '{op}'",
            expr.line,
            expr.column,
        )

    def evaluate_function_call(self, expr: FunctionCall) -> str:
        if expr.name == "exit" and self.current_function is not None:
            if self.current_function.name != "main":
                raise SemanticError(
                    "exit() can only be used inside the 'main' function",
                    expr.line,
                    expr.column,
                )

        if expr.name in self.builtins:
            signature = self.builtins[expr.name]
            return self.check_call_signature(
                expr,
                signature["params"],
                signature["return_type"],
            )

        if expr.name not in self.functions:
            raise SemanticError(
                f"Function '{expr.name}' is not defined",
                expr.line,
                expr.column,
            )

        signature = self.functions[expr.name]

        return self.check_call_signature(
            expr,
            signature["params"],
            signature["return_type"],
        )

    def check_call_signature(self, expr: FunctionCall, param_types, return_type) -> str:
        if len(expr.args) != len(param_types):
            raise SemanticError(
                f"Function '{expr.name}' expects {len(param_types)} argument(s), got {len(expr.args)}",
                expr.line,
                expr.column,
            )

        for index, arg in enumerate(expr.args):
            arg_type = self.evaluate_expr(arg)
            expected_type = param_types[index]

            if expected_type == "any":
                continue

            if expected_type == "printable":
                if arg_type in self.printable_types:
                    continue

                allowed = ", ".join(sorted(self.printable_types))
                raise SemanticError(
                    f"Argument {index + 1} of function '{expr.name}' must be printable ({allowed}), got '{arg_type}'",
                    expr.line,
                    expr.column,
                )

            if not self.is_assignable(expected_type, arg_type):
                raise SemanticError(
                    f"Argument {index + 1} of function '{expr.name}' must be '{expected_type}', got '{arg_type}'",
                    expr.line,
                    expr.column,
                )

        return self.normalize_type(return_type)

    def is_assignable(self, target_type: str, value_type: str) -> bool:
        target_type = self.normalize_type(target_type)
        value_type = self.normalize_type(value_type)

        return target_type == value_type