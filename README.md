# GlowByte Toy Compiler

**Course-style mini project:** a hand-written lexical analyzer, recursive-descent parser, and intermediate-code generator for the **GlowByte** language (a tiny syntax built for Compiler Construction demos).

---

## Objective

Demonstrate classic compiler phases on a purposely small grammar: tokenization, structural validation (syntax), flat intermediate-code emission, and clear error diagnostics suitable for vivas and terminal demos.

---

## Features

- **Programming language:** GlowByte  
- **Exactly five keywords:** `SPARK`, `QUENCH`, `PROBE`, `ECHO`, `STILL`  
- **Two statement shapes:** arithmetic assignment (`id = expr;`) and guarded block (`PROBE (cond) { ... }`)  
- **Delimiters & grouping:** `;` `(` `)` `{` `}`  
- **Expressions:** integers, identifiers, `+ - * / %`, parentheses, chained left-associative ops  
- **Conditions:** relational ops `== != < > <= >=` between expressions  
- **Display:** `ECHO(expr);` for printable demo output inside blocks  
- **No-op:** `STILL;` (fills the fifth keyword slot with a harmless statement)  
- **Line remarks:** `///` comments (ignored by the lexer)

---

## Compiler Phases

| Phase | File | Role |
|-------|------|------|
| Lexical analysis | `lexer.py` | Regex-ordered patterns tokenize keywords, identifiers, numbers, operators, delimiters |
| Syntax analysis | `parser.py` | Validates `SPARK { ... } QUENCH` shell, statements, expression precedence |
| Intermediate code | `intermediate_code.py` | Emits stack-free temp names (`r1`, `r2`, …) and branch labels (`K1`, …) |
| Driver / menu | `main.py` | Terminal UI wiring all phases + batch error samples |

---

## Technologies Used

- Python 3.10+  
- `re` for pattern matching  
- `dataclasses` for token records  
- Optional web stack: **FastAPI** + **Uvicorn** (`requirements-web.txt`), **Vite** + **React** (`web/`)  

---

## Folder Structure

```
spccl/
├── lexer.py
├── parser.py
├── intermediate_code.py
├── main.py
├── server.py
├── requirements-web.txt
├── sample_program.txt
├── error_samples.txt
├── web/
│   ├── package.json
│   └── src/
└── README.md
```

---

## How to Run

From the project directory:

```bash
python main.py
```

Optional: preload a file path for quick demos:

```bash
python main.py sample_program.txt
```

Menu options:

1. **Show Tokens** — prints the categorized token table  
2. **Check Syntax** — accepts or reports syntax errors  
3. **Generate Intermediate Code** — prints pseudo three-address instructions  
4. **Show Errors** — walks every segment inside `error_samples.txt` (split markers)  
5. **Exit**

Tip: after loading a file through options 1–3, type `demo` at the menu prompt for a one-shot full pipeline printout (input + tokens + syntax note + intermediate listing).

---

## Web UI (React + API)

The same compiler runs behind a small **FastAPI** server; the **React** app in `web/` calls it through the Vite dev proxy.

1. Install API dependencies (from repo root):  
   `pip install -r requirements-web.txt`
2. Start the API:  
   `uvicorn server:app --reload --host 127.0.0.1 --port 8000`
3. In another terminal, install and run the frontend:  
   `cd web` → `npm install` → `npm run dev`
4. Open the URL Vite prints (usually `http://localhost:5173`). Use **Analyze program** for tokens + syntax + intermediate code, or load **error demos** from the dropdown.

---

## Sample Input / Output

**Input (`sample_program.txt`):**

```
SPARK {
  x = 10;
  y = x + 5;
  PROBE (x > 5) {
    ECHO(y);
  }
  STILL;
}
QUENCH
```

**Token excerpt (`## TOKEN ANALYSIS`):**

| Category | Lexeme |
|----------|--------|
| KEYWORD | SPARK |
| DELIMITER | { |
| IDENTIFIER | x |
| OPERATOR | = |
| NUMBER | 10 |
| … | … |

**Intermediate excerpt (`## INTERMEDIATE CODE`):**

```
LOADIMM 10 , r1
STORE r1 , -> x
LOAD @x , r2
LOADIMM 5 , r3
ADDM r2 , r3 , r4
STORE r4 , -> y
RELCHK > , ...
BRZERO ...
BLIT ...
PATCHLBL ...
NOP
HALT
```

Instruction glossary (GlowByte dialect):

| Mnemonic | Meaning |
|----------|---------|
| `LOADIMM` | constant into temp |
| `LOAD @name` | variable into temp |
| `STORE` | temp → variable |
| `ADDM` / `SUBM` / `MULM` / `DIVQ` / `MODN` | arithmetic |
| `RELCHK` | relational compare producing 0/1 temp |
| `BRZERO` | skip guarded block when condition temp is zero |
| `PATCHLBL` | label anchor (`Kx`) |
| `BLIT` | display value (`ECHO`) |
| `NOP` | `STILL` no-op |

---

## Error Handling

| Kind | Examples | Detector |
|------|----------|-----------|
| Lexical | stray `@`, unknown punctuation | `lexer.LexError` |
| Syntax | missing `;`, misplaced `PROBE`, malformed condition, dangling block | `parser.SyntaxErrorGlow` |

Demonstration strings live in `error_samples.txt`; segments are separated by `---SPLIT---` so menu option **4** can batch-print errors for oral exams.

---

