"""
GlowByte Compiler — Main driver (terminal menu).
Runs lexer, parser, and intermediate-code emitter on text files or pasted programs.
"""

from __future__ import annotations

import os
import sys
from typing import List, Optional, Tuple

from intermediate_code import emit_program, format_intermediate
from lexer import LexError, Token, format_token_table, tokenize
from parser import Parser, SyntaxErrorGlow


DEFAULT_SAMPLE = os.path.join(os.path.dirname(__file__), "sample_program.txt")
DEFAULT_ERRORS = os.path.join(os.path.dirname(__file__), "error_samples.txt")


def load_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def format_syntax_err(e: SyntaxErrorGlow) -> str:
    """Single-line syntax message without duplicating embedded line numbers."""
    msg = e.args[0]
    if e.line is not None and f"line {e.line}" not in msg:
        msg += f" on line {e.line}"
        if e.col is not None:
            msg += f", column {e.col}"
    return msg


def run_lex(source: str) -> Tuple[Optional[List[Token]], Optional[LexError]]:
    try:
        return tokenize(source), None
    except LexError as e:
        return None, e


def run_syntax(tokens: List[Token]):
    parser = Parser(tokens)
    return parser.parse_program()


def print_banner() -> None:
    print()
    print("======== GlowByte Toy Compiler (SPCC Mini Project) ========")
    print(" Phases: Lex → Parse → Intermediate Code + Error Reports")
    print("===========================================================")
    print()


def print_menu() -> None:
    print(" 1. Show Tokens (lexical table)")
    print(" 2. Check Syntax (parse / validate)")
    print(" 3. Generate Intermediate Code")
    print(" 4. Show Errors (lex + syntax scan)")
    print(" 5. Exit")
    print()


def scan_all_errors(source: str) -> List[str]:
    """
    Collect human-readable issues for menu option 4.
    """
    notes: List[str] = []
    try:
        tokens = tokenize(source)
    except LexError as e:
        notes.append(f"{e.args[0]} at line {e.line}, column {e.col}")
        return notes

    try:
        Parser(tokens).parse_program()
    except SyntaxErrorGlow as e:
        notes.append(format_syntax_err(e))

    return notes


def demo_full_pipeline(source: str, label: str) -> None:
    """
    Pretty path for viva: echo input, tokens, syntax OK, intermediate code.
    """
    print(f"\n--- INPUT ({label}) ---\n")
    print(source.rstrip() + "\n")

    try:
        tokens = tokenize(source)
    except LexError as e:
        print(f"{e.args[0]} at line {e.line}, column {e.col}")
        return

    print(format_token_table(tokens))
    print()

    try:
        ast = Parser(tokens).parse_program()
    except SyntaxErrorGlow as e:
        print(format_syntax_err(e))
        return

    print("## SYNTAX CHECK")
    print("Program structure accepted (SPARK ... QUENCH).")
    print()

    lines = emit_program(ast)
    print(format_intermediate(lines))


def main() -> None:
    print_banner()
    current_source = ""
    current_label = "(empty buffer)"

    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        current_source = load_text(sys.argv[1])
        current_label = sys.argv[1]

    while True:
        print_menu()
        choice = input("Select option (1-5): ").strip()

        if choice == "1":
            path = input(f"File path [{DEFAULT_SAMPLE}]: ").strip() or DEFAULT_SAMPLE
            try:
                current_source = load_text(path)
                current_label = path
            except OSError as e:
                print(f"Could not read file: {e}")
                continue
            res, err = run_lex(current_source)
            if err is not None:
                print(f"{err.args[0]} at line {err.line}, column {err.col}")
            elif res is not None:
                print(format_token_table(res))

        elif choice == "2":
            path = input(f"File path [{DEFAULT_SAMPLE}]: ").strip() or DEFAULT_SAMPLE
            try:
                current_source = load_text(path)
                current_label = path
            except OSError as e:
                print(f"Could not read file: {e}")
                continue
            tokens, err = run_lex(current_source)
            if err is not None:
                print(f"{err.args[0]} at line {err.line}, column {err.col}")
                continue
            assert tokens is not None
            try:
                run_syntax(tokens)
                print("Syntax OK - grammar rules satisfied.")
            except SyntaxErrorGlow as e:
                print(format_syntax_err(e))

        elif choice == "3":
            path = input(f"File path [{DEFAULT_SAMPLE}]: ").strip() or DEFAULT_SAMPLE
            try:
                current_source = load_text(path)
                current_label = path
            except OSError as e:
                print(f"Could not read file: {e}")
                continue
            tokens, err = run_lex(current_source)
            if err is not None:
                print(f"{err.args[0]} at line {err.line}, column {err.col}")
                continue
            assert tokens is not None
            try:
                ast = run_syntax(tokens)
            except SyntaxErrorGlow as e:
                print(format_syntax_err(e))
                continue
            lines = emit_program(ast)
            print(format_intermediate(lines))

        elif choice == "4":
            path = input(f"File path [{DEFAULT_ERRORS}]: ").strip() or DEFAULT_ERRORS
            try:
                blob = load_text(path)
            except OSError as e:
                print(f"Could not read file: {e}")
                continue
            parts = [p.strip() for p in blob.split("---SPLIT---") if p.strip()]
            if not parts:
                print("No segments found; use '---SPLIT---' between samples.")
                continue
            for idx, chunk in enumerate(parts, start=1):
                print(f"\n### Error demo segment {idx}")
                issues = scan_all_errors(chunk)
                if not issues:
                    print("(No errors detected in this segment.)")
                for msg in issues:
                    print(msg)

        elif choice == "5":
            print("Goodbye.")
            break

        elif choice.lower() == "demo":
            # Hidden shortcut: full pipeline on current buffer
            if not current_source.strip():
                print("Load a file first (option 1-3) or run: python main.py sample_program.txt")
            else:
                demo_full_pipeline(current_source, current_label)

        else:
            print("Unknown choice; please enter 1-5.")


if __name__ == "__main__":
    main()
