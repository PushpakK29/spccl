"""
GlowByte Compiler — Phase 1: Lexical Analyzer
Tokenizes source text into a stream of categorized tokens using regex-first matching.
"""

import re
from dataclasses import dataclass
from typing import Iterator, List, Tuple

# Exactly five GlowByte keywords (language rule)
KEYWORDS = frozenset({"SPARK", "QUENCH", "PROBE", "ECHO", "STILL"})


@dataclass
class Token:
    """Single lexical token with source position."""

    category: str  # KEYWORD | IDENTIFIER | NUMBER | OPERATOR | DELIMITER
    lexeme: str
    line: int
    col: int

    def __repr__(self) -> str:
        return f"{self.category}\t{self.lexeme}"


def _patterns() -> List[Tuple[str, re.Pattern[str]]]:
    """
    Ordered patterns — longer operators first so '<=' beats '<'.
    """
    return [
        # Line comments BEFORE single '/' operator so triple-slash remarks tokenize cleanly
        ("COMMENT_LINE", re.compile(r"///.*")),  # GlowByte line remark (triple slash)
        ("OPERATOR", re.compile(r"==|!=|<=|>=|<|>|=|[+\-*/%]")),
        ("NUMBER", re.compile(r"\d+")),
        ("IDENTIFIER_OR_KEYWORD", re.compile(r"[A-Za-z_][A-Za-z0-9_]*")),
        ("DELIMITER", re.compile(r"[;()\{\},]")),  # comma reserved for extensions
        ("WHITESPACE", re.compile(r"\s+")),
    ]


class LexError(Exception):
    """Raised when a character cannot be tokenized."""

    def __init__(self, message: str, line: int, col: int) -> None:
        super().__init__(message)
        self.line = line
        self.col = col


def tokenize(source: str) -> List[Token]:
    """
    Scan the full source string and return a list of Token objects.
    Raises LexError on the first invalid symbol.
    """
    tokens: List[Token] = []
    line_no = 1
    col_no = 1
    pos = 0
    patterns = _patterns()

    while pos < len(source):
        # Track newline before matching (advance line/col inside loop)
        if source[pos] == "\n":
            line_no += 1
            col_no = 1
            pos += 1
            continue

        matched = False
        for cat, rx in patterns:
            m = rx.match(source, pos)
            if not m:
                continue
            lex = m.group(0)
            if cat == "WHITESPACE":
                # Update line/col for spaces/tabs/newlines inside whitespace chunk
                for ch in lex:
                    if ch == "\n":
                        line_no += 1
                        col_no = 1
                    else:
                        col_no += 1  # ASCII / single-cell columns for exam demos
                pos = m.end()
                matched = True
                break
            if cat == "COMMENT_LINE":
                pos = m.end()
                matched = True
                break

            token_line, token_col = line_no, col_no
            if cat == "IDENTIFIER_OR_KEYWORD":
                tok_cat = "KEYWORD" if lex in KEYWORDS else "IDENTIFIER"
                tokens.append(Token(tok_cat, lex, token_line, token_col))
            else:
                tokens.append(Token(cat, lex, token_line, token_col))

            # Advance column by visible width (ASCII source assumption for project)
            col_no += len(lex)
            pos = m.end()
            matched = True
            break

        if not matched:
            ch = source[pos]
            raise LexError(
                f"Lexical Error: Invalid symbol {ch!r} (unsupported character)",
                line_no,
                col_no,
            )

    tokens.append(Token("EOF", "", line_no, col_no))
    return tokens


def format_token_table(tokens: List[Token]) -> str:
    """
    Produce a readable token-table string for demos (excludes EOF from table body).
    """
    lines = ["## TOKEN ANALYSIS", ""]
    for t in tokens:
        if t.category == "EOF":
            lines.append(f"{t.category:12}\t{t.lexeme or '(end of file)'}")
            continue
        lines.append(f"{t.category:12}\t{t.lexeme}")
    return "\n".join(lines)


def iter_non_eof(tokens: List[Token]) -> Iterator[Token]:
    for t in tokens:
        if t.category == "EOF":
            break
        yield t
