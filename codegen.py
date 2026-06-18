from errors import CodeGenError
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


class CodeGenerator:
    WORD_SIZE = 8

    def __init__(self):
        self.lines = []
        self.label_counter = 0
        self.temp_counter = 0
        self.scopes = []
        self.current_function = None

    def generate(self, program: Program) -> str:
        self.reject_unsupported_backend_features(program)
        self.lines = []

        for function in program.functions:
            self.generate_function(function)

        return "\n".join(self.lines) + "\n"

    def normalize_type(self, type_name: str) -> str:
        if type_name == "void":
            return "null"
        return type_name

    def reject_unsupported_backend_features(self, program: Program):
        """
        The TesLang front-end recognizes str/mstr, but the provided TSVM target
        has only integer registers, memory words, and integer I/O.  Reject these
        features before emitting partial or misleading IR.
        """
        for function in program.functions:
            if self.normalize_type(function.return_type) in ("str", "mstr"):
                raise CodeGenError(
                    "TSVM backend does not support functions returning str/mstr"
                )

            for param in function.params:
                if self.normalize_type(param.param_type) in ("str", "mstr"):
                    raise CodeGenError(
                        "TSVM backend does not support str/mstr parameters"
                    )

            for statement in function.body:
                self.reject_unsupported_statement(statement)

    def reject_unsupported_statement(self, statement):
        if isinstance(statement, VarDecl):
            if self.normalize_type(statement.var_type) in ("str", "mstr"):
                raise CodeGenError(
                    "TSVM backend does not support str/mstr variables"
                )

            if statement.initializer is not None:
                self.reject_unsupported_expr(statement.initializer)
            return

        if isinstance(statement, ReturnStmt):
            if statement.value is not None:
                self.reject_unsupported_expr(statement.value)
            return

        if isinstance(statement, ExprStmt):
            self.reject_unsupported_expr(statement.expr)
            return

        if isinstance(statement, BlockStmt):
            for stmt in statement.statements:
                self.reject_unsupported_statement(stmt)
            return

        if isinstance(statement, IfStmt):
            self.reject_unsupported_expr(statement.condition)
            for stmt in statement.then_body:
                self.reject_unsupported_statement(stmt)
            if statement.else_body is not None:
                for stmt in statement.else_body:
                    self.reject_unsupported_statement(stmt)
            return

        if isinstance(statement, WhileStmt):
            self.reject_unsupported_expr(statement.condition)
            for stmt in statement.body:
                self.reject_unsupported_statement(stmt)
            return

        if isinstance(statement, DoWhileStmt):
            for stmt in statement.body:
                self.reject_unsupported_statement(stmt)
            self.reject_unsupported_expr(statement.condition)
            return

        if isinstance(statement, ForStmt):
            self.reject_unsupported_expr(statement.start_expr)
            self.reject_unsupported_expr(statement.end_expr)
            for stmt in statement.body:
                self.reject_unsupported_statement(stmt)
            return

        if isinstance(statement, FunctionDecl):
            raise CodeGenError("Nested function declarations are not supported")

    def reject_unsupported_expr(self, expr):
        if isinstance(expr, Literal):
            if self.normalize_type(expr.literal_type) in ("str", "mstr"):
                raise CodeGenError(
                    "TSVM backend does not support str/mstr literals"
                )
            return

        if isinstance(expr, Identifier):
            return

        if isinstance(expr, Assignment):
            self.reject_unsupported_expr(expr.value)
            return

        if isinstance(expr, IndexAssignment):
            self.reject_unsupported_expr(expr.target)
            self.reject_unsupported_expr(expr.index)
            self.reject_unsupported_expr(expr.value)
            return

        if isinstance(expr, BinaryExpr):
            self.reject_unsupported_expr(expr.left)
            self.reject_unsupported_expr(expr.right)
            return

        if isinstance(expr, UnaryExpr):
            self.reject_unsupported_expr(expr.operand)
            return

        if isinstance(expr, TernaryExpr):
            self.reject_unsupported_expr(expr.condition)
            self.reject_unsupported_expr(expr.true_expr)
            self.reject_unsupported_expr(expr.false_expr)
            return

        if isinstance(expr, FunctionCall):
            for arg in expr.args:
                self.reject_unsupported_expr(arg)
            return

        if isinstance(expr, IndexExpr):
            self.reject_unsupported_expr(expr.target)
            self.reject_unsupported_expr(expr.index)
            return

        if isinstance(expr, ListExpr):
            for element in expr.elements:
                self.reject_unsupported_expr(element)
            return

    def is_exit_call_expr(self, expr) -> bool:
        return isinstance(expr, FunctionCall) and expr.name == "exit"

    def emit(self, line: str = ""):
        self.lines.append(line)

    def new_label(self, prefix: str) -> str:
        self.label_counter += 1
        return f"{prefix}_{self.label_counter}"

    def new_reg(self) -> str:
        self.temp_counter += 1
        return f"r{self.temp_counter}"

    def push_scope(self):
        self.scopes.append({})

    def pop_scope(self):
        self.scopes.pop()

    def define_var(self, name: str, reg: str):
        self.scopes[-1][name] = reg

    def lookup_var(self, name: str):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def emit_const(self, value: int) -> str:
        reg = self.new_reg()
        self.emit(f"\tmov {reg}, {value}")
        return reg

    def generate_statements(self, statements) -> bool:
        """
        Generates statements until a guaranteed return is reached.
        Returns True if this block ends with a return.
        """
        for statement in statements:
            did_return = self.generate_statement(statement)

            if did_return:
                return True

        return False

    def generate_function(self, function: FunctionDecl):
        self.current_function = function
        self.temp_counter = len(function.params)
        self.scopes = []
        self.push_scope()

        self.emit(f"proc {function.name}")

        for index, param in enumerate(function.params, start=1):
            self.define_var(param.name, f"r{index}")

        has_explicit_ret = self.generate_statements(function.body)

        if not has_explicit_ret:
            self.emit("\tmov r0, 0")
            self.emit("\tret")

        self.pop_scope()
        self.emit("")

    def generate_statement(self, statement) -> bool:
        if isinstance(statement, VarDecl):
            reg = self.new_reg()
            self.define_var(statement.name, reg)

            if statement.initializer is not None:
                value_reg = self.generate_expr(statement.initializer)
                self.emit(f"\tmov {reg}, {value_reg}")
            else:
                self.emit(f"\tmov {reg}, 0")

            return False

        if isinstance(statement, ReturnStmt):
            if statement.value is None:
                self.emit("\tmov r0, 0")
            else:
                value_reg = self.generate_expr(statement.value)
                self.emit(f"\tmov r0, {value_reg}")

            self.emit("\tret")
            return True

        if isinstance(statement, ExprStmt):
            self.generate_expr(statement.expr)
            return self.is_exit_call_expr(statement.expr)

        if isinstance(statement, BlockStmt):
            self.push_scope()
            did_return = self.generate_statements(statement.statements)
            self.pop_scope()
            return did_return

        if isinstance(statement, IfStmt):
            else_label = self.new_label("else")
            end_label = self.new_label("endif")

            cond_reg = self.generate_expr(statement.condition)
            self.emit(f"\tjz {cond_reg}, {else_label}")

            self.push_scope()
            then_returns = self.generate_statements(statement.then_body)
            self.pop_scope()

            if not then_returns:
                self.emit(f"\tjmp {end_label}")

            self.emit(f"{else_label}:")

            else_returns = False
            if statement.else_body is not None:
                self.push_scope()
                else_returns = self.generate_statements(statement.else_body)
                self.pop_scope()

            self.emit(f"{end_label}:")
            return then_returns and else_returns

        if isinstance(statement, WhileStmt):
            start_label = self.new_label("while_start")
            end_label = self.new_label("while_end")

            self.emit(f"{start_label}:")

            cond_reg = self.generate_expr(statement.condition)
            self.emit(f"\tjz {cond_reg}, {end_label}")

            self.push_scope()
            self.generate_statements(statement.body)
            self.pop_scope()

            self.emit(f"\tjmp {start_label}")
            self.emit(f"{end_label}:")
            return False

        if isinstance(statement, DoWhileStmt):
            start_label = self.new_label("do_start")

            self.emit(f"{start_label}:")

            self.push_scope()
            self.generate_statements(statement.body)
            self.pop_scope()

            cond_reg = self.generate_expr(statement.condition)
            self.emit(f"\tjnz {cond_reg}, {start_label}")
            return False

        if isinstance(statement, ForStmt):
            start_label = self.new_label("for_start")
            end_label = self.new_label("for_end")

            self.push_scope()

            iterator_reg = self.new_reg()
            self.define_var(statement.iterator, iterator_reg)

            start_reg = self.generate_expr(statement.start_expr)
            end_reg = self.generate_expr(statement.end_expr)
            one_reg = self.emit_const(1)

            self.emit(f"\tmov {iterator_reg}, {start_reg}")
            self.emit(f"{start_label}:")

            cond_reg = self.new_reg()
            self.emit(f"\tcmp< {cond_reg}, {iterator_reg}, {end_reg}")
            self.emit(f"\tjz {cond_reg}, {end_label}")

            self.generate_statements(statement.body)

            self.emit(f"\tadd {iterator_reg}, {iterator_reg}, {one_reg}")
            self.emit(f"\tjmp {start_label}")
            self.emit(f"{end_label}:")

            self.pop_scope()
            return False

        raise CodeGenError(f"Unsupported statement: {type(statement).__name__}")

    def generate_expr(self, expr) -> str:
        if isinstance(expr, Literal):
            if expr.literal_type == "int":
                return self.emit_const(expr.value)

            if expr.literal_type == "bool":
                return self.emit_const(1 if expr.value else 0)

            raise CodeGenError(
                f"TSVM code generation does not support literal type '{expr.literal_type}'"
            )

        if isinstance(expr, Identifier):
            reg = self.lookup_var(expr.name)

            if reg is None:
                raise CodeGenError(f"Unknown variable '{expr.name}'")

            return reg

        if isinstance(expr, Assignment):
            target_reg = self.lookup_var(expr.name)

            if target_reg is None:
                raise CodeGenError(f"Unknown variable '{expr.name}'")

            value_reg = self.generate_expr(expr.value)
            self.emit(f"\tmov {target_reg}, {value_reg}")
            return target_reg

        if isinstance(expr, IndexAssignment):
            addr_reg = self.generate_index_address(expr.target, expr.index)
            value_reg = self.generate_expr(expr.value)
            self.emit(f"\tst {value_reg}, {addr_reg}")
            return value_reg

        if isinstance(expr, BinaryExpr):
            return self.generate_binary_expr(expr)

        if isinstance(expr, UnaryExpr):
            return self.generate_unary_expr(expr)

        if isinstance(expr, TernaryExpr):
            return self.generate_ternary_expr(expr)

        if isinstance(expr, FunctionCall):
            return self.generate_function_call(expr)

        if isinstance(expr, IndexExpr):
            addr_reg = self.generate_index_address(expr.target, expr.index)
            dst_reg = self.new_reg()
            self.emit(f"\tld {dst_reg}, {addr_reg}")
            return dst_reg

        if isinstance(expr, ListExpr):
            size_reg = self.emit_const(len(expr.elements))
            vector_reg = self.generate_list_alloc(size_reg)

            for index, element in enumerate(expr.elements):
                value_reg = self.generate_expr(element)
                index_reg = self.emit_const(index)
                addr_reg = self.generate_vector_address(vector_reg, index_reg)
                self.emit(f"\tst {value_reg}, {addr_reg}")

            return vector_reg

        raise CodeGenError(f"Unsupported expression: {type(expr).__name__}")

    def generate_binary_expr(self, expr: BinaryExpr) -> str:
        left_reg = self.generate_expr(expr.left)
        right_reg = self.generate_expr(expr.right)
        dst_reg = self.new_reg()
        op = expr.operator

        op_map = {
            "+": "add",
            "-": "sub",
            "*": "mul",
            "/": "div",
            "%": "mod",
            ">": "cmp>",
            ">=": "cmp>=",
            "<": "cmp<",
            "<=": "cmp<=",
            "==": "cmp==",
        }

        if op in op_map:
            self.emit(f"\t{op_map[op]} {dst_reg}, {left_reg}, {right_reg}")
            return dst_reg

        if op == "!=":
            eq_reg = self.new_reg()
            zero_reg = self.emit_const(0)
            self.emit(f"\tcmp== {eq_reg}, {left_reg}, {right_reg}")
            self.emit(f"\tcmp== {dst_reg}, {eq_reg}, {zero_reg}")
            return dst_reg

        if op == "&&":
            self.emit(f"\tmul {dst_reg}, {left_reg}, {right_reg}")
            return dst_reg

        if op == "||":
            sum_reg = self.new_reg()
            zero_reg = self.emit_const(0)
            self.emit(f"\tadd {sum_reg}, {left_reg}, {right_reg}")
            self.emit(f"\tcmp> {dst_reg}, {sum_reg}, {zero_reg}")
            return dst_reg

        raise CodeGenError(f"Unsupported binary operator '{op}'")

    def generate_unary_expr(self, expr: UnaryExpr) -> str:
        operand_reg = self.generate_expr(expr.operand)
        dst_reg = self.new_reg()
        op = expr.operator

        if op == "+":
            self.emit(f"\tmov {dst_reg}, {operand_reg}")
            return dst_reg

        if op == "-":
            zero_reg = self.emit_const(0)
            self.emit(f"\tsub {dst_reg}, {zero_reg}, {operand_reg}")
            return dst_reg

        if op == "!":
            zero_reg = self.emit_const(0)
            self.emit(f"\tcmp== {dst_reg}, {operand_reg}, {zero_reg}")
            return dst_reg

        raise CodeGenError(f"Unsupported unary operator '{op}'")

    def generate_ternary_expr(self, expr: TernaryExpr) -> str:
        false_label = self.new_label("ternary_false")
        end_label = self.new_label("ternary_end")
        result_reg = self.new_reg()

        cond_reg = self.generate_expr(expr.condition)
        self.emit(f"\tjz {cond_reg}, {false_label}")

        true_reg = self.generate_expr(expr.true_expr)
        self.emit(f"\tmov {result_reg}, {true_reg}")
        self.emit(f"\tjmp {end_label}")

        self.emit(f"{false_label}:")
        false_reg = self.generate_expr(expr.false_expr)
        self.emit(f"\tmov {result_reg}, {false_reg}")

        self.emit(f"{end_label}:")
        return result_reg

    def generate_function_call(self, expr: FunctionCall) -> str:
        if expr.name == "scan":
            dst_reg = self.new_reg()
            self.emit(f"\tcall iget, {dst_reg}")
            return dst_reg

        if expr.name == "print":
            arg_reg = self.generate_expr(expr.args[0])
            self.emit(f"\tcall iput, {arg_reg}")
            return arg_reg

        if expr.name == "list":
            size_reg = self.generate_expr(expr.args[0])
            return self.generate_list_alloc(size_reg)

        if expr.name == "length":
            vector_reg = self.generate_expr(expr.args[0])
            dst_reg = self.new_reg()
            self.emit(f"\tld {dst_reg}, {vector_reg}")
            return dst_reg

        if expr.name == "exit":
            value_reg = self.generate_expr(expr.args[0])
            self.emit(f"\tmov r0, {value_reg}")
            self.emit("\tret")
            return value_reg

        dst_reg = self.new_reg()
        arg_regs = [self.generate_expr(arg) for arg in expr.args]

        if arg_regs:
            self.emit(f"\tcall {expr.name}, {dst_reg}, {', '.join(arg_regs)}")
        else:
            self.emit(f"\tcall {expr.name}, {dst_reg}")

        return dst_reg

    def generate_list_alloc(self, size_reg: str) -> str:
        one_reg = self.emit_const(1)
        element_count_reg = self.new_reg()
        bytes_reg = self.new_reg()
        word_size_reg = self.emit_const(self.WORD_SIZE)

        self.emit(f"\tadd {element_count_reg}, {size_reg}, {one_reg}")
        self.emit(f"\tmul {bytes_reg}, {element_count_reg}, {word_size_reg}")
        self.emit(f"\tcall mem, {bytes_reg}")
        self.emit(f"\tst {size_reg}, {bytes_reg}")

        return bytes_reg

    def generate_index_address(self, target_expr, index_expr) -> str:
        base_reg = self.generate_expr(target_expr)
        index_reg = self.generate_expr(index_expr)
        return self.generate_vector_address(base_reg, index_reg)

    def generate_vector_address(self, base_reg: str, index_reg: str) -> str:
        one_reg = self.emit_const(1)
        word_size_reg = self.emit_const(self.WORD_SIZE)
        shifted_index_reg = self.new_reg()
        offset_reg = self.new_reg()
        addr_reg = self.new_reg()

        self.emit(f"\tadd {shifted_index_reg}, {index_reg}, {one_reg}")
        self.emit(f"\tmul {offset_reg}, {shifted_index_reg}, {word_size_reg}")
        self.emit(f"\tadd {addr_reg}, {base_reg}, {offset_reg}")

        return addr_reg