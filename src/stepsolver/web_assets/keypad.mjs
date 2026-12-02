// src/types/generated/contracts.ts
var KNOWN_SCHEMA_VERSION = 1;
var FEATURE_IDS = [
  "arith",
  "fraction",
  "mixed_number",
  "power",
  "root",
  "percent",
  "pi_e",
  "infinity",
  "abs",
  "factorial",
  "inequality",
  "equation",
  "system",
  "log",
  "ln_exp",
  "trig",
  "trig_reciprocal",
  "trig_inverse",
  "hyperbolic",
  "hyperbolic_inverse",
  "degrees",
  "dms",
  "function_def",
  "sign",
  "list",
  "subscript",
  "sequence",
  "limit",
  "limit_one_sided",
  "derivative",
  "derivative_var",
  "derivative_nth",
  "integral",
  "integral_definite",
  "sum",
  "ode",
  "combinatorics",
  "complex",
  "conjugate",
  "matrix",
  "determinant"
];
var SOLVER_STATUSES = [
  "exact",
  "numeric",
  "divergent",
  "undefined",
  "singular",
  "unsolved"
];
var EXPLANATION_COMPLETENESS_VALUES = [
  "complete",
  "partial",
  "answer_only",
  "not_requested"
];

// src/keypad/types.ts
var KEYPAD_PAGES = ["basic", "functions", "trig", "calculus"];

