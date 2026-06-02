from enum import Enum, auto


class TokenType(Enum):
    # Special
    EOF = auto()

    # Identifiers and literals
    ID = auto()
    NUMBER = auto()
    STRING = auto()
    MSTRING = auto()

    # Keywords
    FUNK = auto()
    RETURN = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    DO = auto()
    FOR = auto()
    TO = auto()
    BEGIN = auto()
    END = auto()
    ENDIF = auto()
    ENDWHILE = auto()
    ENDFOR = auto()
    AS = auto()

    # Types
    INT = auto()
    VECTOR = auto()
    STR = auto()
    MSTR = auto()
    BOOL = auto()
    NULL = auto()
    VOID = auto()

    # Built-in functions
    SCAN = auto()
    PRINT = auto()
    LIST = auto()
    LEN = auto()
    EXIT = auto()

    # Multi-character operators / symbols
    DBL_COLON = auto()        # ::
    ARROW = auto()            # =>
    EQEQ = auto()             # ==
    GREATER_EQUAL = auto()    # >=
    LESS_EQUAL = auto()       # <=
    NOT_EQUAL = auto()        # !=
    OR = auto()               # ||
    AND = auto()              # &&
    LDBRACKET = auto()        # [[
    RDBRACKET = auto()        # ]]

    # Single-character operators / symbols
    EQ = auto()               # =
    PLUS = auto()             # +
    MINUS = auto()            # -
    STAR = auto()             # *
    SLASH = auto()            # /
    MOD = auto()              # %
    GREATER_THAN = auto()     # >
    LESS_THAN = auto()        # <
    NOT = auto()              # !
    QUESTION = auto()         # ?
    COLON = auto()            # :
    COMMA = auto()            # ,
    SEMI_COLON = auto()       # ;
    LPAREN = auto()           # (
    RPAREN = auto()           # )
    LCURLYBR = auto()         # {
    RCURLYBR = auto()         # }
    LSQUAREBR = auto()        # [
    RSQUAREBR = auto()        # ]


KEYWORDS = {
    # Keywords
    "funk": TokenType.FUNK,
    "return": TokenType.RETURN,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "do": TokenType.DO,
    "for": TokenType.FOR,
    "to": TokenType.TO,
    "begin": TokenType.BEGIN,
    "end": TokenType.END,
    "endif": TokenType.ENDIF,
    "endwhile": TokenType.ENDWHILE,
    "endfor": TokenType.ENDFOR,
    "as": TokenType.AS,

    # Types
    "int": TokenType.INT,
    "vector": TokenType.VECTOR,
    "str": TokenType.STR,
    "mstr": TokenType.MSTR,
    "bool": TokenType.BOOL,
    "null": TokenType.NULL,
    "void": TokenType.VOID,

    # Built-in functions
    "scan": TokenType.SCAN,
    "print": TokenType.PRINT,
    "list": TokenType.LIST,
    "length": TokenType.LEN,
    "exit": TokenType.EXIT,
}


MULTI_CHAR_TOKENS = {
    "::": TokenType.DBL_COLON,
    "=>": TokenType.ARROW,
    "==": TokenType.EQEQ,
    ">=": TokenType.GREATER_EQUAL,
    "<=": TokenType.LESS_EQUAL,
    "!=": TokenType.NOT_EQUAL,
    "||": TokenType.OR,
    "&&": TokenType.AND,
    "[[": TokenType.LDBRACKET,
    "]]": TokenType.RDBRACKET,
}


SINGLE_CHAR_TOKENS = {
    "=": TokenType.EQ,
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
    "%": TokenType.MOD,
    ">": TokenType.GREATER_THAN,
    "<": TokenType.LESS_THAN,
    "!": TokenType.NOT,
    "?": TokenType.QUESTION,
    ":": TokenType.COLON,
    ",": TokenType.COMMA,
    ";": TokenType.SEMI_COLON,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "{": TokenType.LCURLYBR,
    "}": TokenType.RCURLYBR,
    "[": TokenType.LSQUAREBR,
    "]": TokenType.RSQUAREBR,
}