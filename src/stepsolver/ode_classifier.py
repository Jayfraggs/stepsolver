"""Targeted fast ODE classifier and direct solvers avoiding exhaustive ``classify_ode``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

import sympy as sp

from stepsolver.perf import (
    ode_cache_get,
    ode_cache_put,
    ode_verify_cache_get,
    ode_verify_cache_put,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ClassifiedODE:
    """Result of targeted AST/SymPy structural ODE classification."""

    hint: str
    method_label: str
    order: int


_SUPPORTED_DIRECT_ORDERS = (1, 2, 3, 4)


def _extract_x_symbol(function: sp.Basic) -> sp.Symbol | None:
    if not getattr(function, "is_Function", False) or len(function.args) != 1:
        return None
    arg = function.args[0]
    return arg if isinstance(arg, sp.Symbol) else None


def _derivative_atoms(
    residual: sp.Basic, function: sp.Basic, x_sym: sp.Symbol, order: int
) -> list[sp.Basic]:
    atoms: list[sp.Basic] = [function]
    cur: sp.Basic = function
    for _ in range(order):
        cur = sp.diff(cur, x_sym)
        atoms.append(cur)
    return atoms


def _try_direct_integration(
    residual: sp.Basic,
    function: sp.Basic,
    x_sym: sp.Symbol,
    order: int,
    atoms: list[sp.Basic],
) -> sp.Equality | None:
    """Solve ``a(x)*y^(n) + b(x) = 0`` directly by iterated antiderivatives."""
    if order not in _SUPPORTED_DIRECT_ORDERS:
        return None
    lower_deps = atoms[:-1]
    if any(residual.has(dep) for dep in lower_deps):
        return None
    highest = atoms[-1]
    poly = residual.as_poly(highest)
    if poly is None or poly.degree() != 1:
        return None
    a_coeff = poly.coeff_monomial(highest)
    b_coeff = poly.coeff_monomial(1)
    if a_coeff == sp.Integer(0):
        return None
    rhs = sp.cancel(-b_coeff / a_coeff)
    cur = rhs
    for idx in range(order):
        step_int = sp.integrate(cur, x_sym)
        if step_int.has(sp.Integral):
            return None
        const = sp.Symbol(f"C{order - idx}")
        cur = step_int + const
    return sp.Eq(function, sp.expand(cur))


def _is_undetermined_coeffs_forcing(forcing: sp.Basic, x_sym: sp.Symbol) -> bool:
    """Check whether forcing is polynomial/exp/sin/cos sum-of-products."""
    if not forcing.has(x_sym):
        return True
    if forcing.is_polynomial(x_sym):
        return True
    for atom in forcing.atoms(sp.Function, sp.Pow):
        if not atom.has(x_sym):
            continue
        if atom.func in {sp.exp, sp.sin, sp.cos}:
            arg = atom.args[0]
            if not arg.is_polynomial(x_sym) or sp.Poly(arg, x_sym).degree() > 1:
                return False
        elif atom.is_Pow:
            base, exp_part = atom.args
            if (
                base == sp.E
                and exp_part.is_polynomial(x_sym)
                and sp.Poly(exp_part, x_sym).degree() <= 1
            ):
                continue
            if not (base == x_sym and isinstance(exp_part, sp.Integer) and int(exp_part) >= 0):
                return False
        else:
            return False
    return True


def _linear_ode_coefficients(
    residual: sp.Basic,
    atoms: list[sp.Basic],
) -> tuple[list[sp.Basic], sp.Basic] | None:
    """Extract ``[a_0(x), ..., a_n(x)]`` and RHS forcing ``g(x)`` if ODE is linear."""
    expanded = sp.expand(residual)
    const_term = expanded.subs({dep: sp.Integer(0) for dep in atoms})
    if any(const_term.has(dep) for dep in atoms):
        return None
    hom_part = expanded - const_term
    coeffs: list[sp.Basic] = []
    reconstructed: sp.Basic = sp.Integer(0)
    for dep in reversed(atoms):
        c = hom_part.coeff(dep)
        if any(c.has(other) for other in atoms):
            return None
        coeffs.insert(0, c)
        reconstructed = reconstructed + c * dep
    if sp.expand(hom_part - reconstructed) != sp.Integer(0):
        return None
    if coeffs[-1] == sp.Integer(0):
        return None
    return coeffs, -const_term


def _solve_constant_coeff_homogeneous(
    coeffs: list[sp.Basic],
    function: sp.Basic,
    x_sym: sp.Symbol,
) -> sp.Equality | None:
    """Construct exact general solution from characteristic polynomial roots."""
    if len(coeffs) > 4:
        return None
    r_sym = sp.Dummy("r")
    char_poly = sum((c * r_sym**idx for idx, c in enumerate(coeffs)), sp.Integer(0))
    roots_dict = sp.roots(char_poly, r_sym)
    if sum(roots_dict.values()) != len(coeffs) - 1:
        return None

    terms: list[sp.Basic] = []
    c_idx = 1
    seen_conjugates: set[sp.Basic] = set()
    # Sort deterministically by str for repeatable C1, C2 assignment
    for root in sorted(roots_dict, key=str):
        if root in seen_conjugates:
            continue
        mult = roots_dict[root]
        re_part, im_part = sp.re(root), sp.im(root)
        if im_part != sp.Integer(0):
            conj = sp.conjugate(root)
            if conj in roots_dict and roots_dict[conj] == mult:
                seen_conjugates.add(conj)
                beta = sp.Abs(im_part)
                exp_fac: sp.Basic = (
                    sp.Integer(1) if re_part == sp.Integer(0) else sp.exp(re_part * x_sym)
                )
                for m in range(mult):
                    xm: sp.Basic = sp.Integer(1) if m == 0 else x_sym**m
                    c_sin = sp.Symbol(f"C{c_idx}")
                    c_cos = sp.Symbol(f"C{c_idx + 1}")
                    c_idx += 2
                    terms.append(
                        xm * exp_fac * (c_sin * sp.sin(beta * x_sym) + c_cos * sp.cos(beta * x_sym))
                    )
                continue
        exp_fac = sp.Integer(1) if root == sp.Integer(0) else sp.exp(root * x_sym)
        for m in range(mult):
            xm = sp.Integer(1) if m == 0 else x_sym**m
            c_sym = sp.Symbol(f"C{c_idx}")
            c_idx += 1
            terms.append(c_sym * xm * exp_fac)
    if (
        len(coeffs) == 3
        and len(roots_dict) == 2
        and all(root.is_real is True and root.is_positive is True for root in roots_dict)
    ):
        return sp.Eq(function, sp.factor(sp.Add(*terms)))
    return sp.Eq(function, sp.Add(*terms))


def _solve_euler_homogeneous(
    norm_coeffs: list[sp.Basic],
    function: sp.Basic,
    x_sym: sp.Symbol,
) -> sp.Equality | None:
    """Solve order-2 Euler-Cauchy homogeneous ``a x^2 y'' + b x y' + c y = 0`` via indicial poly."""
    if len(norm_coeffs) != 3:
        return None
    # norm_coeffs are a_0 / a_2, a_1 / a_2, 1 so x^2 y'' + k1 x y' + k0 y = 0
    k1 = sp.cancel(norm_coeffs[1] * x_sym)
    k0 = sp.cancel(norm_coeffs[0] * x_sym**2)
    if k1.has(x_sym) or k0.has(x_sym):
        return None
    r_sym = sp.Dummy("r")
    indicial = r_sym * (r_sym - 1) + k1 * r_sym + k0
    roots_dict = sp.roots(indicial, r_sym)
    if sum(roots_dict.values()) != 2:
        return None
    c1, c2 = sp.Symbol("C1"), sp.Symbol("C2")
    roots_list = sorted(roots_dict, key=str)
    if len(roots_list) == 1:
        r = roots_list[0]
        return sp.Eq(function, x_sym**r * (c1 + c2 * sp.log(x_sym)))
    r1, r2 = roots_list
    im1 = sp.im(r1)
    if im1 != sp.Integer(0) and sp.conjugate(r1) == r2:
        alpha = sp.re(r1)
        beta = sp.Abs(im1)
        x_alpha: sp.Basic = sp.Integer(1) if alpha == sp.Integer(0) else x_sym**alpha
        return sp.Eq(
            function,
            x_alpha * (c1 * sp.cos(beta * sp.log(x_sym)) + c2 * sp.sin(beta * sp.log(x_sym))),
        )
    return sp.Eq(function, c1 * x_sym**r1 + c2 * x_sym**r2)