// src/keypad/registry.ts
var KNOWN_FEATURE_ID_SET = new Set(FEATURE_IDS);
function tpl(latex) {
  return { kind: "insertTemplate", latex };
}
function cmd(name) {
  return { kind: "command", name };
}
var BASIC_KEYS = [
  {
    id: "digit_0",
    label: { text: "0", latex: "0", glyphId: "digit_0" },
    a11yLabel: "zero",
    a11yHint: "Inserts digit 0",
    featureId: "arith",
    action: tpl("0"),
    page: "basic",
    group: "digits"
  },
  {
    id: "digit_1",
    label: { text: "1", latex: "1", glyphId: "digit_1" },
    a11yLabel: "one",
    a11yHint: "Inserts digit 1",
    featureId: "arith",
    action: tpl("1"),
    page: "basic",
    group: "digits"
  },
  {
    id: "digit_2",
    label: { text: "2", latex: "2", glyphId: "digit_2" },
    a11yLabel: "two",
    a11yHint: "Inserts digit 2",
    featureId: "arith",
    action: tpl("2"),
    page: "basic",
    group: "digits"
  },
  {
    id: "digit_3",
    label: { text: "3", latex: "3", glyphId: "digit_3" },
    a11yLabel: "three",
    a11yHint: "Inserts digit 3",
    featureId: "arith",
    action: tpl("3"),
    page: "basic",
    group: "digits"
  },
  {
    id: "digit_4",
    label: { text: "4", latex: "4", glyphId: "digit_4" },
    a11yLabel: "four",
    a11yHint: "Inserts digit 4",
    featureId: "arith",
    action: tpl("4"),
    page: "basic",
    group: "digits"
  },
  {
    id: "digit_5",
    label: { text: "5", latex: "5", glyphId: "digit_5" },
    a11yLabel: "five",
    a11yHint: "Inserts digit 5",
    featureId: "arith",
    action: tpl("5"),
    page: "basic",
    group: "digits"
  },
  {
    id: "digit_6",
    label: { text: "6", latex: "6", glyphId: "digit_6" },
    a11yLabel: "six",
    a11yHint: "Inserts digit 6",
    featureId: "arith",
    action: tpl("6"),
    page: "basic",
    group: "digits"
  },
  {
    id: "digit_7",
    label: { text: "7", latex: "7", glyphId: "digit_7" },
    a11yLabel: "seven",
    a11yHint: "Inserts digit 7",
    featureId: "arith",
    action: tpl("7"),
    page: "basic",
    group: "digits"
  },
  {
    id: "digit_8",
    label: { text: "8", latex: "8", glyphId: "digit_8" },
    a11yLabel: "eight",
    a11yHint: "Inserts digit 8",
    featureId: "arith",
    action: tpl("8"),
    page: "basic",
    group: "digits"
  },
  {
    id: "digit_9",
    label: { text: "9", latex: "9", glyphId: "digit_9" },
    a11yLabel: "nine",
    a11yHint: "Inserts digit 9",
    featureId: "arith",
    action: tpl("9"),
    page: "basic",
    group: "digits"
  },
  {
    id: "decimal",
    label: { text: ".", latex: ".", glyphId: "decimal" },
    a11yLabel: "decimal point",
    a11yHint: "Inserts a decimal point",
    featureId: "arith",
    action: tpl("."),
    page: "basic",
    group: "digits"
  },
  {
    id: "op_add",
    label: { text: "+", latex: "+", glyphId: "op_add" },
    a11yLabel: "plus",
    a11yHint: "Inserts addition operator",
    featureId: "arith",
    action: tpl("+"),
    page: "basic",
    group: "operators"
  },
  {
    id: "op_sub",
    label: { text: "\u2212", latex: "-", glyphId: "op_sub" },
    a11yLabel: "minus",
    a11yHint: "Inserts subtraction or negative sign",
    featureId: "arith",
    action: tpl("-"),
    page: "basic",
    group: "operators"
  },
  {
    id: "op_mul",
    label: { text: "\xD7", latex: "\\cdot", glyphId: "op_mul" },
    a11yLabel: "times",
    a11yHint: "Inserts multiplication operator",
    featureId: "arith",
    action: tpl("\\cdot"),
    page: "basic",
    group: "operators"
  },
  {
    id: "op_div",
    label: { text: "\xF7", latex: "\\div", glyphId: "op_div" },
    a11yLabel: "divided by",
    a11yHint: "Inserts division operator",
    featureId: "arith",
    action: tpl("\\div"),
    page: "basic",
    group: "operators"
  },
  {
    id: "paren",
    label: { text: "( )", latex: "\\left(\\square\\right)", glyphId: "paren" },
    a11yLabel: "parentheses",
    a11yHint: "Wraps selection in parentheses",
    featureId: null,
    action: tpl("\\left(#@\\right)"),
    page: "basic",
    group: "structures"
  },
  {
    id: "var_x",
    label: { text: "x", latex: "x", glyphId: "var_x" },
    a11yLabel: "variable x",
    a11yHint: "Inserts variable x; hold for y, t, or n",
    featureId: null,
    action: tpl("x"),
    page: "basic",
    group: "variables",
    longPress: [
      {
        id: "var_y",
        label: { text: "y", latex: "y", glyphId: "var_y" },
        a11yLabel: "variable y",
        a11yHint: "Inserts variable y",
        featureId: null,
        action: tpl("y"),
        page: "basic",
        group: "variables"
      },
      {
        id: "var_t",
        label: { text: "t", latex: "t", glyphId: "var_t" },
        a11yLabel: "variable t",
        a11yHint: "Inserts variable t",
        featureId: null,
        action: tpl("t"),
        page: "basic",
        group: "variables"
      },
      {
        id: "var_n",
        label: { text: "n", latex: "n", glyphId: "var_n" },
        a11yLabel: "variable n",
        a11yHint: "Inserts variable n",
        featureId: null,
        action: tpl("n"),
        page: "basic",
        group: "variables"
      }
    ]
  },
  {
    id: "fraction",
    label: { text: "a/b", latex: "\\frac{\\square}{\\square}", glyphId: "fraction" },
    a11yLabel: "fraction",
    a11yHint: "Inserts a fraction template; hold for mixed number",
    featureId: "fraction",
    action: tpl("\\frac{#@}{#?}"),
    page: "basic",
    group: "structures",
    longPress: [
      {
        id: "mixed_number",
        label: { text: "a b/c", latex: "\\square\\frac{\\square}{\\square}", glyphId: "mixed_number" },
        a11yLabel: "mixed number",
        a11yHint: "Inserts a mixed number template",
        featureId: "mixed_number",
        action: tpl("#?\\frac{#?}{#?}"),
        page: "basic",
        group: "structures"
      }
    ]
  },
  {
    id: "sqrt",
    label: { text: "\u221A", latex: "\\sqrt{\\square}", glyphId: "sqrt" },
    a11yLabel: "square root",
    a11yHint: "Inserts a square root; hold for cube root or nth root",
    featureId: "root",
    action: tpl("\\sqrt{#@}"),
    page: "basic",
    group: "structures",
    longPress: [
      {
        id: "cbrt",
        label: { text: "\u221B", latex: "\\sqrt[3]{\\square}", glyphId: "cbrt" },
        a11yLabel: "cube root",
        a11yHint: "Inserts a cube root",
        featureId: "root",
        action: tpl("\\sqrt[3]{#@}"),
        page: "basic",
        group: "structures"
      },
      {
        id: "nth_root",
        label: { text: "\u207F\u221A", latex: "\\sqrt[\\square]{\\square}", glyphId: "nth_root" },
        a11yLabel: "nth root",
        a11yHint: "Inserts an nth root template",
        featureId: "root",
        action: tpl("\\sqrt[#?]{#@}"),
        page: "basic",
        group: "structures"
      }
    ]
  },
  {
    id: "square",
    label: { text: "x\xB2", latex: "\\square^{2}", glyphId: "square" },
    a11yLabel: "squared",
    a11yHint: "Raises to the second power; hold for cube or custom exponent",
    featureId: "power",
    action: tpl("^{2}"),
    page: "basic",
    group: "structures",
    longPress: [
      {
        id: "cube",
        label: { text: "x\xB3", latex: "\\square^{3}", glyphId: "cube" },
        a11yLabel: "cubed",
        a11yHint: "Raises to the third power",
        featureId: "power",
        action: tpl("^{3}"),
        page: "basic",
        group: "structures"
      },
      {
        id: "power",
        label: { text: "x\u207F", latex: "\\square^{\\square}", glyphId: "power" },
        a11yLabel: "exponent",
        a11yHint: "Inserts a custom exponent",
        featureId: "power",
        action: tpl("^{#?}"),
        page: "basic",
        group: "structures"
      }
    ]
  },
  {
    id: "pi",
    label: { text: "\u03C0", latex: "\\pi", glyphId: "pi" },
    a11yLabel: "pi",
    a11yHint: "Inserts constant pi; hold for pi over 2 or pi over 3",
    featureId: "pi_e",
    action: tpl("\\pi"),
    page: "basic",
    group: "constants",
    longPress: [
      {
        id: "pi_half",
        label: { text: "\u03C0/2", latex: "\\frac{\\pi}{2}", glyphId: "pi_half" },
        a11yLabel: "pi over two",
        a11yHint: "Inserts pi divided by two",
        featureId: "pi_e",
        action: tpl("\\frac{\\pi}{2}"),
        page: "basic",
        group: "constants"
      },
      {
        id: "pi_third",
        label: { text: "\u03C0/3", latex: "\\frac{\\pi}{3}", glyphId: "pi_third" },
        a11yLabel: "pi over three",
        a11yHint: "Inserts pi divided by three",
        featureId: "pi_e",
        action: tpl("\\frac{\\pi}{3}"),
        page: "basic",
        group: "constants"
      }
    ]
  },
  {
    id: "percent",
    label: { text: "%", latex: "\\%", glyphId: "percent" },
    a11yLabel: "percent",
    a11yHint: "Inserts percent sign",
    featureId: "percent",
    action: tpl("\\%"),
    page: "basic",
    group: "operators"
  },
  {
    id: "equals",
    label: { text: "=", latex: "=", glyphId: "equals" },
    a11yLabel: "equals",
    a11yHint: "Inserts equals sign for an equation",
    featureId: "equation",
    action: tpl("="),
    page: "basic",
    group: "relations"
  },
  {
    id: "gt",
    label: { text: ">", latex: ">", glyphId: "gt" },
    a11yLabel: "greater than",
    a11yHint: "Inserts greater than; hold for greater or equal, less than, or less or equal",
    featureId: "inequality",
    action: tpl(">"),
    page: "basic",
    group: "relations",
    longPress: [
      {
        id: "ge",
        label: { text: "\u2265", latex: "\\ge", glyphId: "ge" },
        a11yLabel: "greater than or equal to",
        a11yHint: "Inserts greater than or equal to",
        featureId: "inequality",
        action: tpl("\\ge"),
        page: "basic",
        group: "relations"
      },
      {
        id: "lt",
        label: { text: "<", latex: "<", glyphId: "lt" },
        a11yLabel: "less than",
        a11yHint: "Inserts less than",
        featureId: "inequality",
        action: tpl("<"),
        page: "basic",
        group: "relations"
      },
      {
        id: "le",
        label: { text: "\u2264", latex: "\\le", glyphId: "le" },
        a11yLabel: "less than or equal to",
        a11yHint: "Inserts less than or equal to",
        featureId: "inequality",
        action: tpl("\\le"),
        page: "basic",
        group: "relations"
      }
    ]
  },
  {
    id: "abs",
    label: { text: "|\u25A1|", latex: "\\left|\\square\\right|", glyphId: "abs" },
    a11yLabel: "absolute value",
    a11yHint: "Wraps selection in absolute value bars",
    featureId: "abs",
    action: tpl("\\left|#@\\right|"),
    page: "basic",
    group: "structures"
  },
  {
    id: "factorial",
    label: { text: "n!", latex: "!", glyphId: "factorial" },
    a11yLabel: "factorial",
    a11yHint: "Inserts factorial operator",
    featureId: "factorial",
    action: tpl("!"),
    page: "basic",
    group: "operators"
  },
  {
    id: "enter_row",
    label: { text: "\u21B5", glyphId: "enter_row" },
    a11yLabel: "new row",
    a11yHint: "Adds a new expression row for a system or definition",
    featureId: "system",
    action: cmd("newRow"),
    page: "basic",
    group: "editing",
    span: 2
  },
  {
    id: "backspace",
    label: { text: "\u232B", glyphId: "backspace" },
    a11yLabel: "backspace",
    a11yHint: "Deletes character before cursor; hold to repeat",
    featureId: null,
    action: cmd("deleteBackward"),
    page: "basic",
    group: "editing",
    repeatOnHold: true
  },
  {
    id: "nav_left",
    label: { text: "\u2190", glyphId: "nav_left" },
    a11yLabel: "move left",
    a11yHint: "Moves cursor left; hold to repeat",
    featureId: null,
    action: cmd("moveLeft"),
    page: "basic",
    group: "editing",
    repeatOnHold: true
  },
  {
    id: "nav_right",
    label: { text: "\u2192", glyphId: "nav_right" },
    a11yLabel: "move right",
    a11yHint: "Moves cursor right; hold to repeat",
    featureId: null,
    action: cmd("moveRight"),
    page: "basic",
    group: "editing",
    repeatOnHold: true
  },
  {
    id: "clear",
    label: { text: "AC", glyphId: "clear" },
    a11yLabel: "clear all",
    a11yHint: "Clears the current problem",
    featureId: null,
    action: cmd("clear"),
    page: "basic",
    group: "editing"
  }
];
var FUNCTIONS_KEYS = [
  {
    id: "fn_fx",
    label: { text: "f(x)", latex: "f(x)", glyphId: "fn_fx" },
    a11yLabel: "f of x",
    a11yHint: "Inserts f of x",
    featureId: "function_def",
    action: tpl("f(x)"),
    page: "functions",
    group: "function_def"
  },
  {
    id: "fn_fxy",
    label: { text: "f(x,y)", latex: "f(x,y)", glyphId: "fn_fxy" },
    a11yLabel: "f of x comma y",
    a11yHint: "Inserts two-argument function f of x and y",
    featureId: "function_def",
    action: tpl("f(x,y)"),
    page: "functions",
    group: "function_def"
  },
  {
    id: "fn_slot1",
    label: { text: "\u25A1(\u25A1)", latex: "\\square(\\square)", glyphId: "fn_slot1" },
    a11yLabel: "custom function",
    a11yHint: "Inserts a one-argument function template",
    featureId: "function_def",
    action: tpl("#?(#?)"),
    page: "functions",
    group: "function_def"
  },
  {
    id: "fn_slot2",
    label: { text: "\u25A1(\u25A1,\u25A1)", latex: "\\square(\\square,\\square)", glyphId: "fn_slot2" },
    a11yLabel: "custom two-argument function",
    a11yHint: "Inserts a two-argument function template",
    featureId: "function_def",
    action: tpl("#?(#?,#?)"),
    page: "functions",
    group: "function_def"
  },
  {
    id: "log10",
    label: { text: "log\u2081\u2080", latex: "\\log_{10}(\\square)", glyphId: "log10" },
    a11yLabel: "base 10 logarithm",
    a11yHint: "Inserts base 10 logarithm",
    featureId: "log",
    action: tpl("\\log_{10}(#@)"),
    page: "functions",
    group: "log_exp"
  },
  {
    id: "log2",
    label: { text: "log\u2082", latex: "\\log_{2}(\\square)", glyphId: "log2" },
    a11yLabel: "base 2 logarithm",
    a11yHint: "Inserts base 2 logarithm",
    featureId: "log",
    action: tpl("\\log_{2}(#@)"),
    page: "functions",
    group: "log_exp"
  },
  {
    id: "log_base",
    label: { text: "log\u25A1", latex: "\\log_{\\square}(\\square)", glyphId: "log_base" },
    a11yLabel: "logarithm with custom base",
    a11yHint: "Inserts logarithm with base placeholder",
    featureId: "log",
    action: tpl("\\log_{#?}(#@)"),
    page: "functions",
    group: "log_exp"
  },
  {
    id: "const_e",
    label: { text: "e", latex: "e", glyphId: "const_e" },
    a11yLabel: "Euler's number e",
    a11yHint: "Inserts Euler's constant e",
    featureId: "ln_exp",
    action: tpl("e"),
    page: "functions",
    group: "log_exp"
  },
  {
    id: "exp",
    label: { text: "exp", latex: "\\exp(\\square)", glyphId: "exp" },
    a11yLabel: "exponential function",
    a11yHint: "Inserts exp function",
    featureId: "ln_exp",
    action: tpl("\\exp(#@)"),
    page: "functions",
    group: "log_exp"
  },
  {
    id: "ln",
    label: { text: "ln", latex: "\\ln(\\square)", glyphId: "ln" },
    a11yLabel: "natural logarithm",
    a11yHint: "Inserts natural logarithm",
    featureId: "ln_exp",
    action: tpl("\\ln(#@)"),
    page: "functions",
    group: "log_exp"
  },
  {
    id: "imag_i",
    label: { text: "i", latex: "i", glyphId: "imag_i" },
    a11yLabel: "imaginary unit i",
    a11yHint: "Inserts imaginary unit i",
    featureId: "complex",
    action: tpl("i"),
    page: "functions",
    group: "complex"
  },
  {
    id: "var_z",
    label: { text: "z", latex: "z", glyphId: "var_z" },
    a11yLabel: "complex variable z",
    a11yHint: "Inserts variable z",
    featureId: "complex",
    action: tpl("z"),
    page: "functions",
    group: "complex"
  },
  {
    id: "conjugate",
    label: { text: "z\u0304", latex: "\\overline{\\square}", glyphId: "conjugate" },
    a11yLabel: "complex conjugate",
    a11yHint: "Applies complex conjugate overline",
    featureId: "conjugate",
    action: tpl("\\overline{#@}"),
    page: "functions",
    group: "complex"
  },
  {
    id: "matrix",
    label: {
      text: "[\u25A1]",
      latex: "\\begin{pmatrix}\\square&\\square\\\\\\square&\\square\\end{pmatrix}",
      glyphId: "matrix"
    },
    a11yLabel: "two by two matrix",
    a11yHint: "Inserts a two by two matrix template",
    featureId: "matrix",
    action: tpl("\\begin{pmatrix}#?&#?\\\\#?&#?\\end{pmatrix}"),
    page: "functions",
    group: "linear",
    longPress: [
      {
        id: "matrix_bracket",
        label: {
          text: "[ ]",
          latex: "\\begin{bmatrix}\\square&\\square\\\\\\square&\\square\\end{bmatrix}",
          glyphId: "matrix_bracket"
        },
        a11yLabel: "square bracket matrix",
        a11yHint: "Inserts a square-bracket two by two matrix",
        featureId: "matrix",
        action: tpl("\\begin{bmatrix}#?&#?\\\\#?&#?\\end{bmatrix}"),
        page: "functions",
        group: "linear"
      }
    ]
  },
  {
    id: "det",
    label: { text: "det", latex: "\\det(\\square)", glyphId: "det" },
    a11yLabel: "determinant",
    a11yHint: "Inserts matrix determinant",
    featureId: "determinant",
    action: tpl("\\det\\left(\\begin{pmatrix}#?&#?\\\\#?&#?\\end{pmatrix}\\right)"),
    page: "functions",
    group: "linear"
  },
  {
    id: "comb_c",
    label: { text: "\u2099C\u1D63", latex: "{}_{\\square}C_{\\square}", glyphId: "comb_c" },
    a11yLabel: "combinations n choose r",
    a11yHint: "Inserts nCr combination template",
    featureId: "combinatorics",
    action: tpl("{}_{#?}C_{#?}"),
    page: "functions",
    group: "combinatorics"
  },
  {
    id: "perm_p",
    label: { text: "\u2099P\u1D63", latex: "{}_{\\square}P_{\\square}", glyphId: "perm_p" },
    a11yLabel: "permutations n P r",
    a11yHint: "Inserts nPr permutation template",
    featureId: "combinatorics",
    action: tpl("{}_{#?}P_{#?}"),
    page: "functions",
    group: "combinatorics"
  },
  {
    id: "binomial",
    label: { text: "(n r)", latex: "\\binom{\\square}{\\square}", glyphId: "binomial" },
    a11yLabel: "binomial coefficient",
    a11yHint: "Inserts binomial coefficient template",
    featureId: "combinatorics",
    action: tpl("\\binom{#?}{#?}"),
    page: "functions",
    group: "combinatorics"
  },
  {
    id: "var_v",
    label: { text: "\u2099V\u1D63", latex: "{}_{\\square}V_{\\square}", glyphId: "var_v" },
    a11yLabel: "variations n V r",
    a11yHint: "Variation template (not available yet)",
    featureId: "combinatorics",
    action: tpl("{}_{#?}V_{#?}"),
    page: "functions",
    group: "combinatorics",
    isPermanentStub: true
  },
  {
    id: "sign",
    label: { text: "sign", latex: "\\operatorname{sign}(\\square)", glyphId: "sign" },
    a11yLabel: "sign function",
    a11yHint: "Inserts sign function",
    featureId: "sign",
    action: tpl("\\operatorname{sign}(#@)"),
    page: "functions",
    group: "discrete"
  },
  {
    id: "list_3",
    label: { text: "\u25A1,\u25A1,\u25A1", latex: "\\square,\\square,\\square", glyphId: "list_3" },
    a11yLabel: "three-item list",
    a11yHint: "Inserts a three-item comma list",
    featureId: "list",
    action: tpl("#?,#?,#?"),
    page: "functions",
    group: "discrete",
    isPermanentStub: true
  },
  {
    id: "list_ellipsis",
    label: { text: "\u25A1,\u25A1,\u25A1\u2026", latex: "\\square,\\square,\\square,\\ldots", glyphId: "list_ellipsis" },
    a11yLabel: "ellipsis list",
    a11yHint: "Inserts a list with ellipsis",
    featureId: "list",
    action: tpl("#?,#?,#?,\\ldots"),
    page: "functions",
    group: "discrete",
    isPermanentStub: true
  },
  {
    id: "subscript",
    label: { text: "\u25A1\u2099", latex: "\\square_{\\square}", glyphId: "subscript" },
    a11yLabel: "subscript",
    a11yHint: "Inserts a base with subscript slot",
    featureId: "subscript",
    action: tpl("#?_{#?}"),
    page: "functions",
    group: "discrete"
  },
  {
    id: "seq_an",
    label: { text: "a\u2099", latex: "a_{n}", glyphId: "seq_an" },
    a11yLabel: "sequence term a sub n",
    a11yHint: "Inserts sequence term a sub n",
    featureId: "sequence",
    action: tpl("a_{n}"),
    page: "functions",
    group: "discrete",
    isPermanentStub: true
  }
];
var TRIG_KEYS = [
  {
    id: "sin",
    label: { text: "sin", latex: "\\sin(\\square)", glyphId: "sin" },
    a11yLabel: "sine",
    a11yHint: "Inserts sine function",
    featureId: "trig",
    action: tpl("\\sin(#@)"),
    page: "trig",
    group: "trig"
  },
  {
    id: "cos",
    label: { text: "cos", latex: "\\cos(\\square)", glyphId: "cos" },
    a11yLabel: "cosine",
    a11yHint: "Inserts cosine function",
    featureId: "trig",
    action: tpl("\\cos(#@)"),
    page: "trig",
    group: "trig"
  },
  {
    id: "tan",
    label: { text: "tan", latex: "\\tan(\\square)", glyphId: "tan" },
    a11yLabel: "tangent",
    a11yHint: "Inserts tangent function",
    featureId: "trig",
    action: tpl("\\tan(#@)"),
    page: "trig",
    group: "trig"
  },
  {
    id: "cot",
    label: { text: "cot", latex: "\\cot(\\square)", glyphId: "cot" },
    a11yLabel: "cotangent",
    a11yHint: "Inserts cotangent function",
    featureId: "trig_reciprocal",
    action: tpl("\\cot(#@)"),
    page: "trig",
    group: "trig_reciprocal"
  },
  {
    id: "sec",
    label: { text: "sec", latex: "\\sec(\\square)", glyphId: "sec" },
    a11yLabel: "secant",
    a11yHint: "Inserts secant function",
    featureId: "trig_reciprocal",
    action: tpl("\\sec(#@)"),
    page: "trig",
    group: "trig_reciprocal"
  },
  {
    id: "csc",
    label: { text: "csc", latex: "\\csc(\\square)", glyphId: "csc" },
    a11yLabel: "cosecant",
    a11yHint: "Inserts cosecant function",
    featureId: "trig_reciprocal",
    action: tpl("\\csc(#@)"),
    page: "trig",
    group: "trig_reciprocal"
  },
  {
    id: "arcsin",
    label: { text: "arcsin", latex: "\\arcsin(\\square)", glyphId: "arcsin" },
    a11yLabel: "inverse sine",
    a11yHint: "Inserts arcsin function",
    featureId: "trig_inverse",
    action: tpl("\\arcsin(#@)"),
    page: "trig",
    group: "trig_inverse"
  },
  {
    id: "arccos",
    label: { text: "arccos", latex: "\\arccos(\\square)", glyphId: "arccos" },
    a11yLabel: "inverse cosine",
    a11yHint: "Inserts arccos function",
    featureId: "trig_inverse",
    action: tpl("\\arccos(#@)"),
    page: "trig",
    group: "trig_inverse"
  },
  {
    id: "arctan",
    label: { text: "arctan", latex: "\\arctan(\\square)", glyphId: "arctan" },
    a11yLabel: "inverse tangent",
    a11yHint: "Inserts arctan function",
    featureId: "trig_inverse",
    action: tpl("\\arctan(#@)"),
    page: "trig",
    group: "trig_inverse"
  },
  {
    id: "arccot",
    label: { text: "arccot", latex: "\\operatorname{arccot}(\\square)", glyphId: "arccot" },
    a11yLabel: "inverse cotangent",
    a11yHint: "Inserts arccot function",
    featureId: "trig_reciprocal",
    action: tpl("\\operatorname{arccot}(#@)"),
    page: "trig",
    group: "trig_reciprocal"
  },
  {
    id: "arcsec",
    label: { text: "arcsec", latex: "\\operatorname{arcsec}(\\square)", glyphId: "arcsec" },
    a11yLabel: "inverse secant",
    a11yHint: "Inserts arcsec function",
    featureId: "trig_reciprocal",
    action: tpl("\\operatorname{arcsec}(#@)"),
    page: "trig",
    group: "trig_reciprocal"
  },
  {
    id: "arccsc",
    label: { text: "arccsc", latex: "\\operatorname{arccsc}(\\square)", glyphId: "arccsc" },
    a11yLabel: "inverse cosecant",
    a11yHint: "Inserts arccsc function",
    featureId: "trig_reciprocal",
    action: tpl("\\operatorname{arccsc}(#@)"),
    page: "trig",
    group: "trig_reciprocal"
  },
  {
    id: "sinh",
    label: { text: "sinh", latex: "\\sinh(\\square)", glyphId: "sinh" },
    a11yLabel: "hyperbolic sine",
    a11yHint: "Inserts sinh function",
    featureId: "hyperbolic",
    action: tpl("\\sinh(#@)"),
    page: "trig",
    group: "hyperbolic"
  },
  {
    id: "cosh",
    label: { text: "cosh", latex: "\\cosh(\\square)", glyphId: "cosh" },
    a11yLabel: "hyperbolic cosine",
    a11yHint: "Inserts cosh function",
    featureId: "hyperbolic",
    action: tpl("\\cosh(#@)"),
    page: "trig",
    group: "hyperbolic"
  },
  {
    id: "tanh",
    label: { text: "tanh", latex: "\\tanh(\\square)", glyphId: "tanh" },
    a11yLabel: "hyperbolic tangent",
    a11yHint: "Inserts tanh function",
    featureId: "hyperbolic",
    action: tpl("\\tanh(#@)"),
    page: "trig",
    group: "hyperbolic"
  },
  {
    id: "coth",
    label: { text: "coth", latex: "\\coth(\\square)", glyphId: "coth" },
    a11yLabel: "hyperbolic cotangent",
    a11yHint: "Inserts coth function",
    featureId: "trig_reciprocal",
    action: tpl("\\coth(#@)"),
    page: "trig",
    group: "trig_reciprocal"
  },
  {
    id: "sech",
    label: { text: "sech", latex: "\\operatorname{sech}(\\square)", glyphId: "sech" },
    a11yLabel: "hyperbolic secant",
    a11yHint: "Inserts sech function",
    featureId: "trig_reciprocal",
    action: tpl("\\operatorname{sech}(#@)"),
    page: "trig",
    group: "trig_reciprocal"
  },
  {
    id: "csch",
    label: { text: "csch", latex: "\\operatorname{csch}(\\square)", glyphId: "csch" },
    a11yLabel: "hyperbolic cosecant",
    a11yHint: "Inserts csch function",
    featureId: "trig_reciprocal",
    action: tpl("\\operatorname{csch}(#@)"),
    page: "trig",
    group: "trig_reciprocal"
  },
  {
    id: "arsinh",
    label: { text: "arsinh", latex: "\\operatorname{arsinh}(\\square)", glyphId: "arsinh" },
    a11yLabel: "inverse hyperbolic sine",
    a11yHint: "Inserts arsinh function",
    featureId: "hyperbolic_inverse",
    action: tpl("\\operatorname{arsinh}(#@)"),
    page: "trig",
    group: "hyperbolic_inverse"
  },
  {
    id: "arcosh",
    label: { text: "arcosh", latex: "\\operatorname{arcosh}(\\square)", glyphId: "arcosh" },
    a11yLabel: "inverse hyperbolic cosine",
    a11yHint: "Inserts arcosh function",
    featureId: "hyperbolic_inverse",
    action: tpl("\\operatorname{arcosh}(#@)"),
    page: "trig",
    group: "hyperbolic_inverse"
  },
  {
    id: "artanh",
    label: { text: "artanh", latex: "\\operatorname{artanh}(\\square)", glyphId: "artanh" },
    a11yLabel: "inverse hyperbolic tangent",
    a11yHint: "Inserts artanh function",
    featureId: "hyperbolic_inverse",
    action: tpl("\\operatorname{artanh}(#@)"),
    page: "trig",
    group: "hyperbolic_inverse"
  },
  {
    id: "deg",
    label: { text: "\u25A1\xB0", latex: "\\square^\\circ", glyphId: "deg" },
    a11yLabel: "degrees",
    a11yHint: "Inserts degree angle marker",
    featureId: "degrees",
    action: tpl("#?^\\circ"),
    page: "trig",
    group: "angles"
  },
  {
    id: "rad",
    label: { text: "rad", latex: "\\mathrm{rad}", glyphId: "rad" },
    a11yLabel: "radians",
    a11yHint: "Inserts radian unit marker",
    featureId: "degrees",
    action: tpl("\\mathrm{rad}"),
    page: "trig",
    group: "angles",
    isPermanentStub: true
  },
  {
    id: "dms_dm",
    label: { text: "\u25A1\xB0\u25A1\u2032", latex: "\\square^\\circ\\square'", glyphId: "dms_dm" },
    a11yLabel: "degrees and minutes",
    a11yHint: "Inserts degrees and minutes template",
    featureId: "dms",
    action: tpl("#?^\\circ#?'"),
    page: "trig",
    group: "angles"
  },
  {
    id: "dms_full",
    label: { text: "\u25A1\xB0\u25A1\u2032\u25A1\u2033", latex: "\\square^\\circ\\square'\\square''", glyphId: "dms_full" },
    a11yLabel: "degrees minutes seconds",
    a11yHint: "Inserts degrees, minutes, and seconds template",
    featureId: "dms",
    action: tpl("#?^\\circ#?'#?''"),
    page: "trig",
    group: "angles"
  }
];
var CALCULUS_KEYS = [
  {
    id: "lim",
    label: { text: "lim", latex: "\\lim_{x\\to \\square}\\square", glyphId: "lim" },
    a11yLabel: "limit",
    a11yHint: "Inserts a two-sided limit template",
    featureId: "limit",
    action: tpl("\\lim_{x\\to #?}#@"),
    page: "calculus",
    group: "limits"
  },
  {
    id: "lim_plus",
    label: { text: "lim\u207A", latex: "\\lim_{x\\to \\square^{+}}\\square", glyphId: "lim_plus" },
    a11yLabel: "right-hand limit",
    a11yHint: "Inserts a right-hand one-sided limit",
    featureId: "limit_one_sided",
    action: tpl("\\lim_{x\\to #?^{+}}#@"),
    page: "calculus",
    group: "limits"
  },
  {
    id: "lim_minus",
    label: { text: "lim\u207B", latex: "\\lim_{x\\to \\square^{-}}\\square", glyphId: "lim_minus" },
    a11yLabel: "left-hand limit",
    a11yHint: "Inserts a left-hand one-sided limit",
    featureId: "limit_one_sided",
    action: tpl("\\lim_{x\\to #?^{-}}#@"),
    page: "calculus",
    group: "limits"
  },
  {
    id: "infinity",
    label: { text: "\u221E", latex: "\\infty", glyphId: "infinity" },
    a11yLabel: "infinity",
    a11yHint: "Inserts infinity symbol",
    featureId: "infinity",
    action: tpl("\\infty"),
    page: "calculus",
    group: "limits"
  },
  {
    id: "deriv_dx",
    label: { text: "d/dx", latex: "\\frac{d}{dx}\\left(\\square\\right)", glyphId: "deriv_dx" },
    a11yLabel: "derivative with respect to x",
    a11yHint: "Inserts derivative with respect to x",
    featureId: "derivative",
    action: tpl("\\frac{d}{dx}\\left(#@\\right)"),
    page: "calculus",
    group: "calculus"
  },
  {
    id: "deriv_var",
    label: {
      text: "d/d\u25A1",
      latex: "\\frac{d}{d\\square}\\left(\\square\\right)",
      glyphId: "deriv_var"
    },
    a11yLabel: "derivative with custom variable",
    a11yHint: "Inserts derivative with variable placeholder",
    featureId: "derivative_var",
    action: tpl("\\frac{d}{d#?}\\left(#@\\right)"),
    page: "calculus",
    group: "calculus"
  },
  {
    id: "deriv_nth",
    label: {
      text: "d\u207F/d\u25A1\u207F",
      latex: "\\frac{d^{\\square}}{d\\square^{\\square}}\\left(\\square\\right)",
      glyphId: "deriv_nth"
    },
    a11yLabel: "nth derivative",
    a11yHint: "Inserts higher-order derivative template",
    featureId: "derivative_nth",
    action: tpl("\\frac{d^{#?}}{d#?^{#?}}\\left(#@\\right)"),
    page: "calculus",
    group: "calculus"
  },
  {
    id: "int_dx",
    label: { text: "\u222B\u25A1dx", latex: "\\int \\square\\,dx", glyphId: "int_dx" },
    a11yLabel: "indefinite integral",
    a11yHint: "Inserts indefinite integral with respect to x",
    featureId: "integral",
    action: tpl("\\int #@\\,dx"),
    page: "calculus",
    group: "calculus"
  },
  {
    id: "int_dvar",
    label: { text: "\u222B\u25A1d\u25A1", latex: "\\int \\square\\,d\\square", glyphId: "int_dvar" },
    a11yLabel: "indefinite integral with custom variable",
    a11yHint: "Inserts indefinite integral with variable placeholder",
    featureId: "integral",
    action: tpl("\\int #@\\,d#?"),
    page: "calculus",
    group: "calculus"
  },
  {
    id: "int_def",
    label: { text: "\u222B\u2090\u1D47", latex: "\\int_{\\square}^{\\square}\\square\\,dx", glyphId: "int_def" },
    a11yLabel: "definite integral",
    a11yHint: "Inserts definite integral with lower and upper bounds",
    featureId: "integral_definite",
    action: tpl("\\int_{#?}^{#?}#@\\,dx"),
    page: "calculus",
    group: "calculus"
  },
  {
    id: "sum",
    label: { text: "\u03A3", latex: "\\sum_{n=\\square}^{\\square}\\square", glyphId: "sum" },
    a11yLabel: "summation",
    a11yHint: "Inserts summation template",
    featureId: "sum",
    action: tpl("\\sum_{n=#?}^{#?}#@"),
    page: "calculus",
    group: "calculus"
  },
  {
    id: "ode_dydx",
    label: { text: "dy/dx", latex: "\\frac{dy}{dx}", glyphId: "ode_dydx" },
    a11yLabel: "d y over d x",
    a11yHint: "Inserts differential quotient dy/dx",
    featureId: "ode",
    action: tpl("\\frac{dy}{dx}"),
    page: "calculus",
    group: "ode"
  },
  {
    id: "ode_dx",
    label: { text: "dx", latex: "dx", glyphId: "ode_dx" },
    a11yLabel: "differential dx",
    a11yHint: "Inserts differential dx",
    featureId: "ode",
    action: tpl("dx"),
    page: "calculus",
    group: "ode"
  },
  {
    id: "ode_dy",
    label: { text: "dy", latex: "dy", glyphId: "ode_dy" },
    a11yLabel: "differential dy",
    a11yHint: "Inserts differential dy",
    featureId: "ode",
    action: tpl("dy"),
    page: "calculus",
    group: "ode"
  },
  {
    id: "ode_yprime",
    label: { text: "y\u2032", latex: "y'", glyphId: "ode_yprime" },
    a11yLabel: "y prime",
    a11yHint: "Inserts first derivative y prime",
    featureId: "ode",
    action: tpl("y'"),
    page: "calculus",
    group: "ode"
  }
];
var KEYPAD_REGISTRY = {
  basic: BASIC_KEYS,
  functions: FUNCTIONS_KEYS,
  trig: TRIG_KEYS,
  calculus: CALCULUS_KEYS
};
function flattenKeys(registry = KEYPAD_REGISTRY) {
  const result = [];
  const visit = (key) => {
    result.push(key);
    if (key.longPress) {
      for (const alt of key.longPress) {
        visit(alt);
      }
    }
  };
  for (const page of Object.keys(registry)) {
    for (const key of registry[page]) {
      visit(key);
    }
  }
  return result;
}
function validateKeyRegistry(registry = KEYPAD_REGISTRY) {
  const errors = [];
  const seenIds = /* @__PURE__ */ new Set();
  const validateKey = (key, expectedPage) => {
    if (seenIds.has(key.id)) {
      errors.push({
        code: "duplicate_id",
        keyId: key.id,
        message: `Duplicate key id "${key.id}"`
      });
    } else {
      seenIds.add(key.id);
    }
    if (key.page !== expectedPage) {
      errors.push({
        code: "page_mismatch",
        keyId: key.id,
        message: `Key "${key.id}" declares page "${key.page}" inside "${expectedPage}"`
      });
    }
    if (!key.a11yLabel.trim()) {
      errors.push({
        code: "missing_a11y_label",
        keyId: key.id,
        message: `Key "${key.id}" is missing a non-empty a11yLabel`
      });
    }
    if (!key.a11yHint.trim()) {
      errors.push({
        code: "missing_a11y_hint",
        keyId: key.id,
        message: `Key "${key.id}" is missing a non-empty a11yHint`
      });
    }
    if (key.featureId !== null && !KNOWN_FEATURE_ID_SET.has(key.featureId)) {
      errors.push({
        code: "unknown_feature_id",
        keyId: key.id,
        message: `Key "${key.id}" references unknown FeatureId "${String(key.featureId)}"`
      });
    }
    if (key.span !== void 0 && (!Number.isInteger(key.span) || key.span <= 0)) {
      errors.push({
        code: "invalid_span",
        keyId: key.id,
        message: `Key "${key.id}" has invalid span "${String(key.span)}"`
      });
    }
    if (key.action.kind === "composite" && key.action.steps.length === 0) {
      errors.push({
        code: "empty_composite",
        keyId: key.id,
        message: `Composite key "${key.id}" must declare at least one action step`
      });
    }
    if (key.longPress) {
      for (const alt of key.longPress) {
        validateKey(alt, expectedPage);
      }
    }
  };
  for (const page of Object.keys(registry)) {
    for (const key of registry[page]) {
      validateKey(key, page);
    }
  }
  return errors;
}
function assertValidKeyRegistry(registry = KEYPAD_REGISTRY) {
  const errors = validateKeyRegistry(registry);
  if (errors.length > 0) {
    const summary = errors.map((e) => `[${e.code}] ${e.keyId}: ${e.message}`).join("; ");
    throw new Error(`Invalid keypad registry: ${summary}`);
  }
}
function getReferencedFeatureIds(registry = KEYPAD_REGISTRY) {
  const used = /* @__PURE__ */ new Set();
  for (const key of flattenKeys(registry)) {
    if (key.featureId !== null) {
      used.add(key.featureId);
    }
  }
  return used;
}
var isDevEnvironment = typeof __DEV__ !== "undefined" && __DEV__ || typeof process !== "undefined" && true;
if (isDevEnvironment) {
  assertValidKeyRegistry(KEYPAD_REGISTRY);
}

