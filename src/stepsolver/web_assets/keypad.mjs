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
export {
  DEFAULT_SOFT_LIMITS,
  EXPLANATION_COMPLETENESS_VALUES,
  FEATURE_IDS,
  KEYPAD_PAGES,
  KEYPAD_REGISTRY,
  KNOWN_SCHEMA_VERSION,
  MemoryCapabilitiesStorage,
  PersistedCapabilitiesStorage,
  SOLVER_STATUSES,
  STUB_ANNOUNCEMENT,
  assertValidKeyRegistry,
  cacheStorageKey,
  createBrowserCapabilitiesStorage,
  createCapabilitiesStore,
  createDevOverrideController,
  evaluateKeyState,
  flattenKeys,
  getCapabilityLimits,
  getEffectiveFeatures,
  getReferencedFeatureIds,
  handleKeyPress,
  isKeyEnabled,
  parseCapabilitiesResponse,
  subscribeBrowserOnline,
  validateKeyRegistry
};
