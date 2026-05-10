"""
GlowByte Compiler — Phase 2: Syntax Analyzer (hand-written recursive descent)
Validates grammar: program SPARK block QUENCH; assignments; PROBE/WHEN-like conditionals.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from lexer import Token


class SyntaxErrorGlow(Exception):
    """Syntax problem with caret-friendly location."""

    def __init__(self, message: str, line: Optional[int], col: Optional[int]) -> None:
        super().__init__(message)
        self.line = line
        self.col = col


class Parser:
    """
    Lightweight parser built from small functions — easy to narrate in a viva.
    """

    def __init__(self, tokens: List[Token]) -> None:
        # Drop EOF for parsing logic; peek uses manual check
        self.tokens = [t for t in tokens if t.category != "EOF"]
        self.i = 0

    # --- Cursor helpers ---
    def _done(self) -> bool:
        return self.i >= len(self.tokens)

    def _peek(self) -> Token:
        if self._done():
            return Token("EOF", "", 0, 0)
        return self.tokens[self.i]

    def _consume(self, expected_lexeme: Optional[str] = None) -> Token:
        t = self._peek()
        if self._done():
            raise SyntaxErrorGlow(
                "Syntax Error: Unexpected end of input (missing tokens)",
                None,
                None,
            )
        if expected_lexeme is not None and t.lexeme != expected_lexeme:
            raise SyntaxErrorGlow(
                f"Syntax Error: Expected {expected_lexeme!r}, found {t.lexeme!r} on line {t.line}",
                t.line,
                t.col,
            )
        self.i += 1
        return t

    def _expect_delim(self, ch: str) -> None:
        t = self._peek()
        if t.category != "DELIMITER" or t.lexeme != ch:
            raise SyntaxErrorGlow(
                f"Syntax Error: Expected delimiter {ch!r}, found {t.lexeme!r} on line {t.line}",
                t.line,
                t.col,
            )
        self._consume()

    def _expect_semicolon(self) -> None:
        t = self._peek()
        if t.category != "DELIMITER" or t.lexeme != ";":
            raise SyntaxErrorGlow(
                f"Syntax Error: Missing ';' on line {t.line}",
                t.line,
                t.col,
            )
        self._consume()

    # --- Grammar entry ---
    def parse_program(self) -> Dict[str, Any]:
        """
        program ::= SPARK '{' stmt_list '}' QUENCH
        """
        t0 = self._peek()
        if t0.category != "KEYWORD" or t0.lexeme != "SPARK":
            raise SyntaxErrorGlow(
                f"Syntax Error: Program must start with keyword SPARK (line {t0.line})",
                t0.line,
                t0.col,
            )
        self._consume("SPARK")
        self._expect_delim("{")
        body = self._parse_stmt_list(stop_delim="}")
        self._expect_delim("}")
        tq = self._peek()
        if self._done() or tq.category != "KEYWORD" or tq.lexeme != "QUENCH":
            raise SyntaxErrorGlow(
                f"Syntax Error: Missing closing QUENCH keyword after main block near line {tq.line}",
                tq.line,
                tq.col,
            )
        self._consume("QUENCH")

        trailing = self._peek()
        if not self._done():
            raise SyntaxErrorGlow(
                f"Syntax Error: Unexpected token {trailing.lexeme!r} after QUENCH on line {trailing.line}",
                trailing.line,
                trailing.col,
            )

        return {"type": "program", "body": body}

    def _parse_stmt_list(self, stop_delim: str) -> List[Dict[str, Any]]:
        stmts: List[Dict[str, Any]] = []
        while not self._done():
            nt = self._peek()
            if nt.category == "DELIMITER" and nt.lexeme == stop_delim:
                break
            stmts.append(self._parse_stmt())
        return stmts

    def _parse_stmt(self) -> Dict[str, Any]:
        t = self._peek()

        # Assignment: IDENT '=' expr ';'
        if t.category == "IDENTIFIER":
            name = self._consume().lexeme
            op = self._peek()
            if op.category != "OPERATOR" or op.lexeme != "=":
                raise SyntaxErrorGlow(
                    f"Syntax Error: Assignment needs '=' after {name} on line {t.line}",
                    op.line,
                    op.col,
                )
            self._consume("=")
            expr_ast = self._parse_expr()
            self._expect_semicolon()
            return {"type": "assign", "name": name, "expr": expr_ast}

        # PROBE '(' condition ')' '{' stmts '}'
        if t.category == "KEYWORD" and t.lexeme == "PROBE":
            self._consume("PROBE")
            self._expect_delim("(")
            cond = self._parse_condition()
            self._expect_delim(")")
            self._expect_delim("{")
            inner = self._parse_stmt_list(stop_delim="}")
            self._expect_delim("}")
            return {"type": "probe", "cond": cond, "body": inner}

        # ECHO '(' expr ')' ';'
        if t.category == "KEYWORD" and t.lexeme == "ECHO":
            self._consume("ECHO")
            self._expect_delim("(")
            ex = self._parse_expr()
            self._expect_delim(")")
            self._expect_semicolon()
            return {"type": "echo", "expr": ex}

        # STILL ';'
        if t.category == "KEYWORD" and t.lexeme == "STILL":
            self._consume("STILL")
            self._expect_semicolon()
            return {"type": "still"}

        # Bare keyword misuse (common exam slip: forgetting '}' before QUENCH)
        if t.category == "KEYWORD":
            hint = ""
            if t.lexeme == "QUENCH":
                hint = " (possible missing closing '}' for an open block)"
            raise SyntaxErrorGlow(
                f"Syntax Error: Keyword {t.lexeme!r} cannot start a statement here "
                f"on line {t.line}{hint}",
                t.line,
                t.col,
            )

        raise SyntaxErrorGlow(
            f"Syntax Error: Invalid statement pattern starting with {t.lexeme!r} on line {t.line}",
            t.line,
            t.col,
        )

    # --- Expressions (precedence climbing style, left-associative) ---
    def _parse_expr(self) -> Dict[str, Any]:
        return self._parse_additive()

    def _parse_additive(self) -> Dict[str, Any]:
        node = self._parse_multiplicative()
        while True:
            t = self._peek()
            if t.category == "OPERATOR" and t.lexeme in ("+", "-"):
                op = self._consume().lexeme
                rhs = self._parse_multiplicative()
                node = {"op": "bin", "kind": op, "left": node, "right": rhs}
            else:
                break
        return node

    def _parse_multiplicative(self) -> Dict[str, Any]:
        node = self._parse_primary()
        while True:
            t = self._peek()
            if t.category == "OPERATOR" and t.lexeme in ("*", "/", "%"):
                op = self._consume().lexeme
                rhs = self._parse_primary()
                node = {"op": "bin", "kind": op, "left": node, "right": rhs}
            else:
                break
        return node

    def _parse_primary(self) -> Dict[str, Any]:
        t = self._peek()

        if t.category == "NUMBER":
            self._consume()
            return {"op": "num", "value": int(t.lexeme)}

        if t.category == "IDENTIFIER":
            self._consume()
            return {"op": "id", "name": t.lexeme}

        if t.category == "DELIMITER" and t.lexeme == "(":
            self._consume("(")
            inner = self._parse_expr()
            self._expect_delim(")")
            return inner

        raise SyntaxErrorGlow(
            f"Syntax Error: Expected value or '(' on line {t.line}",
            t.line,
            t.col,
        )

    # condition ::= expr REL_OP expr (parentheses enforced by probe caller)
    def _parse_condition(self) -> Dict[str, Any]:
        left = self._parse_expr()
        t = self._peek()
        rel_ops = ("==", "!=", "<", ">", "<=", ">=")
        if t.category != "OPERATOR" or t.lexeme not in rel_ops:
            raise SyntaxErrorGlow(
                f"Syntax Error: Invalid condition syntax - need relational operator near line {t.line}",
                t.line,
                t.col,
            )
        cop = self._consume().lexeme
        right = self._parse_expr()
        return {"op": "rel", "kind": cop, "left": left, "right": right}