// src/keypad/holdRepeat.ts
var HOLD_INITIAL_DELAY_MS = 350;
var HOLD_SLOW_INTERVAL_MS = 110;
var HOLD_FAST_INTERVAL_MS = 55;
var HOLD_ACCELERATE_AFTER_REPEATS = 6;
function createHoldRepeatController() {
  let delayTimer = null;
  let repeatTimer = null;
  let active = false;
  let repeatCount = 0;
  const clearTimers = () => {
    if (delayTimer !== null) {
      clearTimeout(delayTimer);
      delayTimer = null;
    }
    if (repeatTimer !== null) {
      clearTimeout(repeatTimer);
      repeatTimer = null;
    }
  };
  const scheduleNext = (onTick) => {
    if (!active) {
      return;
    }
    const interval = repeatCount >= HOLD_ACCELERATE_AFTER_REPEATS ? HOLD_FAST_INTERVAL_MS : HOLD_SLOW_INTERVAL_MS;
    repeatTimer = setTimeout(() => {
      if (!active) {
        return;
      }
      repeatCount += 1;
      onTick();
      scheduleNext(onTick);
    }, interval);
  };
  return {
    start(onTick) {
      clearTimers();
      active = true;
      repeatCount = 0;
      delayTimer = setTimeout(() => {
        if (!active) {
          return;
        }
        repeatCount += 1;
        onTick();
        scheduleNext(onTick);
      }, HOLD_INITIAL_DELAY_MS);
    },
    stop() {
      active = false;
      repeatCount = 0;
      clearTimers();
    },
    isActive() {
      return active;
    }
  };
}

// src/keypad/sessionState.ts
var SESSION_KEY = "stepsolver:keypad-page";
var memoryFallbackPage = "basic";
function isKeypadPageId(value) {
  return KEYPAD_PAGES.includes(value);
}
function getLastKeypadPage() {
  if (typeof window !== "undefined") {
    try {
      const saved = window.sessionStorage.getItem(SESSION_KEY);
      if (saved && isKeypadPageId(saved)) {
        return saved;
      }
    } catch {
    }
  }
  return memoryFallbackPage;
}
function setLastKeypadPage(page) {
  memoryFallbackPage = page;
  if (typeof window !== "undefined") {
    try {
      window.sessionStorage.setItem(SESSION_KEY, page);
    } catch {
    }
  }
}
function resetKeypadSessionPage() {
  memoryFallbackPage = "basic";
  if (typeof window !== "undefined") {
    try {
      window.sessionStorage.removeItem(SESSION_KEY);
    } catch {
    }
  }
}

// src/capabilities/gating.ts
var DEFAULT_SOFT_LIMITS = {
  max_rows: 8,
  request_bytes: 4096,
  expression_characters: 2048,
  ast_nodes: 256,
  ast_depth: 32,
  symbols: 64,
  matrix_rows: 8,
  matrix_columns: 8,
  steps: 64
};
var STUB_ANNOUNCEMENT = "not available yet";
var KNOWN_FEATURES_SET = new Set(FEATURE_IDS);
var defaultLogger = {
  warn(message) {
    console.warn(message);
  }
};
function isPlainRecord(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function readPositiveInt(value, fallback) {
  return typeof value === "number" && Number.isInteger(value) && value >= 1 ? value : fallback;
}
function parseCapabilitiesResponse(raw, logger = defaultLogger) {
  if (!isPlainRecord(raw)) {
    return null;
  }
  const schemaVersion = raw["schema_version"];
  if (typeof schemaVersion !== "number" || !Number.isInteger(schemaVersion) || schemaVersion < 1) {
    return null;
  }
  if (schemaVersion > KNOWN_SCHEMA_VERSION) {
    logger.warn(
      `[capabilities] Received schema_version ${String(schemaVersion)} higher than known ${String(KNOWN_SCHEMA_VERSION)}; continuing in tolerant mode.`
    );
  }
  const engineVersion = typeof raw["engine_version"] === "string" ? raw["engine_version"] : "unknown";
  const rawLimits = isPlainRecord(raw["limits"]) ? raw["limits"] : {};
  const limits = {
    max_rows: readPositiveInt(rawLimits["max_rows"], DEFAULT_SOFT_LIMITS.max_rows),
    request_bytes: readPositiveInt(rawLimits["request_bytes"], DEFAULT_SOFT_LIMITS.request_bytes),
    expression_characters: readPositiveInt(
      rawLimits["expression_characters"],
      DEFAULT_SOFT_LIMITS.expression_characters
    ),
    ast_nodes: readPositiveInt(rawLimits["ast_nodes"], DEFAULT_SOFT_LIMITS.ast_nodes),
    ast_depth: readPositiveInt(rawLimits["ast_depth"], DEFAULT_SOFT_LIMITS.ast_depth),
    symbols: readPositiveInt(rawLimits["symbols"], DEFAULT_SOFT_LIMITS.symbols),
    matrix_rows: readPositiveInt(rawLimits["matrix_rows"], DEFAULT_SOFT_LIMITS.matrix_rows),
    matrix_columns: readPositiveInt(rawLimits["matrix_columns"], DEFAULT_SOFT_LIMITS.matrix_columns),
    steps: readPositiveInt(rawLimits["steps"], DEFAULT_SOFT_LIMITS.steps)
  };
  const rawFeatures = isPlainRecord(raw["features"]) ? raw["features"] : {};
  const features = {};
  for (const [key, value] of Object.entries(rawFeatures)) {
    if (KNOWN_FEATURES_SET.has(key) && typeof value === "boolean") {
      features[key] = value;
    }
  }
  return {
    schema_version: schemaVersion,
    engine_version: engineVersion,
    limits,
    features
  };
}
function isKeyEnabled(featureId, capabilities, devOverrides) {
  if (featureId === null) {
    return true;
  }
  if (devOverrides && Object.prototype.hasOwnProperty.call(devOverrides, featureId)) {
    return devOverrides[featureId] === true;
  }
  if (capabilities === null) {
    return false;
  }
  return capabilities.features[featureId] === true;
}
function getEffectiveFeatures(capabilities, devOverrides) {
  const result = {};
  for (const id of FEATURE_IDS) {
    result[id] = isKeyEnabled(id, capabilities, devOverrides);
  }
  return result;
}
function getCapabilityLimits(capabilities) {
  return capabilities?.limits ?? DEFAULT_SOFT_LIMITS;
}
function evaluateKeyState(key, capabilities, devOverrides) {
  const enabled = isKeyEnabled(key.featureId, capabilities, devOverrides);
  const isStub = !enabled;
  return {
    enabled,
    isStub,
    a11yStateDisabled: isStub,
    a11yHint: isStub ? `${key.a11yLabel}: ${STUB_ANNOUNCEMENT}` : key.a11yHint
  };
}
function handleKeyPress(key, capabilities, handlers, devOverrides) {
  if (!isKeyEnabled(key.featureId, capabilities, devOverrides)) {
    handlers.onStubPress(key, `${key.a11yLabel} is ${STUB_ANNOUNCEMENT}.`);
    return false;
  }
  handlers.onExecute(key.action, key);
  return true;
}

// src/capabilities/storage.ts
var KEY_PREFIX = "stepsolver:capabilities:v";
function cacheStorageKey(schemaVersion) {
  return `${KEY_PREFIX}${String(schemaVersion)}`;
}
var PersistedCapabilitiesStorage = class {
  adapter;
  constructor(adapter) {
    this.adapter = adapter;
  }
  async get(schemaVersion) {
    try {
      const raw = await this.adapter.getItem(cacheStorageKey(schemaVersion));
      if (!raw) {
        return null;
      }
      const parsed = JSON.parse(raw);
      return parseCapabilitiesResponse(parsed);
    } catch {
      return null;
    }
  }
  async set(payload) {
    try {
      await this.adapter.setItem(cacheStorageKey(payload.schema_version), JSON.stringify(payload));
    } catch {
    }
  }
  async clear(schemaVersion) {
    if (schemaVersion !== void 0) {
      try {
        await this.adapter.removeItem(cacheStorageKey(schemaVersion));
      } catch {
      }
    }
  }
};
var MemoryCapabilitiesStorage = class {
  entries = /* @__PURE__ */ new Map();
  get(schemaVersion) {
    return Promise.resolve(this.entries.get(cacheStorageKey(schemaVersion)) ?? null);
  }
  set(payload) {
    this.entries.set(cacheStorageKey(payload.schema_version), payload);
    return Promise.resolve();
  }
  clear(schemaVersion) {
    if (schemaVersion === void 0) {
      this.entries.clear();
    } else {
      this.entries.delete(cacheStorageKey(schemaVersion));
    }
    return Promise.resolve();
  }
};
function createBrowserCapabilitiesStorage() {
  if (typeof window !== "undefined") {
    try {
      const ls = window.localStorage;
      return new PersistedCapabilitiesStorage({
        getItem: (key) => ls.getItem(key),
        setItem: (key, value) => {
          ls.setItem(key, value);
        },
        removeItem: (key) => {
          ls.removeItem(key);
        }
      });
    } catch {
    }
  }
  return new MemoryCapabilitiesStorage();
}

// src/capabilities/devOverrides.ts
function createDevOverrideController(isDev) {
  let overrides = {};
  const listeners = /* @__PURE__ */ new Set();
  const notify = () => {
    for (const listener of listeners) {
      listener();
    }
  };
  return {
    getOverrides() {
      return isDev ? overrides : {};
    },
    setOverride(featureId, value) {
      if (!isDev) {
        return;
      }
      const next = {};
      for (const [key, entry] of Object.entries(overrides)) {
        if (key !== featureId && typeof entry === "boolean") {
          next[key] = entry;
        }
      }
      if (value !== void 0) {
        next[featureId] = value;
      }
      overrides = next;
      notify();
    },
    reset() {
      if (!isDev) {
        return;
      }
      overrides = {};
      notify();
    },
    subscribe(listener) {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    }
  };
}

// src/capabilities/store.ts
function subscribeBrowserOnline(onReconnect) {
  if (typeof window === "undefined") {
    return () => {
    };
  }
  window.addEventListener("online", onReconnect);
  return () => {
    window.removeEventListener("online", onReconnect);
  };
}
function createCapabilitiesStore(options) {
  const storage = options.storage ?? createBrowserCapabilitiesStorage();
  const devOverrides = options.devOverrides ?? createDevOverrideController(options.isDev ?? false);
  const listeners = /* @__PURE__ */ new Set();
  let status = "loading";
  let capabilities = null;
  let fromCache = false;
  let error = null;
  let destroyed = false;
  let requestSeq = 0;
  let activeAbort = null;
  const buildSnapshot = () => {
    const overrides = devOverrides.getOverrides();
    return {
      status,
      capabilities,
      limits: getCapabilityLimits(capabilities),
      features: getEffectiveFeatures(capabilities, overrides),
      overrides,
      fromCache,
      error
    };
  };
  let snapshot = buildSnapshot();
  const emit = () => {
    snapshot = buildSnapshot();
    for (const listener of listeners) {
      listener(snapshot);
    }
  };
  const unsubscribeOverrides = devOverrides.subscribe(() => {
    emit();
  });
  const refresh = async () => {
    const seq = ++requestSeq;
    activeAbort?.abort();
    const controller = new AbortController();
    activeAbort = controller;
    status = "loading";
    error = null;
    emit();
    const isStale = () => destroyed || seq !== requestSeq;
    try {
      const raw = await options.fetcher(controller.signal);
      if (isStale()) {
        return;
      }
      const parsed = parseCapabilitiesResponse(raw, options.logger);
      if (!parsed) {
        throw new Error("Invalid capabilities payload");
      }
      await storage.set(parsed);
      if (isStale()) {
        return;
      }
      capabilities = parsed;
      fromCache = false;
      status = "ready";
      emit();
    } catch (err) {
      if (isStale()) {
        return;
      }
      const cached = await storage.get(KNOWN_SCHEMA_VERSION);
      if (isStale()) {
        return;
      }
      error = err instanceof Error ? err.message : "Failed to load capabilities";
      if (cached) {
        capabilities = cached;
        fromCache = true;
      } else {
        fromCache = false;
      }
      status = "failed";
      emit();
    }
  };
  const unsubscribeReconnect = (options.subscribeReconnect ?? subscribeBrowserOnline)(() => {
    void refresh();
  });
  return {
    getSnapshot() {
      return snapshot;
    },
    isEnabled(featureId) {
      return isKeyEnabled(featureId, capabilities, devOverrides.getOverrides());
    },
    refresh,
    subscribe(listener) {
      listeners.add(listener);
      listener(snapshot);
      return () => {
        listeners.delete(listener);
      };
    },
    destroy() {
      destroyed = true;
      activeAbort?.abort();
      unsubscribeOverrides();
      unsubscribeReconnect();
      listeners.clear();
    },
    devOverrides
  };
}

// src/ui/glyphs.ts
var SVG_NS = "http://www.w3.org/2000/svg";
function createSvgElement(doc, tag, attrs) {
  const node = doc.createElementNS(SVG_NS, tag);
  for (const [name, value] of Object.entries(attrs)) {
    node.setAttribute(name, value);
  }
  return node;
}
function createKeyGlyphElement(doc, label) {
  switch (label.glyphId) {
    case "backspace": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg"
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M9 5H20a1.5 1.5 0 0 1 1.5 1.5v11A1.5 1.5 0 0 1 20 19H9l-6-7 6-7Z",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linejoin": "round"
        }),
        createSvgElement(doc, "line", {
          x1: "12",
          y1: "9.5",
          x2: "17",
          y2: "14.5",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linecap": "round"
        }),
        createSvgElement(doc, "line", {
          x1: "17",
          y1: "9.5",
          x2: "12",
          y2: "14.5",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linecap": "round"
        })
      );
      return svg;
    }
    case "nav_left": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg"
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M19 12H5m6-6-6 6 6 6",
          stroke: "currentColor",
          "stroke-width": "1.9",
          "stroke-linecap": "round",
          "stroke-linejoin": "round"
        })
      );
      return svg;
    }
    case "nav_right": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg"
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M5 12h14m-6-6 6 6-6 6",
          stroke: "currentColor",
          "stroke-width": "1.9",
          "stroke-linecap": "round",
          "stroke-linejoin": "round"
        })
      );
      return svg;
    }
    case "enter_row": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg"
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M19 5v7a2 2 0 0 1-2 2H6m4-4-4 4 4 4",
          stroke: "currentColor",
          "stroke-width": "1.9",
          "stroke-linecap": "round",
          "stroke-linejoin": "round"
        })
      );
      return svg;
    }
    case "fraction": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "22",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg"
      });
      svg.append(
        createSvgElement(doc, "rect", {
          x: "8.5",
          y: "3",
          width: "7",
          height: "6",
          rx: "1.2",
          class: "keypad-slot-rect",
          "stroke-width": "1.5"
        }),
        createSvgElement(doc, "line", {
          x1: "5",
          y1: "12",
          x2: "19",
          y2: "12",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linecap": "round"
        }),
        createSvgElement(doc, "rect", {
          x: "8.5",
          y: "15",
          width: "7",
          height: "6",
          rx: "1.2",
          class: "keypad-slot-rect",
          "stroke-width": "1.5"
        })
      );
      return svg;
    }
    case "sqrt": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "22",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg"
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M3 13h3l3 7 4-14h8",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linecap": "round",
          "stroke-linejoin": "round"
        }),
        createSvgElement(doc, "rect", {
          x: "14.5",
          y: "10.5",
          width: "5.5",
          height: "5.5",
          rx: "1",
          class: "keypad-slot-rect",
          "stroke-width": "1.4"
        })
      );
      return svg;
    }
    case "abs": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg"
      });
      svg.append(
        createSvgElement(doc, "line", {
          x1: "6.5",
          y1: "4",
          x2: "6.5",
          y2: "20",
          stroke: "currentColor",
          "stroke-width": "1.9",
          "stroke-linecap": "round"
        }),
        createSvgElement(doc, "rect", {
          x: "9.2",
          y: "8.5",
          width: "5.6",
          height: "7",
          rx: "1",
          class: "keypad-slot-rect",
          "stroke-width": "1.4"
        }),
        createSvgElement(doc, "line", {
          x1: "17.5",
          y1: "4",
          x2: "17.5",
          y2: "20",
          stroke: "currentColor",
          "stroke-width": "1.9",
          "stroke-linecap": "round"
        })
      );
      return svg;
    }
    case "int_dx":
    case "int_dvar":
    case "int_def": {
      const wrap = doc.createElement("span");
      wrap.className = "keypad-glyph-row";
      wrap.setAttribute("aria-hidden", "true");
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 16 24",
        width: "14",
        height: "20",
        fill: "none",
        class: "keypad-glyph-svg"
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M11 4c-2 0-2.5 1.8-2.8 5l-.4 6c-.3 3.2-.8 5-2.8 5",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linecap": "round"
        })
      );
      const text = doc.createElement("span");
      text.className = "keypad-glyph-text is-compact";
      text.textContent = label.glyphId === "int_def" ? "\u2090\u1D47dx" : label.glyphId === "int_dvar" ? "\u25A1d\u25A1" : "\u25A1dx";
      wrap.append(svg, text);
      return wrap;
    }
    default: {
      const span = doc.createElement("span");
      span.className = label.text.length >= 4 ? "keypad-glyph-text is-compact" : "keypad-glyph-text";
      span.setAttribute("aria-hidden", "true");
      span.textContent = label.text;
      return span;
    }
  }
}

