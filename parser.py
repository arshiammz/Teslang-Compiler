from token_type import TokenType
from errors import ParserError
from ast_nodes import (
    Program,
    FunctionDecl,
    Param,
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


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def current(self):
        return self.tokens[self.pos]

    def previous(self):
        return self.tokens[self.pos - 1]

    def is_at_end(self) -> bool:
        return self.current().type == TokenType.EOF

    def advance(self):
        if not self.is_at_end():
            self.pos += 1
        return self.previous()

    def check(self, token_type: TokenType) -> bool:
        if self.is_at_end():
            return token_type == TokenType.EOF
        return self.current().type == token_type

    def check_any(self, *token_types: TokenType) -> bool:
        return any(self.check(token_type) for token_type in token_types)

    def match(self, *token_types: TokenType) -> bool:
        for token_type in token_types:
            if self.check(token_type):
                self.advance()
                return True
        return False

    def expect(self, token_type: TokenType, message: str):
        if self.check(token_type):
            return self.advance()

        token = self.current()
        raise ParserError(message, token.line, token.column)

    def peek_type(self, offset=1):
        index = self.pos + offset
        if index >= len(self.tokens):
            return TokenType.EOF
        return self.tokens[index].type

    def parse(self):
        return self.parse_program()

    def parse_program(self):
        functions = []

        while not self.is_at_end():
            functions.append(self.parse_function())

        return Program(functions)

    def parse_function(self):
        start = self.expect(TokenType.FUNK, "Expected 'funk' at function declaration")

        self.expect(TokenType.LESS_THAN, "Expected '<' before function return type")
        return_type = self.parse_type()
        self.expect(TokenType.GREATER_THAN, "Expected '>' after function return type")

        name_token = self.expect(TokenType.ID, "Expected function name")

        self.expect(TokenType.LPAREN, "Expected '(' after function name")
        params = self.parse_params()
        self.expect(TokenType.RPAREN, "Expected ')' after function parameters")

        if self.match(TokenType.LCURLYBR):
            body = self.parse_body_until(TokenType.RCURLYBR)
            self.expect(TokenType.RCURLYBR, "Expected '}' after function body")

            return FunctionDecl(
                name_token.value,
                return_type,
                params,
                body,
                start.line,
                start.column,
            )

        if self.match(TokenType.ARROW):
            return_token = self.expect(
                TokenType.RETURN,
                "Expected 'return' after '=>' in inline function"
            )

            value = None
            if not self.check(TokenType.SEMI_COLON):
                value = self.parse_expression()

            self.expect(
                TokenType.SEMI_COLON,
                "Expected ';' after inline function return value"
            )

            return FunctionDecl(
                name_token.value,
                return_type,
                params,
                [ReturnStmt(value, return_token.line, return_token.column)],
                start.line,
                start.column,
            )

        token = self.current()
        raise ParserError(
            "Expected function body '{...}' or inline return '=> return ...;'",
            token.line,
            token.column,
        )

    def parse_type(self) -> str:
        if self.match(TokenType.INT):
            return "int"
        if self.match(TokenType.VECTOR):
            return "vector"
        if self.match(TokenType.STR):
            return "str"
        if self.match(TokenType.MSTR):
            return "mstr"
        if self.match(TokenType.BOOL):
            return "bool"
        if self.match(TokenType.NULL):
            return "null"
        if self.match(TokenType.VOID):
            return "void"

        token = self.current()
        raise ParserError("Expected type", token.line, token.column)

    def parse_params(self):
        params = []

        if self.check(TokenType.RPAREN):
            return params

        while True:
            name_token = self.expect(TokenType.ID, "Expected parameter name")
            self.expect(TokenType.AS, "Expected 'as' after parameter name")
            param_type = self.parse_type()

            params.append(
                Param(name_token.value, param_type, name_token.line, name_token.column)
            )

            if not self.match(TokenType.COMMA):
                break

        return params

    def parse_body_until(self, *end_tokens):
        statements = []

        while not self.is_at_end() and not self.check_any(*end_tokens):
            statements.append(self.parse_statement())

        return statements

    def parse_statement(self):
        if self.check(TokenType.FUNK):
            return self.parse_function()

        if self.match(TokenType.RETURN):
            start = self.previous()

            value = None
            if not self.check(TokenType.SEMI_COLON):
                value = self.parse_expression()

            self.expect(TokenType.SEMI_COLON, "Expected ';' after return statement")
            return ReturnStmt(value, start.line, start.column)

        if self.match(TokenType.IF):
            return self.finish_if_statement(self.previous())

        if self.match(TokenType.WHILE):
            return self.finish_while_statement(self.previous())

        if self.match(TokenType.DO):
            return self.finish_do_while_statement(self.previous())

        if self.match(TokenType.FOR):
            return self.finish_for_statement(self.previous())

        if self.match(TokenType.BEGIN):
            start = self.previous()
            body = self.parse_body_until(TokenType.END)
            self.expect(TokenType.END, "Expected 'end' after block")
            return BlockStmt(body, start.line, start.column)

        if self.check(TokenType.ID) and self.peek_type() == TokenType.DBL_COLON:
            return self.parse_var_decl_statement()

        start = self.current()
        expr = self.parse_expression()
        self.expect(TokenType.SEMI_COLON, "Expected ';' after expression")
        return ExprStmt(expr, start.line, start.column)

    def parse_var_decl_statement(self):
        name_token = self.expect(TokenType.ID, "Expected variable name")
        self.expect(TokenType.DBL_COLON, "Expected '::' after variable name")

        var_type = self.parse_type()

        initializer = None
        if self.match(TokenType.EQ):
            initializer = self.parse_expression()

        self.expect(TokenType.SEMI_COLON, "Expected ';' after variable declaration")

        return VarDecl(
            name_token.value,
            var_type,
            initializer,
            name_token.line,
            name_token.column,
        )

    def finish_if_statement(self, start):
        self.expect(TokenType.LDBRACKET, "Expected '[[' after 'if'")
        condition = self.parse_expression()
        self.expect(TokenType.RDBRACKET, "Expected ']]' after if condition")
        self.expect(TokenType.BEGIN, "Expected 'begin' after if condition")

        then_body = self.parse_body_until(TokenType.ELSE, TokenType.ENDIF)

        else_body = None
        if self.match(TokenType.ELSE):
            else_body = self.parse_body_until(TokenType.ENDIF)

        self.expect(TokenType.ENDIF, "Expected 'endif' after if statement")

        return IfStmt(condition, then_body, else_body, start.line, start.column)

    def finish_while_statement(self, start):
        self.expect(TokenType.LDBRACKET, "Expected '[[' after 'while'")
        condition = self.parse_expression()
        self.expect(TokenType.RDBRACKET, "Expected ']]' after while condition")
        self.expect(TokenType.BEGIN, "Expected 'begin' after while condition")

        body = self.parse_body_until(TokenType.ENDWHILE)

        self.expect(TokenType.ENDWHILE, "Expected 'endwhile' after while body")

        return WhileStmt(condition, body, start.line, start.column)

    def finish_do_while_statement(self, start):
        self.expect(TokenType.BEGIN, "Expected 'begin' after 'do'")

        body = self.parse_body_until(TokenType.WHILE)

        self.expect(TokenType.WHILE, "Expected 'while' after do body")
        self.expect(TokenType.LDBRACKET, "Expected '[[' after 'while'")
        condition = self.parse_expression()
        self.expect(TokenType.RDBRACKET, "Expected ']]' after do-while condition")
        self.expect(TokenType.ENDWHILE, "Expected 'endwhile' after do-while statement")

        return DoWhileStmt(body, condition, start.line, start.column)

    def finish_for_statement(self, start):
        self.expect(TokenType.LPAREN, "Expected '(' after 'for'")

        iterator = self.expect(TokenType.ID, "Expected iterator name in for statement")
        self.expect(TokenType.EQ, "Expected '=' after for iterator")

        start_expr = self.parse_expression()

        self.expect(TokenType.TO, "Expected 'to' in for statement")

        end_expr = self.parse_expression()

        self.expect(TokenType.RPAREN, "Expected ')' after for range")
        self.expect(TokenType.BEGIN, "Expected 'begin' after for statement")

        body = self.parse_body_until(TokenType.ENDFOR)

        self.expect(TokenType.ENDFOR, "Expected 'endfor' after for body")

        return ForStmt(
            iterator.value,
            start_expr,
            end_expr,
            body,
            start.line,
            start.column,
        )

    def parse_expression(self):
        return self.parse_assignment()

    def parse_assignment(self):
        expr = self.parse_ternary()

        if self.match(TokenType.EQ):
            equals = self.previous()
            value = self.parse_assignment()

            if isinstance(expr, Identifier):
                return Assignment(expr.name, value, expr.line, expr.column)

            if isinstance(expr, IndexExpr):
                return IndexAssignment(
                    expr.target,
                    expr.index,
                    value,
                    equals.line,
                    equals.column,
                )

            raise ParserError("Invalid assignment target", equals.line, equals.column)

        return expr

    def parse_ternary(self):
        expr = self.parse_or()

        if self.match(TokenType.QUESTION):
            question = self.previous()
            true_expr = self.parse_expression()
            self.expect(TokenType.COLON, "Expected ':' in ternary expression")
            false_expr = self.parse_expression()

            return TernaryExpr(
                expr,
                true_expr,
                false_expr,
                question.line,
                question.column,
            )

        return expr

    def parse_or(self):
        expr = self.parse_and()

        while self.match(TokenType.OR):
            operator = self.previous()
            right = self.parse_and()
            expr = BinaryExpr(expr, operator.value, right, operator.line, operator.column)

        return expr

    def parse_and(self):
        expr = self.parse_equality()

        while self.match(TokenType.AND):
            operator = self.previous()
            right = self.parse_equality()
            expr = BinaryExpr(expr, operator.value, right, operator.line, operator.column)

        return expr

    def parse_equality(self):
        expr = self.parse_comparison()

        while self.match(TokenType.EQEQ, TokenType.NOT_EQUAL):
            operator = self.previous()
            right = self.parse_comparison()
            expr = BinaryExpr(expr, operator.value, right, operator.line, operator.column)

        return expr

    def parse_comparison(self):
        expr = self.parse_term()

        while self.match(
            TokenType.GREATER_THAN,
            TokenType.GREATER_EQUAL,
            TokenType.LESS_THAN,
            TokenType.LESS_EQUAL,
        ):
            operator = self.previous()
            right = self.parse_term()
            expr = BinaryExpr(expr, operator.value, right, operator.line, operator.column)

        return expr

    def parse_term(self):
        expr = self.parse_factor()

        while self.match(TokenType.PLUS, TokenType.MINUS):
            operator = self.previous()
            right = self.parse_factor()
            expr = BinaryExpr(expr, operator.value, right, operator.line, operator.column)

        return expr

    def parse_factor(self):
        expr = self.parse_unary()

        while self.match(TokenType.STAR, TokenType.SLASH, TokenType.MOD):
            operator = self.previous()
            right = self.parse_unary()
            expr = BinaryExpr(expr, operator.value, right, operator.line, operator.column)

        return expr

    def parse_unary(self):
        if self.match(TokenType.NOT, TokenType.PLUS, TokenType.MINUS):
            operator = self.previous()
            operand = self.parse_unary()
            return UnaryExpr(operator.value, operand, operator.line, operator.column)

        return self.parse_call_or_index()

    def parse_call_or_index(self):
        expr = self.parse_primary()

        while True:
            if self.match(TokenType.LPAREN):
                paren = self.previous()
                args = self.parse_args()
                self.expect(TokenType.RPAREN, "Expected ')' after function call arguments")

                if isinstance(expr, Identifier):
                    expr = FunctionCall(expr.name, args, expr.line, expr.column)
                else:
                    raise ParserError(
                        "Invalid function call target",
                        paren.line,
                        paren.column,
                    )

            elif self.match(TokenType.LSQUAREBR):
                bracket = self.previous()
                index = self.parse_expression()
                self.expect(TokenType.RSQUAREBR, "Expected ']' after index expression")
                expr = IndexExpr(expr, index, bracket.line, bracket.column)

            else:
                break

        return expr

    def parse_args(self):
        args = []

        if self.check(TokenType.RPAREN):
            return args

        while True:
            args.append(self.parse_expression())

            if not self.match(TokenType.COMMA):
                break

        return args

    def parse_primary(self):
        if self.match(TokenType.NUMBER):
            token = self.previous()
            return Literal(int(token.value), "int", token.line, token.column)

        if self.match(TokenType.STRING):
            token = self.previous()
            return Literal(token.value, "str", token.line, token.column)

        if self.match(TokenType.MSTRING):
            token = self.previous()
            return Literal(token.value, "mstr", token.line, token.column)

        if self.match(TokenType.ID):
            token = self.previous()

            if token.value == "true":
                return Literal(True, "bool", token.line, token.column)

            if token.value == "false":
                return Literal(False, "bool", token.line, token.column)

            return Identifier(token.value, token.line, token.column)

        if self.match(
            TokenType.SCAN,
            TokenType.PRINT,
            TokenType.LIST,
            TokenType.LEN,
            TokenType.EXIT,
        ):
            token = self.previous()
            return Identifier(token.value, token.line, token.column)

        if self.match(TokenType.LPAREN):
            expr = self.parse_expression()
            self.expect(TokenType.RPAREN, "Expected ')' after expression")
            return expr

        if self.match(TokenType.LSQUAREBR):
            start = self.previous()
            elements = []

            if not self.check(TokenType.RSQUAREBR):
                while True:
                    elements.append(self.parse_expression())

                    if not self.match(TokenType.COMMA):
                        break

            self.expect(TokenType.RSQUAREBR, "Expected ']' after list expression")

            return ListExpr(elements, start.line, start.column)

        token = self.current()
        raise ParserError("Expected expression", token.line, token.column)