"""
GlowByte Compiler — Phase 3: Intermediate Code Generation
Produces a compact three-address style listing with compiler-like mnemonics.
GlowByte mnemonic set (original):
  LOAD      — pull variable into temp
  STORE     — persist temp into variable
  ADDM / SUBM / MULM / MODN — dyadic arithmetic (M = math slot)
  RELOP     — compare two temps, yields truth temp 0 or 1
  BRZERO    — branch if condition temp is zero (false branch)
  JUMP      — unconditional
  PATCHLBL  — label anchor (shown as LABEL name)
  BLIT      — emit value (display / ECHO)
  HALT      — clean stop
"""

from __future__ import annotations

from typing import Any, Dict, List


def emit_program(ast: Dict[str, Any]) -> List[str]:
    """
    Walk the AST and build intermediate instructions.
    """
    gen = _CodeGenerator()
    if ast.get("type") != "program":
        raise ValueError("intermediate emitter expects root type 'program'")
    gen.emit_block(ast["body"])
    gen.lines.append("HALT")
    return gen.lines


class _CodeGenerator:
    def __init__(self) -> None:
        self.lines: List[str] = []
        self._temp_num = 0
        self._label_num = 0

    def _new_temp(self) -> str:
        self._temp_num += 1
        return f"r{self._temp_num}"

    def _new_label(self) -> str:
        self._label_num += 1
        return f"K{self._label_num}"

    def emit_block(self, stmts: List[Dict[str, Any]]) -> None:
        for statement in stmts:
            self.emit_stmt(statement)

    def emit_stmt(self, s: Dict[str, Any]) -> None:
        kind = s["type"]

        if kind == "assign":
            rhs = self._emit_expr(s["expr"])
            self.lines.append(f"STORE {rhs} , -> {s['name']}")

        elif kind == "echo":
            val = self._emit_expr(s["expr"])
            self.lines.append(f"BLIT {val}")

        elif kind == "still":
            self.lines.append("NOP")

        elif kind == "probe":
            lbl_skip = self._new_label()
            cond_temp = self._emit_condition(s["cond"])
            self.lines.append(f"BRZERO {cond_temp} , {lbl_skip}")
            self.emit_block(s["body"])
            self.lines.append(f"PATCHLBL {lbl_skip}")
        else:
            raise ValueError(f"Unknown statement kind {kind!r}")

    # --- Expressions ---
    def _emit_expr(self, node: Dict[str, Any]) -> str:
        op = node.get("op")

        if op == "num":
            t = self._new_temp()
            self.lines.append(f"LOADIMM {node['value']} , {t}")
            return t

        if op == "id":
            t = self._new_temp()
            self.lines.append(f"LOAD @{node['name']} , {t}")
            return t

        if op == "bin":
            left_t = self._emit_expr(node["left"])
            right_t = self._emit_expr(node["right"])
            out = self._new_temp()
            kind = node["kind"]
            if kind == "+":
                self.lines.append(f"ADDM {left_t} , {right_t} , {out}")
            elif kind == "-":
                self.lines.append(f"SUBM {left_t} , {right_t} , {out}")
            elif kind == "*":
                self.lines.append(f"MULM {left_t} , {right_t} , {out}")
            elif kind == "/":
                self.lines.append(f"DIVQ {left_t} , {right_t} , {out}")
            elif kind == "%":
                self.lines.append(f"MODN {left_t} , {right_t} , {out}")
            else:
                raise ValueError(f"Unknown arithmetic operator {kind!r}")
            return out

        raise ValueError(f"Bad expr node {node!r}")

    def _emit_condition(self, node: Dict[str, Any]) -> str:
        if node.get("op") != "rel":
            raise ValueError("Probe requires relational condition")
        lft = self._emit_expr(node["left"])
        rgt = self._emit_expr(node["right"])
        out = self._new_temp()
        self.lines.append(f"RELCHK {node['kind']} , {lft} , {rgt} , {out}")
        return out


def format_intermediate(lines: List[str]) -> str:
    header = "## INTERMEDIATE CODE (GlowByte quasi-THREE-ADDRESS FORM)"
    body = "\n".join(lines)
    return f"{header}\n\n{body}\n"