def _try_first_order_linear_direct(
    p_expr: sp.Basic,
    q_expr: sp.Basic,
    function: sp.Basic,
    x_sym: sp.Symbol,
) -> sp.Equality | None:
    """Solve ``y' + P(x)*y = Q(x)`` via integrating factor ``mu = exp(integral P)``."""
    x_pos = sp.Dummy("_x_pos", positive=True)
    p_pos = p_expr.xreplace({x_sym: x_pos})
    q_pos = q_expr.xreplace({x_sym: x_pos})
    p_int = sp.integrate(p_pos, x_pos)
    if p_int.has(sp.Integral):
        return None
    mu = sp.exp(p_int)
    if mu.has(sp.Integral):
        return None
    rhs_int = sp.integrate(
        sp.simplify(mu * q_pos) if mu.has(sp.exp) and q_pos.has(sp.exp) else mu * q_pos,
        x_pos,
    )
    if rhs_int.has(sp.Integral):
        return None
    c1 = sp.Symbol("C1")
    sol_pos = (
        sp.cancel((rhs_int + c1) / mu)
        if rhs_int.is_rational_function(x_pos)
        else (rhs_int + c1) / mu
    )
    return sp.Eq(function, sol_pos.xreplace({x_pos: x_sym}))


def _classify_first_order(
    residual: sp.Basic,
    function: sp.Basic,
    x_sym: sp.Symbol,
    atoms: list[sp.Basic],
) -> tuple[ClassifiedODE, sp.Equality | None]:
    dy1 = atoms[1]
    poly = residual.as_poly(dy1)
    if poly is not None and poly.degree() == 1:
        coeff_dy = poly.coeff_monomial(dy1)
        free_dy = poly.coeff_monomial(1)
        if coeff_dy != sp.Integer(0):
            y_sym = sp.Dummy("_y_dep")
            rhs_sub = sp.together((-free_dy / coeff_dy).subs(function, y_sym))
            # Check 1st-order linear: rhs_sub = -P(x)*y + Q(x)
            y_poly = rhs_sub.as_poly(y_sym)
            if y_poly is not None and y_poly.degree() <= 1 and not coeff_dy.has(function):
                p_expr = -y_poly.coeff_monomial(y_sym)
                q_expr = y_poly.coeff_monomial(1)
                if p_expr == sp.Integer(0):
                    # Direct quadrature (covered above normally, but safe here too)
                    return ClassifiedODE(
                        hint="separable", method_label="1st_order_separable", order=1
                    ), None
                # Also separable if q_expr == 0
                if q_expr == sp.Integer(0) and not rhs_sub.is_Add:
                    direct_lin = _try_first_order_linear_direct(p_expr, q_expr, function, x_sym)
                    return ClassifiedODE(
                        hint="separable", method_label="1st_order_separable", order=1
                    ), direct_lin
                direct_lin = _try_first_order_linear_direct(p_expr, q_expr, function, x_sym)
                return ClassifiedODE(
                    hint="1st_linear", method_label="1st_order_linear_integrating_factor", order=1
                ), direct_lin

            # Separable: rhs(x, y) splits multiplicatively into f(x)*g(y)
            sep_obj: object = sp.separatevars(rhs_sub, symbols=[x_sym, y_sym], dict=True)
            if isinstance(sep_obj, dict):
                sep = cast("dict[str, object]", sep_obj)
                if sep.get("coeff") is not None:
                    return ClassifiedODE(
                        hint="separable", method_label="1st_order_separable", order=1
                    ), None

            # Bernoulli: rhs(x, y) = -P(x)*y + Q(x)*y^n with constant n != 0, 1
            expanded_rhs = sp.expand(rhs_sub)
            p_coeff = expanded_rhs.coeff(y_sym, 1)
            rem = sp.expand(expanded_rhs - p_coeff * y_sym)
            if not p_coeff.has(y_sym) and rem != sp.Integer(0):
                ind, dep = rem.as_independent(y_sym, as_Add=False)
                if dep.is_Pow and dep.args[0] == y_sym and not dep.args[1].has(x_sym, y_sym):
                    n_exp = dep.args[1]
                    if n_exp not in {sp.Integer(0), sp.Integer(1)}:
                        direct_bern: sp.Equality | None = None
                        scale = sp.Integer(1) - n_exp
                        v_lin = _try_first_order_linear_direct(
                            -scale * p_coeff, scale * ind, function, x_sym
                        )
                        if v_lin is not None:
                            x_pos = sp.Dummy("_x_b", positive=True)
                            rhs_clean = (
                                v_lin.rhs.xreplace({x_sym: x_pos}) ** (sp.Integer(1) / scale)
                            ).xreplace({x_pos: x_sym})
                            direct_bern = sp.Eq(function, rhs_clean)
                        return ClassifiedODE(
                            hint="Bernoulli",
                            method_label="1st_order_bernoulli",
                            order=1,
                        ), direct_bern

            # 1st-order exact: M(x, y) + N(x, y) * y' = 0 -> dM/dy == dN/dx
            m_expr = free_dy.subs(function, y_sym)
            n_expr = coeff_dy.subs(function, y_sym)
            if sp.cancel(sp.diff(m_expr, y_sym) - sp.diff(n_expr, x_sym)) == sp.Integer(0):
                return ClassifiedODE(
                    hint="1st_exact", method_label="1st_order_exact", order=1
                ), None

            # Homogeneous degree-0: F(y/x)
            t_sym = sp.Dummy("_t_hom")
            if not sp.simplify(rhs_sub.subs(y_sym, t_sym * x_sym)).has(x_sym):
                return ClassifiedODE(
                    hint="1st_homogeneous_coeff_best",
                    method_label="1st_order_homogeneous_substitution",
                    order=1,
                ), None

    return ClassifiedODE(hint="", method_label="", order=1), None