// src/a11y/locale.ts
var SUPPORTED_LOCALES = ["en", "es", "fr", "de", "ar"];
var COMMA_LOCALES = /* @__PURE__ */ new Set(["es", "fr", "de"]);
var P_SHORT = { basic: "123", functions: "f(x)", trig: "sin", calculus: "\u222B dx" };
var PACKS = [
  [
    "en",
    "ltr",
    ".",
    "not available yet",
    "Hold for alternate keys",
    "selected",
    ["Basic keypad page", "Functions keypad page", "Trigonometry keypad page", "Calculus keypad page"],
    "Keypad pages|Keypad|Solve|Answer|Preview|Step-by-step|Show all steps|Next step|Retry|Search solved problems|Language|Layout|Standard|Left|Right",
    {}
  ],
  [
    "es",
    "ltr",
    ",",
    "no disponible todav\xEDa",
    "Mant\xE9n pulsado para alternativos",
    "seleccionada",
    ["P\xE1gina teclado b\xE1sico", "P\xE1gina de funciones", "P\xE1gina de trigonometr\xEDa", "P\xE1gina de c\xE1lculo"],
    "P\xE1ginas del teclado|Teclado|Resolver|Respuesta|Vista previa|Paso a paso|Mostrar todos|Siguiente paso|Reintentar|Buscar historial|Idioma|Dise\xF1o|Est\xE1ndar|Zurdo|Diestro",
    { decimal: "coma decimal", fraction: "fracci\xF3n", sqrt: "ra\xEDz cuadrada", backspace: "borrar" }
  ],
  [
    "fr",
    "ltr",
    ",",
    "pas encore disponible",
    "Maintenir pour variantes",
    "s\xE9lectionn\xE9e",
    ["Clavier de base", "Clavier fonctions", "Clavier trigonom\xE9trie", "Clavier calcul"],
    "Pages du clavier|Clavier|R\xE9soudre|R\xE9ponse|Aper\xE7u|\xC9tape par \xE9tape|Tout afficher|\xC9tape suivante|R\xE9essayer|Rechercher l'historique|Langue|Disposition|Standard|Gaucher|Droitier",
    { decimal: "virgule d\xE9cimale", fraction: "fraction", sqrt: "racine carr\xE9e", backspace: "effacer" }
  ],
  [
    "de",
    "ltr",
    ",",
    "noch nicht verf\xFCgbar",
    "Gedr\xFCckt halten",
    "ausgew\xE4hlt",
    ["Basis-Tastatur", "Funktions-Tastatur", "Trigonometrie-Tastatur", "Analysis-Tastatur"],
    "Tastaturseiten|Tastatur|L\xF6sen|Antwort|Vorschau|Schritt f\xFCr Schritt|Alle zeigen|N\xE4chster Schritt|Erneut|Verlauf durchsuchen|Sprache|Layout|Standard|Links|Rechts",
    { decimal: "Dezimalkomma", fraction: "Bruch", sqrt: "Quadratwurzel", backspace: "L\xF6schen" }
  ],
  [
    "ar",
    "rtl",
    ".",
    "\u063A\u064A\u0631 \u0645\u062A\u0627\u062D \u0628\u0639\u062F",
    "\u0627\u0636\u063A\u0637 \u0645\u0637\u0648\u0644\u0627 \u0644\u0644\u0628\u062F\u0627\u0626\u0644",
    "\u0645\u062D\u062F\u062F",
    ["\u0627\u0644\u0645\u0641\u0627\u062A\u064A\u062D \u0627\u0644\u0623\u0633\u0627\u0633\u064A\u0629", "\u0627\u0644\u062F\u0648\u0627\u0644", "\u062D\u0633\u0627\u0628 \u0627\u0644\u0645\u062B\u0644\u062B\u0627\u062A", "\u0627\u0644\u062A\u0641\u0627\u0636\u0644 \u0648\u0627\u0644\u062A\u0643\u0627\u0645\u0644"],
    "\u0635\u0641\u062D\u0627\u062A \u0644\u0648\u062D\u0629 \u0627\u0644\u0645\u0641\u0627\u062A\u064A\u062D|\u0644\u0648\u062D\u0629 \u0627\u0644\u0645\u0641\u0627\u062A\u064A\u062D|\u062D\u0644|\u0627\u0644\u0625\u062C\u0627\u0628\u0629|\u0645\u0639\u0627\u064A\u0646\u0629|\u062E\u0637\u0648\u0629 \u0628\u062E\u0637\u0648\u0629|\u0639\u0631\u0636 \u0627\u0644\u0643\u0644|\u0627\u0644\u062A\u0627\u0644\u064A|\u0625\u0639\u0627\u062F\u0629 \u0627\u0644\u0645\u062D\u0627\u0648\u0644\u0629|\u0628\u062D\u062B \u0627\u0644\u0633\u062C\u0644|\u0627\u0644\u0644\u063A\u0629|\u0627\u0644\u062A\u062E\u0637\u064A\u0637|\u0627\u0641\u062A\u0631\u0627\u0636\u064A|\u064A\u0633\u0627\u0631|\u064A\u0645\u064A\u0646",
    { decimal: "\u0641\u0627\u0635\u0644\u0629 \u0639\u0634\u0631\u064A\u0629", fraction: "\u0643\u0633\u0631", sqrt: "\u062C\u0630\u0631 \u062A\u0631\u0628\u064A\u0639\u064A", backspace: "\u062D\u0630\u0641" }
  ]
];
var LOCALE_TABLE = Object.fromEntries(
  PACKS.map(([loc, dir, sep, stub, alt, sel, pg, uStr, keys]) => {
    const u = uStr.split("|");
    return [
      loc,
      {
        locale: loc,
        dir,
        decimalSeparator: sep,
        stubUnavailable: stub,
        alternatesSuffix: alt,
        pageSelectedAnnouncement: sel,
        pages: {
          basic: { short: P_SHORT.basic, spoken: pg[0] },
          functions: { short: P_SHORT.functions, spoken: pg[1] },
          trig: { short: P_SHORT.trig, spoken: pg[2] },
          calculus: { short: P_SHORT.calculus, spoken: pg[3] }
        },
        ui: {
          keypadPagesLabel: u[0] ?? "",
          keypadToggle: u[1] ?? "",
          solve: u[2] ?? "",
          answer: u[3] ?? "",
          preview: u[4] ?? "",
          stepByStep: u[5] ?? "",
          showAllSteps: u[6] ?? "",
          nextStep: u[7] ?? "",
          retry: u[8] ?? "",
          searchHistory: u[9] ?? "",
          localeLabel: u[10] ?? "",
          handednessLabel: u[11] ?? "",
          handednessDefault: u[12] ?? "",
          handednessLeft: u[13] ?? "",
          handednessRight: u[14] ?? ""
        },
        keySpeechLabels: keys
      }
    ];
  })
);
function normalizeLocale(input) {
  if (!input) return "en";
  const base = input.toLowerCase().split(/[-_]/)[0] ?? "en";
  return SUPPORTED_LOCALES.includes(base) ? base : "en";
}
function isRtlLocale(locale) {
  return locale === "ar";
}
function getDecimalSeparator(locale) {
  return COMMA_LOCALES.has(locale) ? "," : ".";
}
function getLocaleCopy(locale) {
  return LOCALE_TABLE[locale];
}
function formatLocalizedNumberDisplay(text, locale) {
  const sep = getDecimalSeparator(locale);
  return sep === "." ? text : text.replace(/(^|[^\d])(\d+)\.(\d+)/g, `$1$2${sep}$3`);
}
function getLocalizedKeyDisplayText(keyDef, locale) {
  return keyDef.id === "decimal" ? getDecimalSeparator(locale) : keyDef.label.text;
}
function getKeySpeechLabel(keyDef, locale = "en") {
  return getLocaleCopy(locale).keySpeechLabels[keyDef.id] ?? keyDef.a11yLabel;
}
function formatKeyAccessibilityLabel(keyDef, evaluation, locale = "en") {
  const copy = getLocaleCopy(locale);
  const base = getKeySpeechLabel(keyDef, locale);
  if (evaluation.isStub) return `${base}, ${copy.stubUnavailable}`;
  if ((keyDef.longPress?.length ?? 0) > 0) return `${base}, ${copy.alternatesSuffix}`;
  return base;
}

// src/ui/keypadController.ts
var LONG_PRESS_DELAY_MS = 420;
var TOAST_DURATION_MS = 2200;
function mountWebKeypad(options) {
  const doc = options.doc ?? options.container.ownerDocument;
  const root = options.container;
  let activePage = options.initialPage ?? getLastKeypadPage();
  let visible = true;
  let activeLocale = options.locale ?? "en";
  let activeHandedness = options.handedness ?? "default";
  let activeReducedMotion = options.reducedMotion ?? false;
  let activeHapticsEnabled = options.hapticsEnabled ?? false;
  let popoverKey = null;
  let toastText = null;
  let toastTimer = null;
  let devPanelOpen = false;
  let destroyed = false;
  let snapshot = options.store.getSnapshot();
  const activeHoldController = createHoldRepeatController();
  let activeLongPressTimer = null;
  let lastPointerInsertion = null;
  const fireHaptic = (kind) => {
    if (activeHapticsEnabled) {
      options.onHaptic?.(kind);
    }
  };
  const clearLongPressTimer = () => {
    if (activeLongPressTimer !== null) {
      clearTimeout(activeLongPressTimer);
      activeLongPressTimer = null;
    }
  };
  const clearToastTimer = () => {
    if (toastTimer !== null) {
      clearTimeout(toastTimer);
      toastTimer = null;
    }
  };
  const showToast = (message) => {
    toastText = message;
    clearToastTimer();
    renderToast();
    toastTimer = setTimeout(() => {
      toastText = null;
      renderToast();
    }, TOAST_DURATION_MS);
  };
  const localeCopy = () => getLocaleCopy(activeLocale);
  const tabBar = doc.createElement("div");
  tabBar.className = "keypad-tabs";
  tabBar.setAttribute("role", "tablist");
  tabBar.setAttribute("aria-label", localeCopy().ui.keypadPagesLabel);
  tabBar.setAttribute("dir", "ltr");
  const statusLive = doc.createElement("div");
  statusLive.className = "keypad-toast hidden";
  statusLive.setAttribute("role", "status");
  statusLive.setAttribute("aria-live", "polite");
  const gridEl = doc.createElement("div");
  gridEl.className = "keypad-grid";
  gridEl.setAttribute("dir", "ltr");
  const popoverEl = doc.createElement("div");
  popoverEl.className = "keypad-popover hidden";
  popoverEl.setAttribute("role", "menu");
  popoverEl.setAttribute("dir", "ltr");
  const devDrawerEl = doc.createElement("div");
  devDrawerEl.className = "keypad-dev-drawer hidden";
  const announceEl = doc.createElement("span");
  announceEl.className = "sr-only";
  announceEl.setAttribute("aria-live", "polite");
  root.replaceChildren(tabBar, statusLive, gridEl, popoverEl, devDrawerEl, announceEl);
  root.dataset["page"] = activePage;
  root.dataset["handedness"] = activeHandedness;
  root.dataset["reducedMotion"] = String(activeReducedMotion);
  const triggerKey = (keyDef) => {
    if (keyDef.action.kind === "navigatePage") {
      fireHaptic("tap");
      setActivePage(keyDef.action.page);
      return;
    }
    handleKeyPress(
      keyDef,
      snapshot.capabilities,
      {
        onExecute: (action, executedKey) => {
          fireHaptic("tap");
          options.onExecuteAction(action, executedKey);
        },
        onStubPress: (stubKey, hint) => {
          fireHaptic("stub");
          const localizedHint = activeLocale === "en" ? hint : formatKeyAccessibilityLabel(
            stubKey,
            { enabled: false, isStub: true, a11yHint: hint, a11yStateDisabled: true },
            activeLocale
          );
          showToast(localizedHint);
          options.onStubPress?.(stubKey, localizedHint);
        }
      },
      snapshot.overrides
    );
  };
  const closePopover = () => {
    if (!popoverKey) {
      return;
    }
    popoverKey = null;
    renderPopover();
  };
  const openPopover = (keyDef) => {
    if (!keyDef.longPress?.length) {
      return;
    }
    fireHaptic("longPress");
    popoverKey = keyDef;
    renderPopover();
  };
  const buildKeyButton = (keyDef, inPopover) => {
    const evaluation = evaluateKeyState(keyDef, snapshot.capabilities, snapshot.overrides);
    const btn = doc.createElement("button");
    btn.type = "button";
    btn.className = "keypad-key symbol-key";
    btn.dataset["keyId"] = keyDef.id;
    btn.dataset["group"] = keyDef.group;
    if (keyDef.span && keyDef.span > 1 && !inPopover) {
      btn.classList.add("is-wide");
      btn.style.gridColumn = `span ${String(keyDef.span)}`;
    }
    if (keyDef.id === "enter_row") {
      btn.classList.add("is-accent");
    } else if (keyDef.group === "operators" || keyDef.group === "editing" || keyDef.group === "relations") {
      btn.classList.add("is-operator");
    }
    if (evaluation.isStub) {
      btn.classList.add("is-stub");
      btn.setAttribute("aria-disabled", "true");
    } else {
      btn.setAttribute("aria-disabled", "false");
    }
    const speechLabel = formatKeyAccessibilityLabel(keyDef, evaluation, activeLocale);
    btn.setAttribute("aria-label", speechLabel);
    btn.title = evaluation.isStub ? speechLabel : evaluation.a11yHint;
    if (inPopover) {
      btn.setAttribute("role", "menuitem");
    }
    const localizedLabel = {
      ...keyDef.label,
      text: getLocalizedKeyDisplayText(keyDef, activeLocale)
    };
    btn.append(createKeyGlyphElement(doc, localizedLabel));
    const hasAlternates = !inPopover && (keyDef.longPress?.length ?? 0) > 0;
    if (hasAlternates) {
      const indicator = doc.createElement("span");
      indicator.className = "keypad-alt-indicator";
      indicator.setAttribute("aria-hidden", "true");
      btn.append(indicator);
    }
    let didLongPress = false;
    let didRepeat = false;
    btn.addEventListener("pointerdown", (event) => {
      if (event.pointerType === "mouse" && event.button !== 0) {
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      btn.classList.add("is-pressed");
      didLongPress = false;
      didRepeat = false;
      if (keyDef.repeatOnHold && evaluation.enabled) {
        activeHoldController.start(() => {
          didRepeat = true;
          triggerKey(keyDef);
        });
      }
      if (hasAlternates) {
        clearLongPressTimer();
        activeLongPressTimer = setTimeout(() => {
          didLongPress = true;
          activeHoldController.stop();
          openPopover(keyDef);
        }, LONG_PRESS_DELAY_MS);
      }
      if (event.pointerType === "mouse" && !keyDef.repeatOnHold && !hasAlternates) {
        lastPointerInsertion = { keyId: keyDef.id, at: Date.now() };
        triggerKey(keyDef);
      }
    });
    const release = () => {
      btn.classList.remove("is-pressed");
      activeHoldController.stop();
      clearLongPressTimer();
    };
    btn.addEventListener("pointerup", release);
    btn.addEventListener("pointercancel", release);
    btn.addEventListener("pointerleave", release);
    btn.addEventListener("contextmenu", (event) => {
      if (!hasAlternates) {
        return;
      }
      event.preventDefault();
      openPopover(keyDef);
    });
    btn.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      if (didLongPress || didRepeat) {
        didLongPress = false;
        didRepeat = false;
        return;
      }
      if (lastPointerInsertion && lastPointerInsertion.keyId === keyDef.id && Date.now() - lastPointerInsertion.at < 800) {
        lastPointerInsertion = null;
        return;
      }
      lastPointerInsertion = null;
      if (event.altKey && hasAlternates) {
        openPopover(keyDef);
        return;
      }
      triggerKey(keyDef);
      if (inPopover) {
        closePopover();
      }
    });
    return btn;
  };
  function renderTabs() {
    const copy = localeCopy();
    tabBar.setAttribute("aria-label", copy.ui.keypadPagesLabel);
    const nodes = [];
    for (const pageId of KEYPAD_PAGES) {
      const selected = pageId === activePage;
      const tab = doc.createElement("button");
      tab.type = "button";
      tab.className = selected ? "keypad-tab is-active" : "keypad-tab";
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-selected", String(selected));
      tab.setAttribute("aria-label", copy.pages[pageId].spoken);
      tab.dataset["page"] = pageId;
      tab.tabIndex = selected ? 0 : -1;
      tab.textContent = copy.pages[pageId].short;
      tab.addEventListener("pointerdown", (event) => {
        event.preventDefault();
      });
      tab.addEventListener("click", () => {
        setActivePage(pageId);
      });
      tab.addEventListener("keydown", (event) => {
        if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") {
          return;
        }
        event.preventDefault();
        const idx = KEYPAD_PAGES.indexOf(pageId);
        const delta = event.key === "ArrowRight" ? 1 : -1;
        const nextIdx = (idx + delta + KEYPAD_PAGES.length) % KEYPAD_PAGES.length;
        const nextPage = KEYPAD_PAGES[nextIdx];
        if (nextPage) {
          setActivePage(nextPage);
          const nextTab = tabBar.querySelector(`[data-page="${nextPage}"]`);
          nextTab?.focus();
        }
      });
      nodes.push(tab);
    }
    if (options.showDevControls) {
      const devBtn = doc.createElement("button");
      devBtn.type = "button";
      devBtn.className = devPanelOpen ? "keypad-dev-toggle is-active" : "keypad-dev-toggle";
      devBtn.setAttribute("aria-expanded", String(devPanelOpen));
      devBtn.setAttribute("aria-label", "Toggle developer capability overrides");
      devBtn.textContent = "Flags";
      devBtn.addEventListener("click", () => {
        devPanelOpen = !devPanelOpen;
        renderTabs();
        renderDevDrawer();
      });
      nodes.push(devBtn);
    }
    tabBar.replaceChildren(...nodes);
  }
  function renderGrid() {
    const copy = localeCopy();
    const keys = KEYPAD_REGISTRY[activePage];
    gridEl.dataset["page"] = activePage;
    gridEl.setAttribute("role", "tabpanel");
    gridEl.setAttribute("aria-label", copy.pages[activePage].spoken);
    gridEl.setAttribute("dir", "ltr");
    gridEl.replaceChildren(...keys.map((keyDef) => buildKeyButton(keyDef, false)));
  }
  function renderToast() {
    if (!toastText) {
      statusLive.textContent = "";
      statusLive.classList.add("hidden");
      return;
    }
    statusLive.textContent = toastText;
    statusLive.classList.remove("hidden");
  }
  function renderPopover() {
    if (!popoverKey?.longPress?.length) {
      popoverEl.replaceChildren();
      popoverEl.classList.add("hidden");
      return;
    }
    popoverEl.classList.remove("hidden");
    const caption = doc.createElement("span");
    caption.className = "keypad-popover-caption";
    caption.textContent = `${popoverKey.a11yLabel} alternates`;
    const row = doc.createElement("div");
    row.className = "keypad-popover-row";
    row.replaceChildren(...popoverKey.longPress.map((alt) => buildKeyButton(alt, true)));
    const closeBtn = doc.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "keypad-popover-close";
    closeBtn.setAttribute("aria-label", "Close alternate keys");
    closeBtn.textContent = "\xD7";
    closeBtn.addEventListener("click", closePopover);
    popoverEl.replaceChildren(caption, row, closeBtn);
  }
  function renderDevDrawer() {
    if (!options.showDevControls || !devPanelOpen) {
      devDrawerEl.replaceChildren();
      devDrawerEl.classList.add("hidden");
      return;
    }
    devDrawerEl.classList.remove("hidden");
    const header = doc.createElement("div");
    header.className = "keypad-dev-header";
    const title = doc.createElement("strong");
    title.textContent = "Dev Capability Overrides";
    const resetBtn = doc.createElement("button");
    resetBtn.type = "button";
    resetBtn.textContent = "Reset";
    resetBtn.addEventListener("click", () => {
      options.store.devOverrides.reset();
    });
    header.append(title, resetBtn);
    const list = doc.createElement("div");
    list.className = "keypad-dev-list";
    for (const featureId of FEATURE_IDS) {
      const btn = doc.createElement("button");
      btn.type = "button";
      const hasOverride = Object.prototype.hasOwnProperty.call(snapshot.overrides, featureId);
      const enabled = snapshot.features[featureId] === true;
      btn.className = hasOverride ? "keypad-dev-chip is-overridden" : "keypad-dev-chip";
      btn.textContent = `${featureId}: ${enabled ? "ON" : "OFF"}`;
      btn.addEventListener("click", () => {
        cycleFeatureOverride(featureId);
      });
      list.append(btn);
    }
    devDrawerEl.replaceChildren(header, list);
  }
  const cycleFeatureOverride = (featureId) => {
    const hasOverride = Object.prototype.hasOwnProperty.call(snapshot.overrides, featureId);
    const current = snapshot.overrides[featureId];
    if (!hasOverride) {
      options.store.devOverrides.setOverride(featureId, true);
    } else if (current) {
      options.store.devOverrides.setOverride(featureId, false);
    } else {
      options.store.devOverrides.setOverride(featureId, void 0);
    }
  };
  const handleDocKeydown = (event) => {
    if (event.key === "Escape" && popoverKey) {
      closePopover();
    }
  };
  const handleDocPointerdown = (event) => {
    if (!popoverKey) {
      return;
    }
    const target = event.target;
    if (target instanceof Node && !popoverEl.contains(target)) {
      closePopover();
    }
  };
  doc.addEventListener("keydown", handleDocKeydown);
  doc.addEventListener("pointerdown", handleDocPointerdown);
  const unsubscribeStore = options.store.subscribe((nextSnapshot) => {
    if (destroyed) {
      return;
    }
    snapshot = nextSnapshot;
    renderGrid();
    renderPopover();
    renderDevDrawer();
  });
  function setActivePage(page) {
    activePage = page;
    setLastKeypadPage(page);
    root.dataset["page"] = page;
    closePopover();
    renderTabs();
    renderGrid();
    const copy = localeCopy();
    announceEl.textContent = `${copy.pages[page].spoken} ${copy.pageSelectedAnnouncement}`;
    options.onPageChange?.(page);
  }
  function setVisible(nextVisible) {
    visible = nextVisible;
    root.classList.toggle("is-collapsed", !visible);
    root.setAttribute("aria-hidden", String(!visible));
    if (!visible) {
      closePopover();
      activeHoldController.stop();
      clearLongPressTimer();
    }
  }
  function setLocale(nextLocale) {
    activeLocale = nextLocale;
    renderTabs();
    renderGrid();
    renderPopover();
  }
  function setHandedness(nextHandedness) {
    activeHandedness = nextHandedness;
    root.dataset["handedness"] = nextHandedness;
  }
  function setReducedMotion(nextReduced) {
    activeReducedMotion = nextReduced;
    root.dataset["reducedMotion"] = String(nextReduced);
  }
  function setHapticsEnabled(nextEnabled) {
    activeHapticsEnabled = nextEnabled;
  }
  renderTabs();
  renderGrid();
  renderToast();
  renderPopover();
  renderDevDrawer();
  return {
    getActivePage() {
      return activePage;
    },
    setActivePage,
    isVisible() {
      return visible;
    },
    setVisible,
    setLocale,
    setHandedness,
    setReducedMotion,
    setHapticsEnabled,
    destroy() {
      destroyed = true;
      activeHoldController.stop();
      clearLongPressTimer();
      clearToastTimer();
      unsubscribeStore();
      doc.removeEventListener("keydown", handleDocKeydown);
      doc.removeEventListener("pointerdown", handleDocPointerdown);
    }
  };
}

