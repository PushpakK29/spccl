"""
GlowByte web API — exposes the existing lexer / parser / codegen over HTTP.
Run from project root: uvicorn server:app --reload --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import os
from typing import Any, Dict, List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from intermediate_code import emit_program
from lexer import LexError, Token, tokenize
from main import format_syntax_err
from parser import Parser, SyntaxErrorGlow

_ROOT = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="GlowByte Compiler API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SourceIn(BaseModel):
    source: str


def _tokens_to_json(tokens: List[Token]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for t in tokens:
        d = {"category": t.category, "lexeme": t.lexeme, "line": t.line, "col": t.col}
        out.append(d)
    return out


@app.post("/api/analyze")
def analyze(body: SourceIn) -> Dict[str, Any]:
    """
    Full pipeline in one response — matches the CLI demo flow.
    """
    src = body.source
    result: Dict[str, Any] = {
        "source": src,
        "tokens": None,
        "lexicalError": None,
        "syntaxOk": False,
        "syntaxError": None,
        "intermediate": None,
    }

    try:
        tokens = tokenize(src)
    except LexError as e:
        result["lexicalError"] = {
            "message": e.args[0],
            "line": e.line,
            "col": e.col,
        }
        return result

    result["tokens"] = _tokens_to_json(tokens)

    try:
        ast = Parser(tokens).parse_program()
    except SyntaxErrorGlow as e:
        result["syntaxError"] = format_syntax_err(e)
        return result

    result["syntaxOk"] = True
    result["intermediate"] = emit_program(ast)
    return result


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


def _load_text(name: str) -> str:
    path = os.path.join(_ROOT, name)
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


@app.get("/api/sample-good")
def sample_good() -> Dict[str, str]:
    return {"title": "sample_program.txt", "source": _load_text("sample_program.txt")}


@app.get("/api/error-demos")
def error_demos() -> Dict[str, List[Dict[str, str]]]:
    blob = _load_text("error_samples.txt")
    items: List[Dict[str, str]] = []
    for raw in blob.split("---SPLIT---"):
        chunk = raw.strip()
        if not chunk:
            continue
        lines = chunk.splitlines()
        title = "Error demo"
        body = chunk
        if lines and lines[0].strip().startswith("///"):
            title = lines[0].strip()[3:].strip() or title
            body = "\n".join(lines[1:]).strip()
        items.append({"title": title, "source": body})
    return {"demos": items}