def _classify_ode_structure(
    eq: sp.Equality,
    function: sp.Basic,
) -> tuple[ClassifiedODE | None, sp.Equality | None]:
    """Classify supported ODEs structurally and optionally produce direct exact solution."""
    x_sym = _extract_x_symbol(function)
    if x_sym is None:
        return None, None
    residual = eq.lhs - eq.rhs
    try:
        order = int(sp.ode_order(residual, function))
    except Exception:
        return None, None
    if order < 1:
        return None, None
    atoms = _derivative_atoms(residual, function, x_sym, order)

    # 1. Direct integration y^(n) = f(x)
    direct = _try_direct_integration(residual, function, x_sym, order, atoms)
    if direct is not None:
        return ClassifiedODE(
            hint="nth_algebraic" if order > 1 else "separable",
            method_label="1st_order_separable" if order == 1 else "direct_integration",
            order=order,
        ), direct

    # 2. First-order targeted classes
    if order == 1:
        cls_1, sol_1 = _classify_first_order(residual, function, x_sym, atoms)
        if cls_1.hint:
            return cls_1, sol_1
        return None, None

    # 3. Linear higher-order (constant coeff & Euler-Cauchy)
    lin = _linear_ode_coefficients(residual, atoms)
    if lin is not None:
        coeffs, forcing = lin
        leading = coeffs[-1]
        norm_coeffs = [sp.cancel(c / leading) for c in coeffs]
        if all(not nc.has(x_sym) for nc in norm_coeffs[:-1]):
            if forcing == sp.Integer(0):
                direct_cc = _solve_constant_coeff_homogeneous(norm_coeffs, function, x_sym)
                return ClassifiedODE(
                    hint="nth_linear_constant_coeff_homogeneous",
                    method_label="2nd_order_constant_coeff_homogeneous"
                    if order == 2
                    else f"{order}th_order_constant_coeff_homogeneous",
                    order=order,
                ), direct_cc
            rhs_norm = sp.cancel(forcing / leading)
            if _is_undetermined_coeffs_forcing(rhs_norm, x_sym):
                return ClassifiedODE(
                    hint="nth_linear_constant_coeff_undetermined_coefficients",
                    method_label="2nd_order_undetermined_coefficients",
                    order=order,
                ), None
            return ClassifiedODE(
                hint="nth_linear_constant_coeff_variation_of_parameters",
                method_label="2nd_order_variation_of_parameters",
                order=order,
            ), None

        # Euler-Cauchy: a_k / a_n == c_k * x^(k - n)
        is_euler = all(
            not sp.cancel(norm_coeffs[k] * x_sym ** (order - k)).has(x_sym) for k in range(order)
        )
        if is_euler:
            if forcing == sp.Integer(0):
                direct_ec = _solve_euler_homogeneous(norm_coeffs, function, x_sym)
                return ClassifiedODE(
                    hint="nth_linear_euler_eq_homogeneous",
                    method_label="euler_cauchy_homogeneous",
                    order=order,
                ), direct_ec
            return ClassifiedODE(
                hint="nth_linear_euler_eq_nonhomogeneous_undetermined_coefficients",
                method_label="euler_cauchy_nonhomogeneous",
                order=order,
            ), None

    # 4. Order-2 autonomous y'' = F(y, y') with no explicit x
    if order == 2 and not residual.has(x_sym):
        return ClassifiedODE(
            hint="Liouville",
            method_label="2nd_order_autonomous",
            order=2,
        ), None

    return None, None