// src/editor/rowAnalysis.ts
var DEFAULT_EXPRESSION_MAX_CHARS = 2048;
function sanitizeLatexInput(raw, maxChars = DEFAULT_EXPRESSION_MAX_CHARS) {
  let cleaned = "";
  for (let i = 0; i < raw.length; i += 1) {
    const code = raw.charCodeAt(i);
    if (code >= 32 && code !== 127) {
      cleaned += raw[i] ?? "";
    }
  }
  const stripped = cleaned.replace(/<[^>]*>/g, "").replace(/javascript:/gi, "").trim();
  return stripped.length > maxChars ? stripped.slice(0, maxChars) : stripped;
}
function containsMathJsonError(node) {
  if (node === null) {
    return false;
  }
  if (typeof node === "string") {
    return node === "Error";
  }
  if (Array.isArray(node)) {
    const arr = node;
    if (arr[0] === "Error") {
      return true;
    }
    return arr.some((item) => containsMathJsonError(item));
  }
  if (typeof node === "object") {
    return Object.values(node).some((val) => containsMathJsonError(val));
  }
  return false;
}
var TRAILING_OPERATOR_RE = /(?:[+\-*/^_=<>]|\\cdot|\\div|\\le|\\ge|\\to)\s*$/;
function hasBalancedBraces(latex) {
  let depth = 0;
  for (let i = 0; i < latex.length; i += 1) {
    const ch = latex[i];
    if (ch === "\\" && i + 1 < latex.length) {
      i += 1;
      continue;
    }
    if (ch === "{") {
      depth += 1;
    } else if (ch === "}") {
      depth -= 1;
      if (depth < 0) {
        return false;
      }
    }
  }
  return depth === 0;
}
function isLatexIncomplete(latex) {
  const trimmed = latex.trim();
  if (!trimmed) {
    return true;
  }
  if (trimmed.includes("\\placeholder") || trimmed.includes("#?")) {
    return true;
  }
  if (TRAILING_OPERATOR_RE.test(trimmed)) {
    return true;
  }
  return !hasBalancedBraces(trimmed);
}
function analyzeEditorRow(index, latex, parser) {
  const trimmed = latex.trim();
  const incomplete = isLatexIncomplete(trimmed);
  if (!trimmed) {
    return {
      index,
      latex: "",
      mathjson: null,
      hasError: false,
      incomplete: true
    };
  }
  let mathjson = null;
  let parserThrew = false;
  try {
    mathjson = parser.parse(trimmed);
  } catch {
    parserThrew = true;
  }
  const hasError = parserThrew || mathjson === null || containsMathJsonError(mathjson);
  return {
    index,
    latex: trimmed,
    mathjson,
    hasError,
    incomplete
  };
}
function mapCommandNameToMathLive(name) {
  switch (name) {
    case "moveLeft":
      return "moveToPreviousChar";
    case "moveRight":
      return "moveToNextChar";
    case "deleteBackward":
      return "deleteBackward";
    case "nextPlaceholder":
      return "moveToNextPlaceholder";
    case "prevPlaceholder":
      return "moveToPreviousPlaceholder";
    case "undo":
      return "undo";
    case "redo":
      return "redo";
    case "clear":
    case "newRow":
      return name;
  }
}

