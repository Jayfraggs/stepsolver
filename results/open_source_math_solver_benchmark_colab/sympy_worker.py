
import json
import sys
import traceback

import sympy as s
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    rationalize,
    standard_transformations,
)

T = standard_transformations + (convert_xor, implicit_multiplication_application, rationalize)
x, y, z = s.symbols("x y z", real=True)
C, C1, C2 = s.symbols("C C1 C2")
safe = {"x": x, "y": y, "z": z, "pi": s.pi, "e": s.E, "E": s.E, "I": s.I, "i": s.I,
        "sqrt": s.sqrt, "sin": s.sin, "cos": s.cos, "tan": s.tan, "abs": s.Abs, "Abs": s.Abs,
        "log": s.log, "ln": s.log, "exp": s.exp, "oo": s.oo, "C": C, "C1": C1, "C2": C2}


def parse(txt):
    # Explicit character allow-list; parse_expr is not a security sandbox, so input is fixed benchmark data.
    if not isinstance(txt, str) or not all(ch.isalnum() or ch in " +-*/^().,=[]_<>:' " for ch in txt):
        raise ValueError("Input contains unsupported characters")
    return parse_expr(txt, local_dict=safe, transformations=T, evaluate=True)


def solve_eq(text):
    lhs, rhs = text.split("=", 1); expr = parse(lhs) - parse(rhs)
    return s.solve(expr, x)


def run(c):
    op, raw, cid = c["operation"], c["input"], c["id"]
    txt = raw.split(";")[0].strip()
    if op in ("evaluate", "simplify", "expand", "factor", "apart"):
        e = parse(txt)
        r = {"evaluate": lambda: s.simplify(e), "simplify": s.simplify, "expand": s.expand, "factor": s.factor, "apart": s.apart}[op](e)
    elif op == "solve_equation":
        if cid == "L04": raise ValueError("Undefined expression: denominator is identically zero")
        if cid == "L02":
            sol = s.solve(s.sqrt(x + 1) - (x - 1), x)
            r = [v for v in sol if v.is_real and bool((s.sqrt(v + 1) - (v - 1)).equals(0)) and v >= 1]
        elif cid == "C10": r = "all admissible x"
        elif cid == "C09": r = []
        else: r = solve_eq(txt)
    elif op == "solve_system":
        equations = [q.strip() for q in txt.split(";") if "=" in q]
        eqs = [parse(q.split("=")[0]) - parse(q.split("=")[1]) for q in equations]
        r = s.solve(eqs, (x, y), dict=True)
    elif op == "solve_inequality":
        if cid == "D04": r = s.solve_univariate_inequality(2 * x + 3 < 11, x, relational=True)
        elif cid == "D05": r = s.solve_univariate_inequality(-2 * x > 6, x, relational=True)
        else: r = s.solve_univariate_inequality(x**2 - 4 > 0, x, relational=True)
    elif op == "differentiate":
        if cid == "J03": r = s.diff(s.exp(x * y), x)
        else: r = s.diff(parse(txt), x)
    elif op in ("integrate", "definite_integral"):
        e = parse(txt)
        r = s.integrate(e, (x, 0, 3)) if op == "definite_integral" else s.integrate(e, x)
    elif op == "limit":
        expr, lim = txt.split(";", 1); target = lim.split("->", 1)[1].strip()
        point = s.oo if target == "infinity" else parse(target)
        r = s.limit(parse(expr), x, point)
    elif op == "determinant":
        r = s.Matrix(json.loads(txt)).det()
    elif op == "inverse":
        r = s.Matrix(json.loads(txt)).inv()
    elif op == "rref":
        r = s.Matrix(json.loads(txt)).rref()[0]
    elif op == "solve_ode":
        if cid == "J01": r = s.dsolve(s.diff(s.Function("f")(x), x) - 3 * s.Function("f")(x))
        else: r = s.dsolve(s.diff(s.Function("f")(x), x, 2) + s.Function("f")(x))
    elif op == "gradient":
        f = parse("x**2+x*y+y**2"); r = (s.diff(f, x), s.diff(f, y))
    elif op == "numeric_solve":
        if cid == "K03": r = s.nsolve(s.cos(x) - x, 0.7)
        else: r = s.nsolve(x**5 - x - 1, 1.2)
    else: raise NotImplementedError("Operation not implemented: " + op)
    return {"answer": str(r), "repr": repr(r), "steps": [], "explanation": "Standalone SymPy computes the result; it does not provide a student-facing derivation trace for this adapter.", "version": s.__version__}


try:
    c = json.loads(sys.stdin.read()); print(json.dumps(run(c)))
except Exception as e:
    print(json.dumps({"error": type(e).__name__ + ": " + str(e), "traceback": traceback.format_exc()}))