def cached_checkodesol(
    eq: sp.Equality,
    sol: object,
    function: sp.Basic,
) -> tuple[bool, object]:
    """Run or reuse cached ``sp.checkodesol`` for canonical ODE pairs."""
    if not isinstance(sol, sp.Basic):
        return False, sp.Integer(1)
    key = (sp.srepr(eq), sp.srepr(sol), sp.srepr(function))
    cached = ode_verify_cache_get(key)
    if cached is not None:
        return cached
    ok, residual = sp.checkodesol(eq, sol, function)
    sym_residual: sp.Basic = residual if isinstance(residual, sp.Basic) else sp.Integer(residual)
    pair = (ok is True, sym_residual)
    ode_verify_cache_put(key, pair)
    return pair


def solve_ode_fast(eq: sp.Basic, function: sp.Basic) -> tuple[object, ClassifiedODE | None]:
    """Classify and solve an ODE without exhaustive SymPy ``classify_ode`` when matched."""
    if not isinstance(eq, sp.Equality):
        return sp.dsolve(eq, function), None
    cache_key = (sp.srepr(eq), sp.srepr(function))
    cached: object = ode_cache_get(cache_key)
    if isinstance(cached, tuple):
        cached_pair = cast("tuple[object, object]", cached)
        if len(cached_pair) == 2 and (
            cached_pair[1] is None or isinstance(cached_pair[1], ClassifiedODE)
        ):
            return cached_pair[0], cached_pair[1]

    classified, direct_sol = _classify_ode_structure(eq, function)
    if classified is not None:
        if direct_sol is not None:
            ok, _res = cached_checkodesol(eq, direct_sol, function)
            if ok:
                ode_cache_put(cache_key, (direct_sol, classified))
                return direct_sol, classified
        # Use explicit hint without calling sp.classify_ode
        try:
            sol: object = sp.dsolve(eq, function, hint=classified.hint)
            if isinstance(sol, sp.Equality):
                cached_checkodesol(eq, sol, function)
                ode_cache_put(cache_key, (sol, classified))
                return sol, classified
            if isinstance(sol, list) and sol:
                ode_cache_put(cache_key, (sol, classified))
                return sol, classified
        except (NotImplementedError, TypeError, ValueError, RuntimeError):
            if classified.hint == "nth_linear_euler_eq_nonhomogeneous_undetermined_coefficients":
                try:
                    sol_var = sp.dsolve(
                        eq,
                        function,
                        hint="nth_linear_euler_eq_nonhomogeneous_variation_of_parameters",
                    )
                    if isinstance(sol_var, sp.Equality):
                        alt = ClassifiedODE(
                            hint="nth_linear_euler_eq_nonhomogeneous_variation_of_parameters",
                            method_label=classified.method_label,
                            order=classified.order,
                        )
                        ode_cache_put(cache_key, (sol_var, alt))
                        return sol_var, alt
                except (NotImplementedError, TypeError, ValueError, RuntimeError):
                    pass
        except KeyError:
            pass

    # Fallback: full SymPy dsolve only if classifier didn't cover it or hint threw
    sol_fallback = sp.dsolve(eq, function)
    ode_cache_put(cache_key, (sol_fallback, classified))
    return sol_fallback, classified


def lookup_classified_ode(eq: sp.Equality, function: sp.Basic) -> ClassifiedODE | None:
    """Return cached or structurally classified ODE metadata without calling ``classify_ode``."""
    cache_key = (sp.srepr(eq), sp.srepr(function))
    cached: object = ode_cache_get(cache_key)
    if isinstance(cached, tuple):
        cached_pair = cast("tuple[object, object]", cached)
        if len(cached_pair) == 2 and isinstance(cached_pair[1], ClassifiedODE):
            return cached_pair[1]
    classified, _ = _classify_ode_structure(eq, function)
    return classified