// src/adapters/mathjsonAdapter.ts
function isMathJsonArray(value) {
  return Array.isArray(value);
}
function isMathJsonRecord(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function unwrapSequence(node) {
  if (!isMathJsonArray(node)) {
    return null;
  }
  const head = node[0];
  if (head === "Sequence") {
    return node.slice(1);
  }
  return null;
}
function adaptMathJson(node) {
  if (isMathJsonRecord(node)) {
    const out = {};
    for (const [key, value] of Object.entries(node)) {
      out[key] = adaptMathJson(value);
    }
    return out;
  }
  if (!isMathJsonArray(node)) {
    return node;
  }
  if (node.length === 0) {
    return [];
  }
  const head = node[0];
  if (head === void 0) {
    return [];
  }
  const args = node.slice(1);
  if (head === "Matrix" && args.length >= 1) {
    const body = args[0];
    if (body !== void 0) {
      return adaptMathJson(body);
    }
  }
  if (head === "Lb" && args.length === 1) {
    const arg = args[0];
    if (arg !== void 0) {
      return ["Log", adaptMathJson(arg), 2];
    }
  }
  if (head === "Delimiter" && args.length >= 1 && args[0] !== void 0) {
    const seq = unwrapSequence(args[0]);
    if (seq !== null) {
      return ["List", ...seq.map(adaptMathJson)];
    }
  }
  if (head === "Sequence") {
    return ["List", ...args.map(adaptMathJson)];
  }
  return [adaptMathJson(head), ...args.map(adaptMathJson)];
}
function adaptRowsToMathJson(rows) {
  const adapted = rows.filter((row) => row !== null).map(adaptMathJson);
  if (adapted.length === 0) {
    return null;
  }
  if (adapted.length === 1) {
    return adapted[0] ?? null;
  }
  return ["List", ...adapted];
}
function collectMathJsonHeads(node) {
  const seen = /* @__PURE__ */ new Set();
  const visit = (current) => {
    if (current === null) {
      return;
    }
    if (isMathJsonArray(current)) {
      const head = current[0];
      if (typeof head === "string") {
        seen.add(head);
      }
      for (let i = 1; i < current.length; i += 1) {
        const child = current[i];
        if (child !== void 0) {
          visit(child);
        }
      }
      return;
    }
    if (isMathJsonRecord(current)) {
      for (const val of Object.values(current)) {
        visit(val);
      }
    }
  };
  visit(node);
  return Array.from(seen);
}

// src/editor/multiRowEditor.ts
var DEFAULT_DEBOUNCE_MS = 75;
var DEFAULT_MAX_ROWS = 8;
var MultiRowWebEditor = class {
  parser;
  createRowAdapter;
  onContentChange;
  onActiveRowChange;
  onLimitReached;
  onRowRemoved;
  debounceMs;
  maxRows;
  expressionMaxChars;
  rows = [];
  activeRow = 0;
  debounceTimer = null;
  latestSnapshot = {
    rows: [],
    activeRow: 0
  };
  constructor(options) {
    this.parser = options.parser;
    this.createRowAdapter = options.createRowAdapter;
    this.onContentChange = options.onContentChange;
    this.onActiveRowChange = options.onActiveRowChange;
    this.onLimitReached = options.onLimitReached;
    this.onRowRemoved = options.onRowRemoved;
    this.debounceMs = options.debounceMs ?? DEFAULT_DEBOUNCE_MS;
    this.maxRows = options.maxRows ?? DEFAULT_MAX_ROWS;
    this.expressionMaxChars = options.expressionMaxChars ?? DEFAULT_EXPRESSION_MAX_CHARS;
    this.rows.push({
      adapter: this.spawnAdapter("", 0)
    });
  }
  configure(limits) {
    if (limits.maxRows !== void 0 && limits.maxRows >= 1) {
      this.maxRows = limits.maxRows;
    }
    if (limits.expressionMaxChars !== void 0 && limits.expressionMaxChars >= 64) {
      this.expressionMaxChars = limits.expressionMaxChars;
    }
  }
  getRowCount() {
    return this.rows.length;
  }
  getActiveRow() {
    return this.activeRow;
  }
  getMaxRows() {
    return this.maxRows;
  }
  getActiveElement() {
    return this.rows[this.activeRow]?.adapter.getElement?.() ?? null;
  }
  getRowLatex(index) {
    return this.rows[index]?.adapter.getLatex() ?? "";
  }
  hasAnyNonEmptyRow() {
    return this.rows.some((row) => row.adapter.getLatex().trim().length > 0);
  }
  computeContentSnapshot() {
    const snapshot = {
      rows: this.rows.map(
        (row, idx) => analyzeEditorRow(idx, row.adapter.getLatex(), this.parser)
      ),
      activeRow: this.activeRow
    };
    this.latestSnapshot = snapshot;
    return snapshot;
  }
  getLatestSnapshot() {
    return this.latestSnapshot;
  }
  flushContentNow() {
    this.clearDebounceTimer();
    const snapshot = this.computeContentSnapshot();
    this.onContentChange?.(snapshot);
    return snapshot;
  }
  focusRow(index) {
    if (index < 0 || index >= this.rows.length) {
      return false;
    }
    this.activeRow = index;
    const record = this.rows[index];
    if (!record) {
      return false;
    }
    record.adapter.focus();
    this.onActiveRowChange?.(index, record.adapter.getElement?.() ?? null);
    return true;
  }
  addRow(initialLatex = "") {
    if (this.rows.length >= this.maxRows) {
      this.onLimitReached?.(`Row limit reached (${String(this.maxRows)} max rows)`);
      return false;
    }
    const nextIndex = this.rows.length;
    const safeLatex = sanitizeLatexInput(initialLatex, this.expressionMaxChars);
    const adapter = this.spawnAdapter(safeLatex, nextIndex);
    this.rows.push({ adapter });
    this.activeRow = nextIndex;
    adapter.focus();
    this.onActiveRowChange?.(nextIndex, adapter.getElement?.() ?? null);
    this.scheduleContentEmit();
    return true;
  }
  removeRow(index) {
    if (index < 0 || index >= this.rows.length) {
      return false;
    }
    if (this.rows.length === 1) {
      this.rows[0]?.adapter.setLatex("");
      this.activeRow = 0;
      this.scheduleContentEmit();
      return true;
    }
    if (index === 0) {
      const second = this.rows[1];
      this.rows[0]?.adapter.setLatex(second?.adapter.getLatex() ?? "");
      this.rows.splice(1, 1);
      second?.adapter.destroy?.();
      this.onRowRemoved?.(1);
      this.activeRow = 0;
      this.rows[0]?.adapter.focus();
      this.onActiveRowChange?.(0, this.rows[0]?.adapter.getElement?.() ?? null);
      this.scheduleContentEmit();
      return true;
    }
    const [removed] = this.rows.splice(index, 1);
    removed?.adapter.destroy?.();
    this.onRowRemoved?.(index);
    this.activeRow = Math.max(0, Math.min(this.activeRow, this.rows.length - 1));
    const focused = this.rows[this.activeRow];
    focused?.adapter.focus();
    this.onActiveRowChange?.(this.activeRow, focused?.adapter.getElement?.() ?? null);
    this.scheduleContentEmit();
    return true;
  }
  deleteEmptyActiveSecondaryRow() {
    const active = this.rows[this.activeRow];
    if (!active || this.rows.length <= 1 || this.activeRow === 0) {
      return false;
    }
    if (active.adapter.getLatex().trim() !== "") {
      return false;
    }
    return this.removeRow(this.activeRow);
  }
  setSingleExpression(latex) {
    while (this.rows.length > 1) {
      const idx = this.rows.length - 1;
      const removed = this.rows.pop();
      removed?.adapter.destroy?.();
      this.onRowRemoved?.(idx);
    }
    this.activeRow = 0;
    const sanitized = sanitizeLatexInput(latex, this.expressionMaxChars);
    this.rows[0]?.adapter.setLatex(sanitized);
    this.onActiveRowChange?.(0, this.rows[0]?.adapter.getElement?.() ?? null);
    this.flushContentNow();
  }
  insertTemplate(latex) {
    const current = this.rows[this.activeRow];
    if (!current) {
      return;
    }
    const sanitized = sanitizeLatexInput(latex, this.expressionMaxChars);
    current.adapter.insertLatex(sanitized);
    this.scheduleContentEmit();
  }
  executeCommand(name) {
    const current = this.rows[this.activeRow];
    if (!current) {
      return false;
    }
    if (name === "newRow") {
      return this.addRow();
    }
    if (name === "clear") {
      current.adapter.setLatex("");
      this.scheduleContentEmit();
      return true;
    }
    if (name === "deleteBackward" && this.deleteEmptyActiveSecondaryRow()) {
      return true;
    }
    current.adapter.executeMathLiveCommand(mapCommandNameToMathLive(name));
    this.scheduleContentEmit();
    return true;
  }
  dispatchKeypadAction(action) {
    switch (action.kind) {
      case "insertTemplate":
        this.insertTemplate(action.latex);
        return;
      case "command":
        this.executeCommand(action.name);
        return;
      case "composite":
        for (const step of action.steps) {
          this.dispatchKeypadAction(step);
        }
        return;
      case "navigatePage":
        return;
    }
  }
  buildSubmissionPayload() {
    const nonEmpty = this.rows.map((row) => row.adapter.getLatex().trim()).filter((latex2) => latex2.length > 0);
    if (nonEmpty.length === 0) {
      return { latex: "", math_json: null };
    }
    const parsedRows = nonEmpty.map((item) => this.parser.parse(item));
    const latex = nonEmpty.length === 1 ? nonEmpty[0] ?? "" : `\\begin{cases}${nonEmpty.join("\\\\")}\\end{cases}`;
    return {
      latex,
      math_json: adaptRowsToMathJson(parsedRows)
    };
  }
  notifyInput(rowIndex) {
    if (rowIndex >= 0 && rowIndex < this.rows.length) {
      this.activeRow = rowIndex;
    }
    this.scheduleContentEmit();
  }
  destroy() {
    this.clearDebounceTimer();
  }
  spawnAdapter(initialLatex, index) {
    let adapterRef = null;
    const findIndex = () => {
      if (!adapterRef) {
        return index;
      }
      const idx = this.rows.findIndex((r) => r.adapter === adapterRef);
      return idx >= 0 ? idx : index;
    };
    adapterRef = this.createRowAdapter(initialLatex, index, {
      onFocus: () => {
        const idx = findIndex();
        this.activeRow = idx;
        this.onActiveRowChange?.(idx, adapterRef?.getElement?.() ?? null);
      },
      onInput: () => {
        this.notifyInput(findIndex());
      },
      onRemove: () => {
        const idx = findIndex();
        if (idx > 0) {
          this.removeRow(idx);
        }
      }
    });
    return adapterRef;
  }
  scheduleContentEmit() {
    this.clearDebounceTimer();
    this.debounceTimer = setTimeout(() => {
      this.flushContentNow();
    }, this.debounceMs);
  }
  clearDebounceTimer() {
    if (this.debounceTimer !== null) {
      clearTimeout(this.debounceTimer);
      this.debounceTimer = null;
    }
  }
};
function createDomMultiRowEditor(options) {
  const doc = options.rowsContainer.ownerDocument;
  const rowWrappers = /* @__PURE__ */ new Map();
  const syncRowLabels = () => {
    const children = Array.from(options.rowsContainer.children);
    children.forEach((child, idx) => {
      child.setAttribute("data-row-index", String(idx));
      child.classList.toggle("is-active", idx === editor.getActiveRow());
      const removeBtn = child.querySelector(".editor-row-remove");
      if (removeBtn) {
        removeBtn.setAttribute("aria-label", `Remove equation row ${String(idx + 1)}`);
      }
    });
    if (options.addRowButton) {
      const atMax = editor.getRowCount() >= editor.getMaxRows();
      options.addRowButton.disabled = atMax;
      options.addRowButton.setAttribute("aria-disabled", String(atMax));
    }
  };
  const setStatus = (msg) => {
    if (options.statusElement) {
      options.statusElement.textContent = msg;
    }
  };
  const editor = new MultiRowWebEditor({
    parser: options.parser,
    ...options.maxRows !== void 0 ? { maxRows: options.maxRows } : {},
    ...options.expressionMaxChars !== void 0 ? { expressionMaxChars: options.expressionMaxChars } : {},
    onContentChange: (snapshot) => {
      options.onContentChange?.(snapshot);
    },
    onActiveRowChange: (index, element) => {
      syncRowLabels();
      options.onActiveRowChange?.(index, element);
    },
    onLimitReached: (message) => {
      setStatus(message);
    },
    onRowRemoved: () => {
      setStatus("");
      syncRowLabels();
    },
    createRowAdapter: (initialLatex, index, callbacks) => {
      if (index === 0) {
        const primary = options.primaryField;
        const wrap = primary.closest(".editor-row") ?? options.rowsContainer;
        rowWrappers.set(0, wrap);
        primary.addEventListener("focus", () => {
          options.hideVirtualKeyboard?.();
          callbacks.onFocus();
        });
        primary.addEventListener("input", () => {
          setStatus("");
          callbacks.onInput();
        });
        return {
          getLatex: () => primary.value,
          setLatex: (latex) => {
            primary.value = latex;
          },
          insertLatex: (latex) => {
            primary.insert(latex, {
              format: "latex",
              mode: "math",
              selectionMode: "placeholder",
              insertionMode: "replaceSelection",
              scrollIntoView: false
            });
          },
          executeMathLiveCommand: (command) => {
            primary.executeCommand(command);
          },
          focus: () => {
            primary.focus({ preventScroll: true });
          },
          getElement: () => primary
        };
      }
      const rowEl = doc.createElement("div");
      rowEl.className = "editor-row";
      rowEl.setAttribute("data-row-index", String(index));
      const field = doc.createElement("math-field");
      field.className = "primary-math-field secondary-math-field";
      field.mathVirtualKeyboardPolicy = "manual";
      field.smartFence = true;
      field.setAttribute("math-virtual-keyboard-policy", "manual");
      field.setAttribute("smart-fence", "");
      field.setAttribute("aria-label", `Equation row ${String(index + 1)}`);
      field.value = initialLatex;
      field.addEventListener("focus", () => {
        options.hideVirtualKeyboard?.();
        callbacks.onFocus();
      });
      field.addEventListener("input", () => {
        setStatus("");
        callbacks.onInput();
      });
      field.addEventListener("beforeinput", (ev) => {
        if (ev.inputType === "deleteContentBackward" && field.value.trim() === "") {
          ev.preventDefault();
          callbacks.onRemove();
        } else if (ev.inputType === "insertLineBreak" || ev.inputType === "insertParagraph") {
          ev.preventDefault();
          editor.addRow();
        }
      });
      const removeBtn = doc.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "editor-row-remove";
      removeBtn.setAttribute("aria-label", `Remove equation row ${String(index + 1)}`);
      removeBtn.textContent = "\xD7";
      removeBtn.addEventListener("click", () => {
        callbacks.onRemove();
      });
      rowEl.append(field, removeBtn);
      options.rowsContainer.append(rowEl);
      rowWrappers.set(index, rowEl);
      return {
        getLatex: () => field.value,
        setLatex: (latex) => {
          field.value = latex;
        },
        insertLatex: (latex) => {
          field.insert(latex, {
            format: "latex",
            mode: "math",
            selectionMode: "placeholder",
            insertionMode: "replaceSelection",
            scrollIntoView: false
          });
        },
        executeMathLiveCommand: (command) => {
          field.executeCommand(command);
        },
        focus: () => {
          field.focus({ preventScroll: true });
        },
        getElement: () => field,
        destroy: () => {
          rowEl.remove();
        }
      };
    }
  });
  if (options.addRowButton) {
    options.addRowButton.addEventListener("click", () => {
      setStatus("");
      editor.addRow();
      syncRowLabels();
    });
  }
  syncRowLabels();
  return editor;
}

// src/services/previewCache.ts
function buildPreviewCacheKey(rows, options = { angle_mode: "rad" }) {
  const normalizedOptions = {
    angle_mode: options.angle_mode ?? "rad",
    ...options.domain !== void 0 ? { domain: options.domain } : {},
    ...options.variable !== void 0 ? { variable: options.variable } : {}
  };
  return JSON.stringify({ rows, options: normalizedOptions });
}
var PreviewLruCache = class {
  maxEntries;
  entries = /* @__PURE__ */ new Map();
  constructor(maxEntries = 100) {
    this.maxEntries = Math.max(1, maxEntries);
  }
  get size() {
    return this.entries.size;
  }
  get(key) {
    const existing = this.entries.get(key);
    if (!existing) {
      return void 0;
    }
    this.entries.delete(key);
    this.entries.set(key, existing);
    return existing.value;
  }
  set(key, value, nowMs2 = Date.now()) {
    if (this.entries.has(key)) {
      this.entries.delete(key);
    } else if (this.entries.size >= this.maxEntries) {
      const oldestKey = this.entries.keys().next().value;
      if (oldestKey !== void 0) {
        this.entries.delete(oldestKey);
      }
    }
    this.entries.set(key, { value, cachedAtMs: nowMs2 });
  }
  clear() {
    this.entries.clear();
  }
};

// src/services/calcClient.ts
var CalcServiceError = class extends Error {
  code;
  detail;
  httpStatus;
  constructor(code, message, detail = null, httpStatus) {
    super(message);
    this.name = "CalcServiceError";
    this.code = code;
    this.detail = detail;
    this.httpStatus = httpStatus;
  }
};
var DEFAULT_SOLVE_OPTIONS = {
  angle_mode: "rad"
};
var KNOWN_STATUS_SET = new Set(SOLVER_STATUSES);
function isKnownSolverStatus(status) {
  return KNOWN_STATUS_SET.has(status);
}
function isRecord(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function mapErrorCode(rawCode, httpStatus) {
  switch (rawCode) {
    case "invalid_input":
      return "invalid_input";
    case "limit_exceeded":
      return "limit_exceeded";
    case "timeout":
      return "timeout";
    default:
      if (httpStatus === 413) {
        return "limit_exceeded";
      }
      if (httpStatus === 408 || httpStatus === 504) {
        return "timeout";
      }
      if (httpStatus === 400 || httpStatus === 422) {
        return "invalid_input";
      }
      return "http_error";
  }
}
function buildProblemRequest(rows, options = {}) {
  return {
    rows,
    options: {
      angle_mode: "rad",
      ...options.domain !== void 0 ? { domain: options.domain } : {},
      ...options.variable !== void 0 ? { variable: options.variable } : {}
    }
  };
}
function normalizePreviewResponse(raw) {
  if (!isRecord(raw)) {
    throw new CalcServiceError("invalid_response", "Preview response must be an object");
  }
  const inner = isRecord(raw["payload"]) ? raw["payload"] : raw;
  const rawStatusValue = inner["status"];
  if (typeof rawStatusValue !== "string") {
    throw new CalcServiceError("invalid_response", "Preview payload missing status string");
  }
  const knownStatus = isKnownSolverStatus(rawStatusValue);
  const status = knownStatus ? rawStatusValue : "unsolved";
  const schemaVersion = typeof inner["schema_version"] === "number" ? inner["schema_version"] : 1;
  const resultLatex = typeof inner["result_latex"] === "string" ? inner["result_latex"] : null;
  const alternativeLatex = typeof inner["alternative_latex"] === "string" ? inner["alternative_latex"] : null;
  const reason = typeof inner["reason"] === "string" ? inner["reason"] : null;
  const reasonCode = typeof inner["reason_code"] === "string" ? inner["reason_code"] : null;
  return {
    origin: "engine",
    knownStatus,
    rawStatus: rawStatusValue,
    payload: {
      schema_version: schemaVersion,
      status,
      result_latex: resultLatex,
      alternative_latex: alternativeLatex,
      reason: knownStatus ? reason : reason ?? `Unsupported solver status: ${rawStatusValue}`,
      reason_code: reasonCode
    }
  };
}
function normalizeSolveResponse(raw) {
  if (!isRecord(raw)) {
    throw new CalcServiceError("invalid_response", "Solve response must be an object");
  }
  const rawOrigin = raw["origin"] === "llm" ? "llm" : "engine";
  const verified = raw["verified"] === true;
  const inner = isRecord(raw["payload"]) ? raw["payload"] : raw;
  const rawStatusValue = inner["status"];
  if (typeof rawStatusValue !== "string") {
    throw new CalcServiceError("invalid_response", "Solve payload missing status string");
  }
  const knownStatus = isKnownSolverStatus(rawStatusValue);
  const status = knownStatus ? rawStatusValue : "unsolved";
  const schemaVersion = typeof inner["schema_version"] === "number" ? inner["schema_version"] : 1;
  const source = typeof inner["source"] === "string" ? inner["source"] : "";
  const formattedAscii = typeof inner["formatted_ascii"] === "string" ? inner["formatted_ascii"] : "";
  const resultLatex = typeof inner["result_latex"] === "string" ? inner["result_latex"] : null;
  const reason = typeof inner["reason"] === "string" ? inner["reason"] : null;
  const reasonCode = typeof inner["reason_code"] === "string" ? inner["reason_code"] : null;
  const completenessRaw = inner["explanation_completeness"];
  const explanationCompleteness = completenessRaw === "complete" || completenessRaw === "partial" || completenessRaw === "answer_only" || completenessRaw === "not_requested" ? completenessRaw : "not_requested";
  const rawSteps = Array.isArray(inner["steps"]) ? inner["steps"] : [];
  const rawScenes = Array.isArray(inner["scenes"]) ? inner["scenes"] : [];
  const rawMatrix = isRecord(inner["matrix_data"]) ? inner["matrix_data"] : null;
  return {
    origin: rawOrigin,
    verified,
    knownStatus,
    rawStatus: rawStatusValue,
    payload: {
      schema_version: schemaVersion,
      status,
      source,
      formatted_ascii: formattedAscii,
      result_latex: resultLatex,
      reason: knownStatus ? reason : reason ?? `Unsupported solver status: ${rawStatusValue}`,
      reason_code: reasonCode,
      explanation_completeness: explanationCompleteness,
      steps: rawSteps,
      matrix_data: rawMatrix,
      scenes: rawScenes
    }
  };
}
var CalcClient = class {
  baseUrl;
  fetchImpl;
  previewTimeoutMs;
  solveTimeoutMs;
  constructor(config = {}) {
    this.baseUrl = (config.baseUrl ?? "").replace(/\/+$/, "");
    this.fetchImpl = config.fetchImpl ?? fetch;
    this.previewTimeoutMs = config.previewTimeoutMs ?? 4e3;
    this.solveTimeoutMs = config.solveTimeoutMs ?? 12e3;
  }
  async capabilities(signal) {
    const raw = await this.requestJson(
      `${this.baseUrl}/v1/capabilities`,
      { method: "GET" },
      this.previewTimeoutMs,
      signal
    );
    if (!isRecord(raw) || !isRecord(raw["features"]) || !isRecord(raw["limits"])) {
      throw new CalcServiceError("invalid_response", "Invalid capabilities response");
    }
    return raw;
  }
  async preview(request, signal) {
    const body = JSON.stringify(buildProblemRequest(request.rows, request.options));
    const raw = await this.requestJson(
      `${this.baseUrl}/v1/preview`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body
      },
      this.previewTimeoutMs,
      signal
    );
    return normalizePreviewResponse(raw);
  }
  async solve(request, signal) {
    const body = JSON.stringify(buildProblemRequest(request.rows, request.options));
    const raw = await this.requestJson(
      `${this.baseUrl}/v1/solve`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body
      },
      this.solveTimeoutMs,
      signal
    );
    return normalizeSolveResponse(raw);
  }
  async requestJson(url, init, timeoutMs, externalSignal) {
    if (externalSignal?.aborted) {
      throw new CalcServiceError("aborted", "Request aborted");
    }
    const controller = new AbortController();
    const timerState = { timedOut: false };
    const onExternalAbort = () => {
      controller.abort();
    };
    externalSignal?.addEventListener("abort", onExternalAbort, { once: true });
    const timeoutHandle = setTimeout(() => {
      timerState.timedOut = true;
      controller.abort();
    }, timeoutMs);
    try {
      const response = await this.fetchImpl(url, { ...init, signal: controller.signal });
      const text = await response.text();
      let decoded = null;
      if (text) {
        try {
          decoded = JSON.parse(text);
        } catch {
          throw new CalcServiceError(
            "invalid_response",
            "Server returned non-JSON payload",
            null,
            response.status
          );
        }
      }
      if (isRecord(decoded) && decoded["ok"] === false && isRecord(decoded["error"])) {
        const errObj = decoded["error"];
        const rawCode = typeof errObj["code"] === "string" ? errObj["code"] : "http_error";
        const msg = typeof errObj["message"] === "string" ? errObj["message"] : "Request failed";
        const detail = typeof errObj["detail"] === "string" ? errObj["detail"] : null;
        throw new CalcServiceError(mapErrorCode(rawCode, response.status), msg, detail, response.status);
      }
      if (!response.ok) {
        throw new CalcServiceError(
          mapErrorCode("http_error", response.status),
          `HTTP ${String(response.status)} from calc proxy`,
          null,
          response.status
        );
      }
      return decoded;
    } catch (error) {
      if (error instanceof CalcServiceError) {
        throw error;
      }
      if (timerState.timedOut) {
        throw new CalcServiceError("timeout", "Request timed out");
      }
      if (externalSignal?.aborted || error instanceof Error && error.name === "AbortError") {
        throw new CalcServiceError("aborted", "Request cancelled");
      }
      const msg = error instanceof Error ? error.message : "Network request failed";
      throw new CalcServiceError("offline", msg);
    } finally {
      clearTimeout(timeoutHandle);
      externalSignal?.removeEventListener("abort", onExternalAbort);
    }
  }
};

// src/perf/softLimits.ts
function measureAstStats(node) {
  if (node === null || typeof node !== "object") {
    return { nodes: 1, depth: 1 };
  }
  if (Array.isArray(node)) {
    const arr = node;
    let totalNodes2 = 1;
    let maxChildDepth2 = 0;
    for (const child of arr) {
      const childStats = measureAstStats(child);
      totalNodes2 += childStats.nodes;
      if (childStats.depth > maxChildDepth2) {
        maxChildDepth2 = childStats.depth;
      }
    }
    return { nodes: totalNodes2, depth: 1 + maxChildDepth2 };
  }
  const obj = node;
  let totalNodes = 1;
  let maxChildDepth = 0;
  for (const val of Object.values(obj)) {
    const valStats = measureAstStats(val);
    totalNodes += valStats.nodes;
    if (valStats.depth > maxChildDepth) {
      maxChildDepth = valStats.depth;
    }
  }
  return { nodes: totalNodes, depth: 1 + maxChildDepth };
}
function utf8ByteLength(text) {
  if (typeof TextEncoder !== "undefined") {
    return new TextEncoder().encode(text).length;
  }
  return text.length * 2;
}
function checkSoftLimits(latexRows, mathjsonRows, limits) {
  if (!limits) {
    return { ok: true, reason: null };
  }
  if (mathjsonRows.length > limits.max_rows || latexRows.length > limits.max_rows) {
    return {
      ok: false,
      reason: `Too many expression rows (maximum ${String(limits.max_rows)}).`
    };
  }
  const totalChars = latexRows.reduce((acc, row) => acc + row.length, 0);
  if (totalChars > limits.expression_characters) {
    return {
      ok: false,
      reason: `Expression exceeds soft character limit (${String(limits.expression_characters)}).`
    };
  }
  let totalAstNodes = 0;
  let maxAstDepth = 0;
  for (const node of mathjsonRows) {
    const stats = measureAstStats(node);
    totalAstNodes += stats.nodes;
    if (stats.depth > maxAstDepth) {
      maxAstDepth = stats.depth;
    }
  }
  if (totalAstNodes > limits.ast_nodes) {
    return {
      ok: false,
      reason: `Expression structure is too complex (${String(totalAstNodes)}/${String(limits.ast_nodes)} AST nodes).`
    };
  }
  if (maxAstDepth > limits.ast_depth) {
    return {
      ok: false,
      reason: `Expression nesting is too deep (depth ${String(maxAstDepth)}/${String(limits.ast_depth)}).`
    };
  }
  const requestBytes = utf8ByteLength(JSON.stringify({ rows: mathjsonRows }));
  if (requestBytes > limits.request_bytes) {
    return {
      ok: false,
      reason: `Request size (${String(requestBytes)} B) exceeds limit (${String(limits.request_bytes)} B).`
    };
  }
  return { ok: true, reason: null };
}

