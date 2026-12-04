"""Declarative single-source registry for supported mathematical functions."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class FunctionSpec:
    """Declarative specification for one supported mathematical expression function."""

    name: str
    aliases: tuple[str, ...] = ()
    arity: tuple[int, ...]
    sympy_name: str
    reverse_sympy_names: tuple[str, ...] = ()
    mathjson_heads: tuple[str, ...] = ()
    latex_template: str
    real_domain_rule: str = "unrestricted"
    derivative_hook: str | None = None
    description: str
    documented: bool = True


FUNCTION_SPECS: tuple[FunctionSpec, ...] = (
    FunctionSpec(
        name="sin",
        arity=(1,),
        sympy_name="sin",
        reverse_sympy_names=("sin",),
        mathjson_heads=("Sin",),
        latex_template=r"\sin\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="cos(u)",
        description="Sine function (argument in radians).",
    ),
    FunctionSpec(
        name="cos",
        arity=(1,),
        sympy_name="cos",
        reverse_sympy_names=("cos",),
        mathjson_heads=("Cos",),
        latex_template=r"\cos\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="-sin(u)",
        description="Cosine function (argument in radians).",
    ),
    FunctionSpec(
        name="tan",
        arity=(1,),
        sympy_name="tan",
        reverse_sympy_names=("tan",),
        mathjson_heads=("Tan",),
        latex_template=r"\tan\left($0\right)",
        real_domain_rule="trig_cos_nonzero",
        derivative_hook="sec(u)^2",
        description="Tangent function with poles where cos(u) = 0.",
    ),
    FunctionSpec(
        name="sec",
        arity=(1,),
        sympy_name="sec",
        reverse_sympy_names=("sec",),
        latex_template=r"\sec\left($0\right)",
        real_domain_rule="trig_cos_nonzero",
        derivative_hook="sec(u)*tan(u)",
        description="Secant function 1/cos(u).",
    ),
    FunctionSpec(
        name="csc",
        arity=(1,),
        sympy_name="csc",
        reverse_sympy_names=("csc",),
        latex_template=r"\csc\left($0\right)",
        real_domain_rule="trig_sin_nonzero",
        derivative_hook="-csc(u)*cot(u)",
        description="Cosecant function 1/sin(u).",
    ),
    FunctionSpec(
        name="cot",
        arity=(1,),
        sympy_name="cot",
        reverse_sympy_names=("cot",),
        latex_template=r"\cot\left($0\right)",
        real_domain_rule="trig_sin_nonzero",
        derivative_hook="-csc(u)^2",
        description="Cotangent function cos(u)/sin(u).",
    ),
    FunctionSpec(
        name="asin",
        arity=(1,),
        sympy_name="asin",
        reverse_sympy_names=("asin",),
        mathjson_heads=("Arcsin",),
        latex_template=r"\arcsin\left($0\right)",
        real_domain_rule="unit_closed",
        derivative_hook="1/sqrt(1 - u^2)",
        description="Principal inverse sine returning values in [-pi/2, pi/2].",
    ),
    FunctionSpec(
        name="acos",
        arity=(1,),
        sympy_name="acos",
        reverse_sympy_names=("acos",),
        mathjson_heads=("Arccos",),
        latex_template=r"\arccos\left($0\right)",
        real_domain_rule="unit_closed",
        derivative_hook="-1/sqrt(1 - u^2)",
        description="Principal inverse cosine returning values in [0, pi].",
    ),
    FunctionSpec(
        name="atan",
        arity=(1,),
        sympy_name="atan",
        reverse_sympy_names=("atan",),
        mathjson_heads=("Arctan",),
        latex_template=r"\arctan\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="1/(1 + u^2)",
        description="Principal inverse tangent returning values in (-pi/2, pi/2).",
    ),
    FunctionSpec(
        name="asec",
        arity=(1,),
        sympy_name="asec",
        reverse_sympy_names=("asec",),
        latex_template=r"\operatorname{asec}\left($0\right)",
        real_domain_rule="abs_ge_one",
        derivative_hook="1/(abs(u)*sqrt(u^2 - 1))",
        description="Principal inverse secant defined on |u| >= 1 in R.",
    ),
    FunctionSpec(
        name="acsc",
        arity=(1,),
        sympy_name="acsc",
        reverse_sympy_names=("acsc",),
        latex_template=r"\operatorname{acsc}\left($0\right)",
        real_domain_rule="abs_ge_one",
        derivative_hook="-1/(abs(u)*sqrt(u^2 - 1))",
        description="Principal inverse cosecant defined on |u| >= 1 in R.",
    ),
    FunctionSpec(
        name="acot",
        arity=(1,),
        sympy_name="acot",
        reverse_sympy_names=("acot",),
        latex_template=r"\operatorname{acot}\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="-1/(1 + u^2)",
        description="Principal inverse cotangent.",
    ),
    FunctionSpec(
        name="sinh",
        arity=(1,),
        sympy_name="sinh",
        reverse_sympy_names=("sinh",),
        mathjson_heads=("Sinh",),
        latex_template=r"\sinh\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="cosh(u)",
        description="Hyperbolic sine (e^u - e^(-u))/2.",
    ),
    FunctionSpec(
        name="cosh",
        arity=(1,),
        sympy_name="cosh",
        reverse_sympy_names=("cosh",),
        mathjson_heads=("Cosh",),
        latex_template=r"\cosh\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="sinh(u)",
        description="Hyperbolic cosine (e^u + e^(-u))/2.",
    ),
    FunctionSpec(
        name="tanh",
        arity=(1,),
        sympy_name="tanh",
        reverse_sympy_names=("tanh",),
        mathjson_heads=("Tanh",),
        latex_template=r"\tanh\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="sech(u)^2",
        description="Hyperbolic tangent sinh(u)/cosh(u).",
    ),
    FunctionSpec(
        name="sech",
        arity=(1,),
        sympy_name="sech",
        reverse_sympy_names=("sech",),
        latex_template=r"\operatorname{sech}\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="-sech(u)*tanh(u)",
        description="Hyperbolic secant 1/cosh(u).",
    ),
    FunctionSpec(
        name="csch",
        arity=(1,),
        sympy_name="csch",
        reverse_sympy_names=("csch",),
        latex_template=r"\operatorname{csch}\left($0\right)",
        real_domain_rule="nonzero",
        derivative_hook="-csch(u)*coth(u)",
        description="Hyperbolic cosecant 1/sinh(u).",
    ),
    FunctionSpec(
        name="coth",
        arity=(1,),
        sympy_name="coth",
        reverse_sympy_names=("coth",),
        latex_template=r"\coth\left($0\right)",
        real_domain_rule="nonzero",
        derivative_hook="-csch(u)^2",
        description="Hyperbolic cotangent cosh(u)/sinh(u).",
    ),
    FunctionSpec(
        name="asinh",
        arity=(1,),
        sympy_name="asinh",
        reverse_sympy_names=("asinh",),
        mathjson_heads=("Arsinh",),
        latex_template=r"\operatorname{arsinh}\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="1/sqrt(u^2 + 1)",
        description="Inverse hyperbolic sine.",
    ),
    FunctionSpec(
        name="acosh",
        arity=(1,),
        sympy_name="acosh",
        reverse_sympy_names=("acosh",),
        latex_template=r"\operatorname{arcosh}\left($0\right)",
        real_domain_rule="ge_one",
        derivative_hook="1/sqrt(u^2 - 1)",
        description="Inverse hyperbolic cosine defined on u >= 1 in R.",
    ),
    FunctionSpec(
        name="atanh",
        arity=(1,),
        sympy_name="atanh",
        reverse_sympy_names=("atanh",),
        latex_template=r"\operatorname{artanh}\left($0\right)",
        real_domain_rule="unit_open",
        derivative_hook="1/(1 - u^2)",
        description="Inverse hyperbolic tangent defined on -1 < u < 1 in R.",
    ),
    FunctionSpec(
        name="acoth",
        arity=(1,),
        sympy_name="acoth",
        reverse_sympy_names=("acoth",),
        latex_template=r"\operatorname{arcoth}\left($0\right)",
        real_domain_rule="abs_gt_one",
        derivative_hook="1/(1 - u^2)",
        description="Inverse hyperbolic cotangent defined on |u| > 1 in R.",
    ),
    FunctionSpec(
        name="asech",
        arity=(1,),
        sympy_name="asech",
        reverse_sympy_names=("asech",),
        latex_template=r"\operatorname{arsech}\left($0\right)",
        real_domain_rule="unit_half_open",
        derivative_hook="-1/(u*sqrt(1 - u^2))",
        description="Inverse hyperbolic secant defined on 0 < u <= 1 in R.",
    ),
    FunctionSpec(
        name="acsch",
        arity=(1,),
        sympy_name="acsch",
        reverse_sympy_names=("acsch",),
        latex_template=r"\operatorname{arcsch}\left($0\right)",
        real_domain_rule="nonzero",
        derivative_hook="-1/(abs(u)*sqrt(1 + u^2))",
        description="Inverse hyperbolic cosecant defined on u != 0 in R.",
    ),
    FunctionSpec(
        name="exp",
        arity=(1,),
        sympy_name="exp",
        reverse_sympy_names=("exp",),
        mathjson_heads=("Exp",),
        latex_template=r"e^{$0}",
        real_domain_rule="unrestricted",
        derivative_hook="exp(u)",
        description="Natural exponential function e^u.",
    ),
    FunctionSpec(
        name="log",
        aliases=("ln",),
        arity=(1, 2),
        sympy_name="log",
        reverse_sympy_names=("log",),
        mathjson_heads=("Ln", "Log"),
        latex_template=r"\log\left($0\right)",
        real_domain_rule="positive",
        derivative_hook="1/u",
        description="Logarithm (natural base e by default, or log(x, base)).",
    ),
    FunctionSpec(
        name="sqrt",
        arity=(1,),
        sympy_name="sqrt",
        reverse_sympy_names=("sqrt",),
        mathjson_heads=("Sqrt",),
        latex_template=r"\sqrt{$0}",
        real_domain_rule="nonnegative",
        derivative_hook="1/(2*sqrt(u))",
        description="Principal square root.",
    ),
    FunctionSpec(
        name="root",
        arity=(2,),
        sympy_name="root",
        mathjson_heads=("Root",),
        latex_template=r"\sqrt[$1]{$0}",
        real_domain_rule="real_nth_root",
        derivative_hook="u^(1/n - 1)/n",
        description="Nth root root(x, n) using real odd-denominator convention in R.",
    ),
    FunctionSpec(
        name="abs",
        aliases=("Abs",),
        arity=(1,),
        sympy_name="Abs",
        reverse_sympy_names=("Abs",),
        mathjson_heads=("Abs",),
        latex_template=r"\left|$0\right|",
        real_domain_rule="unrestricted",
        derivative_hook="sign(u)",
        description="Absolute value / complex modulus.",
    ),
    FunctionSpec(
        name="factorial",
        arity=(1,),
        sympy_name="factorial",
        reverse_sympy_names=("factorial",),
        latex_template=r"$0!",
        real_domain_rule="factorial_nonneg_int",
        derivative_hook="factorial(u)*polygamma(0, u + 1)",
        description="Factorial u! (poles at negative integers).",
    ),
    FunctionSpec(
        name="gamma",
        arity=(1,),
        sympy_name="gamma",
        reverse_sympy_names=("gamma",),
        mathjson_heads=("Gamma",),
        latex_template=r"\Gamma\left($0\right)",
        real_domain_rule="gamma_pole",
        derivative_hook="gamma(u)*polygamma(0, u)",
        description="Euler Gamma function (poles at non-positive integers).",
    ),
    FunctionSpec(
        name="erf",
        arity=(1,),
        sympy_name="erf",
        reverse_sympy_names=("erf",),
        latex_template=r"\operatorname{erf}\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="2*exp(-u^2)/sqrt(pi)",
        description="Gauss error function.",
    ),
    FunctionSpec(
        name="binomial",
        arity=(2,),
        sympy_name="binomial",
        reverse_sympy_names=("binomial",),
        mathjson_heads=("Binomial",),
        latex_template=r"\binom{$0}{$1}",
        real_domain_rule="combinatorial_binomial",
        description="Binomial coefficient C(n, k) = n!/(k!(n - k)!).",
    ),
    FunctionSpec(
        name="combinations",
        aliases=("nCr", "ncr", "choose"),
        arity=(2,),
        sympy_name="binomial",
        mathjson_heads=("Combinations", "Choose"),
        latex_template=r"\binom{$0}{$1}",
        real_domain_rule="combinatorial_binomial",
        description="Combinations C(n, k) = binomial(n, k).",
    ),
    FunctionSpec(
        name="permutations",
        aliases=("nPr", "npr"),
        arity=(2,),
        sympy_name="ff",
        reverse_sympy_names=("ff", "FallingFactorial"),
        mathjson_heads=("Permutations",),
        latex_template=r"{{}}_{$0}P_{$1}",
        real_domain_rule="combinatorial_permutations",
        description="Permutations P(n, k) = n!/(n - k)!.",
    ),
    FunctionSpec(
        name="sign",
        aliases=("sgn",),
        arity=(1,),
        sympy_name="sign",
        reverse_sympy_names=("sign",),
        mathjson_heads=("Sign",),
        latex_template=r"\operatorname{sgn}\left($0\right)",
        real_domain_rule="unrestricted",
        derivative_hook="0",
        description="Signum function sgn(x): -1, 0, or 1 on R (and z/|z| on C).",
    ),
    FunctionSpec(
        name="conjugate",
        aliases=("conj",),
        arity=(1,),
        sympy_name="conjugate",
        reverse_sympy_names=("conjugate",),
        mathjson_heads=("Conjugate",),
        latex_template=r"\overline{$0}",
        real_domain_rule="unrestricted",
        description="Complex conjugate of z: a - i*b for z = a + i*b.",
    ),
    FunctionSpec(
        name="re",
        aliases=("real",),
        arity=(1,),
        sympy_name="re",
        reverse_sympy_names=("re",),
        mathjson_heads=("RealPart",),
        latex_template=r"\operatorname{Re}\left($0\right)",
        real_domain_rule="unrestricted",
        description="Real part Re(z) of a complex expression.",
    ),
    FunctionSpec(
        name="im",
        aliases=("imag",),
        arity=(1,),
        sympy_name="im",
        reverse_sympy_names=("im",),
        mathjson_heads=("ImaginaryPart",),
        latex_template=r"\operatorname{Im}\left($0\right)",
        real_domain_rule="unrestricted",
        description="Imaginary part Im(z) of a complex expression.",
    ),
    FunctionSpec(
        name="arg",
        arity=(1,),
        sympy_name="arg",
        reverse_sympy_names=("arg",),
        mathjson_heads=("Arg",),
        latex_template=r"\arg\left($0\right)",
        real_domain_rule="unrestricted",
        description="Principal complex argument arg(z) in (-pi, pi] (undefined at 0).",
    ),
)

_EXTRA_EXPRESSION_HEADS: frozenset[str] = frozenset(
    {
        "diff",
        "Derivative",
        "matrix",
        "transpose",
        "trace",
        "inverse",
        "det",
        "rank",
        "rref",
        "nullspace",
        "lu",
    }
)

FUNCTION_SPECS_BY_NAME: dict[str, FunctionSpec] = {spec.name: spec for spec in FUNCTION_SPECS}

FUNCTION_ALIAS_TO_CANONICAL: dict[str, str] = {
    alias: spec.name for spec in FUNCTION_SPECS for alias in spec.aliases
}

FUNCTION_SPECS_WITH_ALIASES: dict[str, FunctionSpec] = {
    **FUNCTION_SPECS_BY_NAME,
    **{alias: spec for spec in FUNCTION_SPECS for alias in spec.aliases},
}

MATHJSON_FUNCTION_HEADS: dict[str, str] = {
    head: spec.name for spec in FUNCTION_SPECS for head in spec.mathjson_heads
}

LATEX_FUNCTION_TEMPLATES: dict[str, str] = {
    name_or_alias: spec.latex_template
    for spec in FUNCTION_SPECS
    for name_or_alias in (spec.name, *spec.aliases)
}

SUPPORTED_EXPRESSION_FUNCTION_NAMES: frozenset[str] = frozenset(
    {
        *FUNCTION_SPECS_WITH_ALIASES,
        *_EXTRA_EXPRESSION_HEADS,
    }
)


def resolve_function_spec(name: str) -> FunctionSpec | None:
    """Resolve a canonical function name or alias to its FunctionSpec, if known."""
    return FUNCTION_SPECS_WITH_ALIASES.get(name)