// src/preview/previewStateMachine.ts
var DEFAULT_DEBOUNCE_MS2 = 250;
var DEFAULT_SPINNER_DELAY_MS = 150;
function canStatusShowSolution(status, preview, solve) {
  if (solve && solve.steps.length > 0) {
    return true;
  }
  if (!preview) {
    return false;
  }
  if (status === "result") {
    return preview.status === "exact" || preview.status === "numeric" || preview.status === "divergent" || preview.status === "undefined" || preview.status === "singular";
  }
  return false;
}
function makeInitialState() {
  return {
    status: "idle",
    showSpinner: false,
    rows: [],
    preview: null,
    solve: null,
    origin: "engine",
    verified: false,
    displayVariant: "exact",
    message: null,
    canShowSolution: false,
    canRetry: false,
    seq: 0
  };
}
var PreviewController = class {
  client;
  cache;
  debounceMs;
  spinnerDelayMs;
  onStateChange;
  perfMonitor;
  limits;
  backgrounded = false;
  state = makeInitialState();
  seq = 0;
  offline = false;
  debounceTimer = null;
  spinnerTimer = null;
  inFlightController = null;
  lastAdaptedRows = [];
  lastOptions = { angle_mode: "rad" };
  constructor(options) {
    this.client = options.client;
    this.cache = options.cache ?? new PreviewLruCache(100);
    this.debounceMs = options.debounceMs ?? DEFAULT_DEBOUNCE_MS2;
    this.spinnerDelayMs = options.spinnerDelayMs ?? DEFAULT_SPINNER_DELAY_MS;
    this.limits = options.limits;
    this.perfMonitor = options.perfMonitor;
    this.onStateChange = options.onStateChange;
  }
  getState() {
    return this.state;
  }
  setLimits(limits) {
    this.limits = limits;
  }
  setAppBackgrounded(nextBackgrounded) {
    this.backgrounded = nextBackgrounded;
    if (nextBackgrounded) {
      this.seq += 1;
      this.cancelTimersAndInFlight();
      if (this.state.status === "loading" || this.state.status === "typing") {
        this.emitState({
          ...this.state,
          status: this.lastAdaptedRows.length > 0 ? "idle" : this.state.status,
          showSpinner: false
        });
      }
    }
  }
  setOffline(nextOffline) {
    this.offline = nextOffline;
    if (nextOffline) {
      this.cancelTimersAndInFlight();
      this.emitState({
        ...this.state,
        status: "offline",
        showSpinner: false,
        message: "Offline: live preview paused.",
        canRetry: this.lastAdaptedRows.length > 0
      });
    } else if (this.lastAdaptedRows.length > 0) {
      this.retry();
    } else {
      this.emitState({
        ...makeInitialState(),
        seq: this.seq
      });
    }
  }
  toggleDisplayVariant() {
    const preview = this.state.preview;
    if (!preview?.alternative_latex) {
      return;
    }
    this.emitState({
      ...this.state,
      displayVariant: this.state.displayVariant === "exact" ? "alternative" : "exact"
    });
  }
  handleEditorSnapshot(snapshot, options = { angle_mode: "rad" }) {
    this.seq += 1;
    const currentSeq = this.seq;
    this.cancelTimersAndInFlight();
    const nonEmptyRows = snapshot.rows.filter((r) => r.latex.trim().length > 0);
    if (nonEmptyRows.length === 0) {
      this.lastAdaptedRows = [];
      this.emitState({
        ...makeInitialState(),
        seq: currentSeq
      });
      return;
    }
    const hasIncomplete = nonEmptyRows.some(
      (r) => r.incomplete || r.hasError || r.mathjson === null
    );
    if (hasIncomplete) {
      this.lastAdaptedRows = [];
      this.emitState({
        ...makeInitialState(),
        seq: currentSeq
      });
      return;
    }
    const adaptedRows = nonEmptyRows.map((r) => adaptMathJson(r.mathjson));
    this.lastAdaptedRows = adaptedRows;
    this.lastOptions = {
      angle_mode: "rad",
      ...options.domain !== void 0 ? { domain: options.domain } : {},
      ...options.variable !== void 0 ? { variable: options.variable } : {}
    };
    const softCheck = checkSoftLimits(
      nonEmptyRows.map((r) => r.latex),
      adaptedRows,
      this.limits
    );
    if (!softCheck.ok) {
      this.emitState({
        status: "limit_exceeded",
        showSpinner: false,
        rows: adaptedRows,
        preview: null,
        solve: null,
        origin: "engine",
        verified: false,
        displayVariant: "exact",
        message: softCheck.reason ?? "Expression exceeds solver limits.",
        canShowSolution: false,
        canRetry: false,
        seq: currentSeq
      });
      return;
    }
    if (this.offline) {
      this.emitState({
        ...this.state,
        status: "offline",
        showSpinner: false,
        rows: adaptedRows,
        message: "Offline: live preview paused.",
        canRetry: true,
        seq: currentSeq
      });
      return;
    }
    if (this.backgrounded) {
      return;
    }
    const cacheKey = buildPreviewCacheKey(adaptedRows, this.lastOptions);
    const cached = this.cache.get(cacheKey);
    if (cached) {
      this.perfMonitor?.record("preview_cache_hit", 0, 50);
      this.applyPreviewResult(cached, adaptedRows, currentSeq);
      return;
    }
    this.emitState({
      ...this.state,
      status: "typing",
      showSpinner: false,
      rows: adaptedRows,
      canRetry: false,
      seq: currentSeq
    });
    this.debounceTimer = setTimeout(() => {
      void this.executePreview(adaptedRows, this.lastOptions, cacheKey, currentSeq);
    }, this.debounceMs);
  }
  retry() {
    if (this.lastAdaptedRows.length === 0) {
      return;
    }
    this.seq += 1;
    const currentSeq = this.seq;
    this.cancelTimersAndInFlight();
    if (this.offline) {
      this.emitState({
        ...this.state,
        status: "offline",
        showSpinner: false,
        message: "Offline: live preview paused.",
        canRetry: true,
        seq: currentSeq
      });
      return;
    }
    const cacheKey = buildPreviewCacheKey(this.lastAdaptedRows, this.lastOptions);
    void this.executePreview(this.lastAdaptedRows, this.lastOptions, cacheKey, currentSeq);
  }
  destroy() {
    this.seq += 1;
    this.cancelTimersAndInFlight();
  }
  async executePreview(rows, options, cacheKey, requestSeq) {
    const controller = new AbortController();
    this.inFlightController = controller;
    this.scheduleSpinner(requestSeq);
    try {
      const normalized = await this.client.preview({ rows, options }, controller.signal);
      if (requestSeq !== this.seq) {
        return;
      }
      this.clearSpinnerTimer();
      this.cache.set(cacheKey, normalized);
      this.applyPreviewResult(normalized, rows, requestSeq);
    } catch (error) {
      if (requestSeq !== this.seq) {
        return;
      }
      this.clearSpinnerTimer();
      this.handleCalcError(error, rows, requestSeq);
    } finally {
      if (this.inFlightController === controller) {
        this.inFlightController = null;
      }
    }
  }
  applyPreviewResult(normalized, rows, requestSeq) {
    const uiStatus = !normalized.knownStatus ? "unknown_status" : normalized.payload.status === "unsolved" ? "unsolved" : "result";
    this.emitState({
      status: uiStatus,
      showSpinner: false,
      rows,
      preview: normalized.payload,
      solve: null,
      origin: "engine",
      verified: false,
      displayVariant: "exact",
      message: normalized.payload.reason,
      canShowSolution: canStatusShowSolution(uiStatus, normalized.payload, null),
      canRetry: false,
      seq: requestSeq
    });
  }
  handleCalcError(error, rows, requestSeq) {
    if (error instanceof CalcServiceError) {
      if (error.code === "aborted") {
        return;
      }
      const mappedStatus = error.code === "invalid_input" ? "invalid_input" : error.code === "limit_exceeded" ? "limit_exceeded" : error.code === "timeout" ? "timeout" : "offline";
      const friendlyMessage = mappedStatus === "limit_exceeded" ? "Expression is too large for the solver limit." : mappedStatus === "timeout" ? "Preview timed out. Click Retry to run again." : mappedStatus === "invalid_input" ? error.message : "Network unavailable. Saved history stays accessible.";
      this.emitState({
        status: mappedStatus,
        showSpinner: false,
        rows,
        preview: null,
        solve: null,
        origin: "engine",
        verified: false,
        displayVariant: "exact",
        message: friendlyMessage,
        canShowSolution: false,
        canRetry: mappedStatus === "timeout" || mappedStatus === "offline",
        seq: requestSeq
      });
      return;
    }
    if (error instanceof Error && error.name === "AbortError") {
      return;
    }
    this.emitState({
      status: "invalid_input",
      showSpinner: false,
      rows,
      preview: null,
      solve: null,
      origin: "engine",
      verified: false,
      displayVariant: "exact",
      message: error instanceof Error ? error.message : "Could not preview expression",
      canShowSolution: false,
      canRetry: false,
      seq: requestSeq
    });
  }
  scheduleSpinner(requestSeq) {
    this.clearSpinnerTimer();
    this.spinnerTimer = setTimeout(() => {
      if (requestSeq === this.seq) {
        this.emitState({
          ...this.state,
          status: "loading",
          showSpinner: true
        });
      }
    }, this.spinnerDelayMs);
  }
  cancelTimersAndInFlight() {
    if (this.debounceTimer !== null) {
      clearTimeout(this.debounceTimer);
      this.debounceTimer = null;
    }
    this.clearSpinnerTimer();
    if (this.inFlightController !== null) {
      this.inFlightController.abort();
      this.inFlightController = null;
    }
  }
  clearSpinnerTimer() {
    if (this.spinnerTimer !== null) {
      clearTimeout(this.spinnerTimer);
      this.spinnerTimer = null;
    }
  }
  emitState(next) {
    this.state = next;
    this.onStateChange?.(next);
  }
};
function rowsToLatex(rows) {
  const clean = rows.map((r) => r.trim()).filter((r) => r.length > 0);
  if (clean.length === 0) {
    return "";
  }
  if (clean.length === 1) {
    return clean[0] ?? "";
  }
  return `\\begin{cases}${clean.join("\\\\")}\\end{cases}`;
}

// src/steps/ruleCopy.ts
var FALLBACK_RULE_COPY = {
  title: "Next step",
  simpleExplanation: "Apply an algebraic or calculus transformation to simplify this step."
};
var RULE_COPY = {
  "Apply L'H\xF4pital's rule": {
    title: "Apply L'H\xF4pital's rule",
    simpleExplanation: "Differentiate the numerator and denominator separately for an indeterminate limit."
  },
  "Apply algebraic identities": {
    title: "Apply algebraic identities",
    simpleExplanation: "Use a standard algebraic identity to simplify or combine terms."
  },
  "Apply the Fundamental Theorem of Calculus": {
    title: "Apply the Fundamental Theorem of Calculus",
    simpleExplanation: "Find an antiderivative to prepare for evaluating the definite integral at the bounds."
  },
  "Apply the finite geometric-series identity": {
    title: "Apply the finite geometric-series identity",
    simpleExplanation: "Sum a geometric progression using its closed-form partial sum formula."
  },
  "Apply the product rule": {
    title: "Apply the product rule",
    simpleExplanation: "Differentiate each factor once and combine f'(x)g(x) + f(x)g'(x)."
  },
  "Apply the zero-product property": {
    title: "Apply the zero-product property",
    simpleExplanation: "Set each factor of a product equal to zero."
  },
  "Cancel the common coefficient": {
    title: "Cancel the common coefficient",
    simpleExplanation: "Divide out identical nonzero scalar factors on top and bottom."
  },
  "Cancel the common factors": {
    title: "Cancel the common factors",
    simpleExplanation: "Cancel matching numerator and denominator factors while noting excluded values."
  },
  "Cancel the opposite constants": {
    title: "Cancel the opposite constants",
    simpleExplanation: "Remove additive inverse constants that sum to zero."
  },
  "Cancel the telescoping terms": {
    title: "Cancel the telescoping terms",
    simpleExplanation: "Pair consecutive positive and negative terms that cancel out across the sum."
  },
  "Check direct substitution": {
    title: "Check direct substitution",
    simpleExplanation: "Substitute the limit point first to check whether the form is determinate or indeterminate."
  },
  "Choose integration by parts": {
    title: "Choose integration by parts",
    simpleExplanation: "Split the integrand into u and dv using the integration by parts formula."
  },
  "Combine the variable terms": {
    title: "Combine the variable terms",
    simpleExplanation: "Add coefficients of like variable terms together."
  },
  "Compare the leading powers": {
    title: "Compare the leading powers",
    simpleExplanation: "Inspect the dominant highest-power terms as the variable grows without bound."
  },
  "Conclude the expression is undefined": {
    title: "Conclude the expression is undefined",
    simpleExplanation: "Note a zero denominator or domain violation that makes the expression undefined."
  },
  "Decompose the summand into partial fractions": {
    title: "Decompose the summand into partial fractions",
    simpleExplanation: "Split a rational summand into simpler fractions to expose telescoping cancellations."
  },
  "Divide both sides by the coefficient": {
    title: "Divide both sides by the coefficient",
    simpleExplanation: "Divide both sides by the nonzero coefficient multiplying the variable."
  },
  "Eliminate x": {
    title: "Eliminate x",
    simpleExplanation: "Combine the equations to eliminate the variable x."
  },
  "Eliminate y": {
    title: "Eliminate y",
    simpleExplanation: "Combine the equations to eliminate the variable y."
  },
  "Evaluate the arithmetic": {
    title: "Evaluate the arithmetic",
    simpleExplanation: "Compute the numeric arithmetic step following order of operations."
  },
  "Evaluate the bounds": {
    title: "Evaluate the bounds",
    simpleExplanation: "Substitute the upper and lower integration limits and subtract."
  },
  "Evaluate the limit": {
    title: "Evaluate the limit",
    simpleExplanation: "Compute the final limiting value once indeterminate forms are resolved."
  },
  "Evaluate the remaining integral": {
    title: "Evaluate the remaining integral",
    simpleExplanation: "Integrate the remaining term produced after applying an integration rule."
  },
  "Evaluate the simpler remaining integral": {
    title: "Evaluate the simpler remaining integral",
    simpleExplanation: "Compute the remaining elementary integral after simplification."
  },
  "Expand and combine like terms": {
    title: "Expand and combine like terms",
    simpleExplanation: "Multiply out grouped factors and collect like powers."
  },
  "Factor the quadratic": {
    title: "Factor the quadratic",
    simpleExplanation: "Rewrite the quadratic expression as a product of linear factors."
  },
  "Find the boundary points": {
    title: "Find the boundary points",
    simpleExplanation: "Locate zeros and undefined points that partition the domain into sign intervals."
  },
  "Finish the arithmetic": {
    title: "Finish the arithmetic",
    simpleExplanation: "Simplify the remaining numeric operations."
  },
  "Group like terms": {
    title: "Group like terms",
    simpleExplanation: "Collect terms with matching variable powers together."
  },
  "Move every term to one side": {
    title: "Move every term to one side",
    simpleExplanation: "Subtract terms to bring the equation or inequality into standard zero-comparison form."
  },
  "Multiply both sides by the denominator": {
    title: "Multiply both sides by the denominator",
    simpleExplanation: "Clear fractions by multiplying each side by the nonzero denominator."
  },
  "Rewrite the improper integral as a limit": {
    title: "Rewrite the improper integral as a limit",
    simpleExplanation: "Replace infinite or singular bounds with a parameter approaching a limit."
  },
  "Simplify both sides": {
    title: "Simplify both sides",
    simpleExplanation: "Reduce both sides of the relation cleanly."
  },
  "Simplify the arithmetic": {
    title: "Simplify the arithmetic",
    simpleExplanation: "Combine constants and reduce numeric fractions."
  },
  "Simplify the denominator": {
    title: "Simplify the denominator",
    simpleExplanation: "Reduce the denominator expression before proceeding."
  },
  "Simplify the derivative": {
    title: "Simplify the derivative",
    simpleExplanation: "Combine and tidy the differentiated expression."
  },
  "Simplify the quotients": {
    title: "Simplify the quotients",
    simpleExplanation: "Reduce rational quotients to lowest terms."
  },
  "Solve each factor": {
    title: "Solve each factor",
    simpleExplanation: "Solve the resulting simpler equations individually."
  },
  "Solve for x": {
    title: "Solve for x",
    simpleExplanation: "Isolate x to determine its exact value."
  },
  "Solve for y": {
    title: "Solve for y",
    simpleExplanation: "Isolate y to determine its exact value."
  },
  "Substitute back to find x": {
    title: "Substitute back to find x",
    simpleExplanation: "Plug the solved variable back into an earlier equation to determine x."
  },
  "Substitute back to find y": {
    title: "Substitute back to find y",
    simpleExplanation: "Plug the solved variable back into an earlier equation to determine y."
  },
  "Substitute into the transformed limit": {
    title: "Substitute into the transformed limit",
    simpleExplanation: "Evaluate the limit after applying the transformation."
  },
  "Subtract the constant from both sides": {
    title: "Subtract the constant from both sides",
    simpleExplanation: "Isolate variable terms by subtracting the same constant from each side."
  },
  "Subtract the variable term from both sides": {
    title: "Subtract the variable term from both sides",
    simpleExplanation: "Gather variable terms on one side by subtracting evenly from both sides."
  },
  "Test one point in each interval": {
    title: "Test one point in each interval",
    simpleExplanation: "Check the sign in each partitioned interval to determine where the inequality holds."
  },
  "Use a common denominator": {
    title: "Use a common denominator",
    simpleExplanation: "Rewrite fractions with a shared denominator so numerators can be combined."
  },
  "Use logarithmic differentiation": {
    title: "Use logarithmic differentiation",
    simpleExplanation: "Take the natural logarithm of both sides to differentiate variable exponents cleanly."
  },
  "Use the power rule": {
    title: "Use the power rule",
    simpleExplanation: "Bring down the exponent and decrement the power by 1."
  },
  "Use the sum of first integers identity": {
    title: "Use the sum of first integers identity",
    simpleExplanation: "Apply the closed form n(n + 1) / 2 for consecutive integers."
  },
  "Use the sum of squares identity": {
    title: "Use the sum of squares identity",
    simpleExplanation: "Apply n(n + 1)(2n + 1) / 6 to sum consecutive squares."
  }
};
function resolveRuleCopy(ruleId) {
  const entry = RULE_COPY[ruleId];
  return entry ?? FALLBACK_RULE_COPY;
}
function formatCompletenessNotice(completeness) {
  switch (completeness) {
    case "partial":
      return "Partial steps shown \u2014 some intermediate steps are summarized.";
    case "answer_only":
      return "Answer only \u2014 full step-by-step derivation is not available for this result.";
    default:
      return null;
  }
}
function formatStepsAsText(steps, resultAscii = null) {
  const lines = steps.map((step) => {
    const title = resolveRuleCopy(step.rule).title;
    return `${String(step.number)}. ${title}
   ${step.explanation}
   ${step.before_ascii} -> ${step.after_ascii}`;
  });
  if (resultAscii) {
    lines.push(`Answer: ${resultAscii}`);
  }
  return lines.join("\n\n");
}
function formatStepsAsLatex(steps, resultLatex = null) {
  const lines = steps.map((step) => {
    const title = resolveRuleCopy(step.rule).title;
    return `% ${String(step.number)}. ${title}: ${step.explanation}
${step.before_latex} \\implies ${step.after_latex}`;
  });
  if (resultLatex) {
    lines.push(`\\text{Answer: } ${resultLatex}`);
  }
  return lines.join("\n\n");
}

// src/steps/stepsController.ts
var StepsViewController = class {
  totalSteps = 0;
  mode = "all";
  visibleCount = 0;
  collapsed = /* @__PURE__ */ new Set();
  selectedMethod = null;
  loadSteps(steps, options = {}) {
    this.totalSteps = steps.length;
    this.mode = options.mode ?? this.mode;
    this.visibleCount = this.mode === "progressive" && this.totalSteps > 0 ? 1 : this.totalSteps;
    this.collapsed = /* @__PURE__ */ new Set();
    this.selectedMethod = options.method ?? null;
    return this.getState();
  }
  getState() {
    return {
      mode: this.mode,
      visibleCount: this.visibleCount,
      totalSteps: this.totalSteps,
      collapsedStepNumbers: new Set(this.collapsed),
      selectedMethod: this.selectedMethod
    };
  }
  setMode(nextMode) {
    this.mode = nextMode;
    if (nextMode === "all") {
      this.visibleCount = this.totalSteps;
    } else if (this.visibleCount === 0 && this.totalSteps > 0) {
      this.visibleCount = 1;
    }
    return this.getState();
  }
  nextStep() {
    if (this.mode !== "progressive") {
      this.mode = "progressive";
      this.visibleCount = Math.min(this.totalSteps, 1);
      return this.getState();
    }
    this.visibleCount = Math.min(this.totalSteps, this.visibleCount + 1);
    return this.getState();
  }
  showAll() {
    this.mode = "all";
    this.visibleCount = this.totalSteps;
    return this.getState();
  }
  toggleCollapsed(stepNumber) {
    if (this.collapsed.has(stepNumber)) {
      this.collapsed.delete(stepNumber);
    } else {
      this.collapsed.add(stepNumber);
    }
    return this.getState();
  }
  getVisibleSteps(steps) {
    if (this.mode === "all") {
      return steps;
    }
    return steps.slice(0, this.visibleCount);
  }
};

// src/history/historyStore.ts
var HISTORY_SCHEMA_VERSION = 2;
function migrateHistoryRecordV1ToV2(v1) {
  return {
    id: v1.id,
    latex: v1.latex ?? "",
    rows: v1.rows,
    options: v1.options ?? { angle_mode: "rad" },
    steps: v1.steps,
    result_latex: v1.result_latex ?? null,
    formatted_ascii: v1.formatted_ascii ?? "",
    status: v1.status ?? "exact",
    origin: v1.origin === "llm" ? "llm" : "engine",
    verified: Boolean(v1.verified),
    schema_version: v1.schema_version ?? 1,
    explanation_completeness: "complete",
    timestampMs: v1.timestampMs,
    pinned: Boolean(v1.pinned)
  };
}
function buildHistoryEntryFromSolve(params) {
  const ts = params.timestampMs ?? Date.now();
  return {
    id: params.id ?? `hist-${String(ts)}-${Math.random().toString(36).slice(2, 8)}`,
    latex: params.latex,
    rows: params.rows,
    options: params.options ?? { angle_mode: "rad" },
    steps: params.payload.steps,
    result_latex: params.payload.result_latex,
    formatted_ascii: params.payload.formatted_ascii,
    status: params.payload.status,
    origin: params.origin ?? "engine",
    verified: Boolean(params.verified),
    schema_version: params.payload.schema_version,
    explanation_completeness: params.payload.explanation_completeness,
    timestampMs: ts,
    pinned: Boolean(params.pinned)
  };
}
function sortAndFilterEntries(entries, query) {
  const needle = (query ?? "").trim().toLowerCase();
  const filtered = Array.from(entries).filter((item) => {
    if (!needle) {
      return true;
    }
    return item.latex.toLowerCase().includes(needle) || item.formatted_ascii.toLowerCase().includes(needle) || (item.result_latex ?? "").toLowerCase().includes(needle);
  });
  filtered.sort((a, b) => {
    if (a.pinned !== b.pinned) {
      return a.pinned ? -1 : 1;
    }
    return b.timestampMs - a.timestampMs;
  });
  return filtered;
}
var MemoryHistoryStore = class {
  records = /* @__PURE__ */ new Map();
  constructor(initialRecords = []) {
    for (const rec of initialRecords) {
      this.records.set(rec.id, rec);
    }
  }
  save(entry) {
    this.records.set(entry.id, entry);
    return Promise.resolve();
  }
  getById(id) {
    return Promise.resolve(this.records.get(id) ?? null);
  }
  list(query) {
    return Promise.resolve(sortAndFilterEntries(this.records.values(), query));
  }
  togglePin(id) {
    const existing = this.records.get(id);
    if (!existing) {
      return Promise.resolve(null);
    }
    const updated = { ...existing, pinned: !existing.pinned };
    this.records.set(id, updated);
    return Promise.resolve(updated);
  }
  remove(id) {
    return Promise.resolve(this.records.delete(id));
  }
  clear() {
    this.records.clear();
    return Promise.resolve();
  }
};
var IndexedDbHistoryStore = class {
  dbName;
  storeName = "history_entries";
  dbPromise = null;
  constructor(dbName = "stepsolver-history") {
    this.dbName = dbName;
  }
  async save(entry) {
    const db = await this.openDb();
    await new Promise((resolve, reject) => {
      const tx = db.transaction(this.storeName, "readwrite");
      tx.objectStore(this.storeName).put(entry);
      tx.oncomplete = () => {
        resolve();
      };
      tx.onerror = () => {
        reject(tx.error instanceof Error ? tx.error : new Error("IndexedDB write failed"));
      };
    });
  }
  async getById(id) {
    const db = await this.openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(this.storeName, "readonly");
      const req = tx.objectStore(this.storeName).get(id);
      req.onsuccess = () => {
        resolve(req.result ?? null);
      };
      req.onerror = () => {
        reject(req.error instanceof Error ? req.error : new Error("IndexedDB read failed"));
      };
    });
  }
  async list(query) {
    const db = await this.openDb();
    const all = await new Promise((resolve, reject) => {
      const tx = db.transaction(this.storeName, "readonly");
      const req = tx.objectStore(this.storeName).getAll();
      req.onsuccess = () => {
        resolve(req.result ?? []);
      };
      req.onerror = () => {
        reject(req.error instanceof Error ? req.error : new Error("IndexedDB getAll failed"));
      };
    });
    return sortAndFilterEntries(all, query);
  }
  async togglePin(id) {
    const existing = await this.getById(id);
    if (!existing) {
      return null;
    }
    const updated = { ...existing, pinned: !existing.pinned };
    await this.save(updated);
    return updated;
  }
  async remove(id) {
    const existing = await this.getById(id);
    if (!existing) {
      return false;
    }
    const db = await this.openDb();
    await new Promise((resolve, reject) => {
      const tx = db.transaction(this.storeName, "readwrite");
      tx.objectStore(this.storeName).delete(id);
      tx.oncomplete = () => {
        resolve();
      };
      tx.onerror = () => {
        reject(tx.error instanceof Error ? tx.error : new Error("IndexedDB delete failed"));
      };
    });
    return true;
  }
  async clear() {
    const db = await this.openDb();
    await new Promise((resolve, reject) => {
      const tx = db.transaction(this.storeName, "readwrite");
      tx.objectStore(this.storeName).clear();
      tx.oncomplete = () => {
        resolve();
      };
      tx.onerror = () => {
        reject(tx.error instanceof Error ? tx.error : new Error("IndexedDB clear failed"));
      };
    });
  }
  openDb() {
    this.dbPromise ??= new Promise((resolve, reject) => {
      const req = indexedDB.open(this.dbName, HISTORY_SCHEMA_VERSION);
      req.onupgradeneeded = (event) => {
        const db = req.result;
        const oldVersion = event.oldVersion;
        if (!db.objectStoreNames.contains(this.storeName)) {
          const store = db.createObjectStore(this.storeName, { keyPath: "id" });
          store.createIndex("by_timestamp", "timestampMs");
          store.createIndex("by_pinned_ts", ["pinned", "timestampMs"]);
        } else if (oldVersion < 2) {
          const tx = req.transaction;
          if (tx) {
            const store = tx.objectStore(this.storeName);
            if (!store.indexNames.contains("by_pinned_ts")) {
              store.createIndex("by_pinned_ts", ["pinned", "timestampMs"]);
            }
          }
        }
      };
      req.onsuccess = () => {
        resolve(req.result);
      };
      req.onerror = () => {
        reject(req.error instanceof Error ? req.error : new Error("Failed to open IndexedDB"));
      };
    });
    return this.dbPromise;
  }
};
function createWebHistoryStore() {
  if (typeof indexedDB !== "undefined") {
    return new IndexedDbHistoryStore();
  }
  return new MemoryHistoryStore();
}

// src/perf/perfMonitor.ts
var PERFORMANCE_BUDGETS = {
  keypressFeedbackMs: 50,
  pageSwitchMs: 100,
  keypressToEditorMs: 100,
  previewDebounceMs: 250,
  warmOpenMs: 500,
  stepList64RenderMs: 500,
  vendorJsMaxBytes: 22e5,
  bridgeRuntimeJsMaxBytes: 25e3,
  mobileBundleMaxBytes: 5e5
};
function nowMs() {
  if (typeof performance !== "undefined" && typeof performance.now === "function") {
    return performance.now();
  }
  return Date.now();
}
var PerfMonitor = class {
  marks = /* @__PURE__ */ new Map();
  entries = [];
  maxEntries;
  constructor(maxEntries = 200) {
    this.maxEntries = Math.max(10, maxEntries);
  }
  markStart(label) {
    this.marks.set(label, nowMs());
  }
  measureEnd(label, budgetMs) {
    const start = this.marks.get(label);
    const end = nowMs();
    this.marks.delete(label);
    const durationMs = start !== void 0 ? Math.max(0, end - start) : 0;
    return this.record(label, durationMs, budgetMs);
  }
  record(name, durationMs, budgetMs) {
    const withinBudget = budgetMs === void 0 || durationMs <= budgetMs;
    const entry = {
      name,
      durationMs,
      budgetMs,
      withinBudget,
      recordedAtMs: Date.now()
    };
    if (this.entries.length >= this.maxEntries) {
      this.entries.shift();
    }
    this.entries.push(entry);
    return entry;
  }
  getEntries() {
    return [...this.entries];
  }
  getViolations() {
    return this.entries.filter((e) => !e.withinBudget);
  }
  clear() {
    this.marks.clear();
    this.entries.length = 0;
  }
};

// src/perf/offlineQueue.ts
function isRetryableError(error) {
  if (!(error instanceof CalcServiceError)) {
    return false;
  }
  return error.code === "timeout" || error.code === "http_error" || error.code === "offline";
}
function waitAbortable(ms, signal) {
  if (signal?.aborted) {
    return Promise.reject(new CalcServiceError("aborted", "Retry cancelled"));
  }
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    const onAbort = () => {
      clearTimeout(timer);
      reject(new CalcServiceError("aborted", "Retry cancelled"));
    };
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}
async function withRetryBackoff(operation, options = {}) {
  const maxRetries = Math.max(0, options.maxRetries ?? 2);
  const baseDelayMs = Math.max(10, options.baseDelayMs ?? 200);
  const maxDelayMs = Math.max(baseDelayMs, options.maxDelayMs ?? 3e3);
  let attempt = 0;
  for (; ; ) {
    try {
      return await operation();
    } catch (error) {
      if (attempt >= maxRetries || !isRetryableError(error) || options.signal?.aborted) {
        throw error;
      }
      const backoff = Math.min(maxDelayMs, baseDelayMs * 2 ** attempt);
      attempt += 1;
      await waitAbortable(backoff, options.signal);
    }
  }
}
var OfflineSolveQueue = class {
  items = [];
  maxItems;
  constructor(maxItems = 25) {
    this.maxItems = Math.max(1, maxItems);
  }
  enqueue(params) {
    const now = params.nowMs ?? Date.now();
    const item = {
      id: params.id ?? `q-${String(now)}-${String(this.items.length)}`,
      latex: params.latex,
      rows: params.rows,
      options: params.options ?? { angle_mode: "rad" },
      queuedAtMs: now
    };
    if (this.items.length >= this.maxItems) {
      this.items.shift();
    }
    this.items.push(item);
    return item;
  }
  list() {
    return [...this.items];
  }
  get size() {
    return this.items.length;
  }
  remove(id) {
    const idx = this.items.findIndex((i) => i.id === id);
    if (idx < 0) {
      return false;
    }
    this.items.splice(idx, 1);
    return true;
  }
  clear() {
    this.items.length = 0;
  }
  async flush(solveFn) {
    const pending = [...this.items];
    const results = [];
    for (const item of pending) {
      try {
        const res = await solveFn({ rows: item.rows, options: item.options });
        this.remove(item.id);
        results.push({ id: item.id, ok: true, result: res });
      } catch (error) {
        results.push({
          id: item.id,
          ok: false,
          error: error instanceof Error ? error : new Error("Failed to replay queued solve")
        });
      }
    }
    return results;
  }
};

// src/a11y/spokenMath.ts
function readGroup(text, startIdx) {
  let idx = startIdx;
  while (idx < text.length && text[idx] === " ") idx += 1;
  if (idx >= text.length) return null;
  if (text[idx] !== "{") return { content: text[idx] ?? "", nextIndex: idx + 1 };
  let depth = 0;
  const start = idx + 1;
  for (let i = idx; i < text.length; i += 1) {
    if (text[i] === "{") depth += 1;
    else if (text[i] === "}" && --depth === 0) return { content: text.slice(start, i), nextIndex: i + 1 };
  }
  return { content: text.slice(start), nextIndex: text.length };
}
function replaceStructured(input, locale) {
  let out = "";
  let idx = 0;
  while (idx < input.length) {
    if (input.startsWith("\\frac", idx)) {
      const n = readGroup(input, idx + 5);
      const d = n ? readGroup(input, n.nextIndex) : null;
      if (n && d) {
        out += ` fraction ${latexToSpokenText(n.content, locale)} over ${latexToSpokenText(d.content, locale)} `;
        idx = d.nextIndex;
        continue;
      }
    }
    if (input.startsWith("\\sqrt", idx)) {
      let c = idx + 5;
      while (c < input.length && input[c] === " ") c += 1;
      if (input[c] === "[") {
        const end = input.indexOf("]", c + 1);
        if (end !== -1) {
          const r2 = readGroup(input, end + 1);
          if (r2) {
            out += ` ${latexToSpokenText(input.slice(c + 1, end), locale)} root of ${latexToSpokenText(r2.content, locale)} `;
            idx = r2.nextIndex;
            continue;
          }
        }
      }
      const r = readGroup(input, c);
      if (r) {
        out += ` square root of ${latexToSpokenText(r.content, locale)} `;
        idx = r.nextIndex;
        continue;
      }
    }
    const ch = input[idx] ?? "";
    if (ch === "^") {
      const exp = readGroup(input, idx + 1);
      if (exp) {
        const t = exp.content.trim();
        out += t === "2" ? " squared " : t === "3" ? " cubed " : ` to the power of ${latexToSpokenText(t, locale)} `;
        idx = exp.nextIndex;
        continue;
      }
    }
    if (ch === "_") {
      const sub = readGroup(input, idx + 1);
      if (sub) {
        out += ` subscript ${latexToSpokenText(sub.content, locale)} `;
        idx = sub.nextIndex;
        continue;
      }
    }
    out += ch;
    idx += 1;
  }
  return out;
}
var SPEECH_TOKENS = [
  [/\\int/g, " integral "],
  [/\\lim/g, " limit "],
  [/\\sum/g, " sum "],
  [/\\to/g, " approaches "],
  [/\\infty/g, " infinity "],
  [/\\arcsin/g, " arc sine "],
  [/\\arccos/g, " arc cosine "],
  [/\\arctan/g, " arc tangent "],
  [/\\sin/g, " sine "],
  [/\\cos/g, " cosine "],
  [/\\tan/g, " tangent "],
  [/\\ln/g, " natural log "],
  [/\\log/g, " log "],
  [/\\pi/g, " pi "],
  [/\\theta/g, " theta "],
  [/\\approx/g, " approximately equals "],
  [/\\pm/g, " plus or minus "],
  [/\\leq|\\le/g, " less than or equal to "],
  [/\\geq|\\ge/g, " greater than or equal to "],
  [/\\neq|\\ne/g, " does not equal "],
  [/\\times|\\cdot|\*/g, " times "],
  [/\\div/g, " divided by "],
  [/[=]/g, " equals "],
  [/[+]/g, " plus "],
  [/-/g, " minus "],
  [/\//g, " over "],
  [/\(/g, " open parenthesis "],
  [/\)/g, " close parenthesis "],
  [/[{}\\]/g, " "]
];
function latexToSpokenText(latex, locale = "en") {
  if (!latex || !latex.trim()) return "";
  let s = latex.trim().replace(/\\left|\\right/g, "").replace(/\\placeholder\{\}/g, " blank ").replace(/\\mathrm\{([^}]+)\}/g, "$1").replace(/\\text\{([^}]+)\}/g, " $1 ");
  s = replaceStructured(s, locale);
  for (const [pattern, repl] of SPEECH_TOKENS) s = s.replace(pattern, repl);
  return formatLocalizedNumberDisplay(s.replace(/\s+/g, " ").trim(), locale);
}
function getMathFieldSpokenText(field, fallbackLatex, locale = "en") {
  const nativeSpeech = field && typeof field.spoken === "string" ? field.spoken.trim() : "";
  return nativeSpeech.length > 0 && locale === "en" ? nativeSpeech : latexToSpokenText(fallbackLatex, locale);
}

// src/a11y/contrast.ts
function parseHexChannel(hex, offset) {
  const value = Number.parseInt(hex.slice(offset, offset + 2), 16);
  if (Number.isNaN(value)) throw new Error(`Invalid hex color: ${hex}`);
  return value / 255;
}
function linearizeChannel(srgb) {
  return srgb <= 0.03928 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
}
function relativeLuminance(hexColor) {
  const hex = hexColor.trim().replace(/^#/, "");
  if (hex.length !== 6) throw new Error(`Expected 6-digit hex color, received: ${hexColor}`);
  return 0.2126 * linearizeChannel(parseHexChannel(hex, 0)) + 0.7152 * linearizeChannel(parseHexChannel(hex, 2)) + 0.0722 * linearizeChannel(parseHexChannel(hex, 4));
}
function contrastRatio(hexA, hexB) {
  const l1 = relativeLuminance(hexA);
  const l2 = relativeLuminance(hexB);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}
function meetsWcagAA(foregroundHex, backgroundHex, isLargeText = false) {
  return contrastRatio(foregroundHex, backgroundHex) >= (isLargeText ? 3 : 4.5);
}

// src/a11y/preferences.ts
var HANDEDNESS_MODES = ["default", "left", "right"];
var DEFAULT_A11Y_PREFERENCES = {
  locale: "en",
  handedness: "default",
  reducedMotion: false,
  hapticsEnabled: false
};
var A11Y_KEY = "stepsolver-a11y-prefs-v1";
function normalizeHandedness(v) {
  return v === "left" || v === "right" ? v : "default";
}
function normalizeA11yPreferences(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return DEFAULT_A11Y_PREFERENCES;
  const r = raw;
  return {
    locale: normalizeLocale(typeof r["locale"] === "string" ? r["locale"] : "en"),
    handedness: normalizeHandedness(typeof r["handedness"] === "string" ? r["handedness"] : "default"),
    reducedMotion: r["reducedMotion"] === true,
    hapticsEnabled: r["hapticsEnabled"] === true
  };
}
function loadA11yPreferences() {
  try {
    if (typeof window === "undefined") return DEFAULT_A11Y_PREFERENCES;
    const raw = window.localStorage.getItem(A11Y_KEY);
    return raw ? normalizeA11yPreferences(JSON.parse(raw)) : DEFAULT_A11Y_PREFERENCES;
  } catch {
    return DEFAULT_A11Y_PREFERENCES;
  }
}
function saveA11yPreferences(prefs) {
  try {
    if (typeof window !== "undefined") window.localStorage.setItem(A11Y_KEY, JSON.stringify(prefs));
  } catch {
  }
}

// src/perf/crashReporter.ts
var CrashReporter = class {
  crumbs = [];
  reports = [];
  addBreadcrumb(msg) {
    if (this.crumbs.length >= 30) this.crumbs.shift();
    this.crumbs.push(msg);
  }
  captureError(err) {
    const message = err instanceof Error ? err.message : typeof err === "string" ? err : "Unknown error";
    const entry = { message, breadcrumbs: [...this.crumbs], recordedAtMs: Date.now() };
    this.reports.push(entry);
    return entry;
  }
  getReports() {
    return [...this.reports];
  }
  getBreadcrumbs() {
    return [...this.crumbs];
  }
};
export {
  CalcClient,
  CalcServiceError,
  CrashReporter,
  DEFAULT_A11Y_PREFERENCES,
  DEFAULT_EXPRESSION_MAX_CHARS,
  DEFAULT_SOFT_LIMITS,
  DEFAULT_SOLVE_OPTIONS,
  EXPLANATION_COMPLETENESS_VALUES,
  FALLBACK_RULE_COPY,
  FEATURE_IDS,
  HANDEDNESS_MODES,
  HISTORY_SCHEMA_VERSION,
  HOLD_ACCELERATE_AFTER_REPEATS,
  HOLD_FAST_INTERVAL_MS,
  HOLD_INITIAL_DELAY_MS,
  HOLD_SLOW_INTERVAL_MS,
  IndexedDbHistoryStore,
  KEYPAD_PAGES,
  KEYPAD_REGISTRY,
  KNOWN_SCHEMA_VERSION,
  MemoryCapabilitiesStorage,
  MemoryHistoryStore,
  MultiRowWebEditor,
  OfflineSolveQueue,
  PERFORMANCE_BUDGETS,
  PerfMonitor,
  PersistedCapabilitiesStorage,
  PreviewController,
  PreviewLruCache,
  RULE_COPY,
  SOLVER_STATUSES,
  STUB_ANNOUNCEMENT,
  SUPPORTED_LOCALES,
  StepsViewController,
  adaptMathJson,
  adaptRowsToMathJson,
  analyzeEditorRow,
  assertValidKeyRegistry,
  buildHistoryEntryFromSolve,
  buildPreviewCacheKey,
  buildProblemRequest,
  cacheStorageKey,
  canStatusShowSolution,
  checkSoftLimits,
  collectMathJsonHeads,
  containsMathJsonError,
  contrastRatio,
  createBrowserCapabilitiesStorage,
  createCapabilitiesStore,
  createDevOverrideController,
  createDomMultiRowEditor,
  createHoldRepeatController,
  createKeyGlyphElement,
  createWebHistoryStore,
  evaluateKeyState,
  flattenKeys,
  formatCompletenessNotice,
  formatKeyAccessibilityLabel,
  formatLocalizedNumberDisplay,
  formatStepsAsLatex,
  formatStepsAsText,
  getCapabilityLimits,
  getDecimalSeparator,
  getEffectiveFeatures,
  getKeySpeechLabel,
  getLastKeypadPage,
  getLocaleCopy,
  getLocalizedKeyDisplayText,
  getMathFieldSpokenText,
  getReferencedFeatureIds,
  handleKeyPress,
  isKeyEnabled,
  isKeypadPageId,
  isKnownSolverStatus,
  isLatexIncomplete,
  isRtlLocale,
  latexToSpokenText,
  loadA11yPreferences,
  mapCommandNameToMathLive,
  meetsWcagAA,
  migrateHistoryRecordV1ToV2,
  mountWebKeypad,
  normalizeA11yPreferences,
  normalizeHandedness,
  normalizeLocale,
  normalizePreviewResponse,
  normalizeSolveResponse,
  parseCapabilitiesResponse,
  relativeLuminance,
  resetKeypadSessionPage,
  resolveRuleCopy,
  rowsToLatex,
  sanitizeLatexInput,
  saveA11yPreferences,
  setLastKeypadPage,
  subscribeBrowserOnline,
  validateKeyRegistry,
  withRetryBackoff
};
