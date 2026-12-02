import type { ExplanationCompleteness, StepPayload } from "../types/generated/contracts";

export interface RuleCopyEntry {
  readonly title: string;
  readonly simpleExplanation: string;
}

export const FALLBACK_RULE_COPY: RuleCopyEntry = {
  title: "Next step",
  simpleExplanation: "Apply an algebraic or calculus transformation to simplify this step.",
};

export const RULE_COPY: Readonly<Record<string, RuleCopyEntry>> = {
  "Apply L'Hôpital's rule": {
    title: "Apply L'Hôpital's rule",
    simpleExplanation: "Differentiate the numerator and denominator separately for an indeterminate limit.",
  },
  "Apply algebraic identities": {
    title: "Apply algebraic identities",
    simpleExplanation: "Use a standard algebraic identity to simplify or combine terms.",
  },
  "Apply the Fundamental Theorem of Calculus": {
    title: "Apply the Fundamental Theorem of Calculus",
    simpleExplanation: "Find an antiderivative to prepare for evaluating the definite integral at the bounds.",
  },
  "Apply the finite geometric-series identity": {
    title: "Apply the finite geometric-series identity",
    simpleExplanation: "Sum a geometric progression using its closed-form partial sum formula.",
  },
  "Apply the product rule": {
    title: "Apply the product rule",
    simpleExplanation: "Differentiate each factor once and combine f'(x)g(x) + f(x)g'(x).",
  },
  "Apply the zero-product property": {
    title: "Apply the zero-product property",
    simpleExplanation: "Set each factor of a product equal to zero.",
  },
  "Cancel the common coefficient": {
    title: "Cancel the common coefficient",
    simpleExplanation: "Divide out identical nonzero scalar factors on top and bottom.",
  },
  "Cancel the common factors": {
    title: "Cancel the common factors",
    simpleExplanation: "Cancel matching numerator and denominator factors while noting excluded values.",
  },
  "Cancel the opposite constants": {
    title: "Cancel the opposite constants",
    simpleExplanation: "Remove additive inverse constants that sum to zero.",
  },
  "Cancel the telescoping terms": {
    title: "Cancel the telescoping terms",
    simpleExplanation: "Pair consecutive positive and negative terms that cancel out across the sum.",
  },
  "Check direct substitution": {
    title: "Check direct substitution",
    simpleExplanation: "Substitute the limit point first to check whether the form is determinate or indeterminate.",
  },
  "Choose integration by parts": {
    title: "Choose integration by parts",
    simpleExplanation: "Split the integrand into u and dv using the integration by parts formula.",
  },
  "Combine the variable terms": {
    title: "Combine the variable terms",
    simpleExplanation: "Add coefficients of like variable terms together.",
  },
  "Compare the leading powers": {
    title: "Compare the leading powers",
    simpleExplanation: "Inspect the dominant highest-power terms as the variable grows without bound.",
  },
  "Conclude the expression is undefined": {
    title: "Conclude the expression is undefined",
    simpleExplanation: "Note a zero denominator or domain violation that makes the expression undefined.",
  },
  "Decompose the summand into partial fractions": {
    title: "Decompose the summand into partial fractions",
    simpleExplanation: "Split a rational summand into simpler fractions to expose telescoping cancellations.",
  },
  "Divide both sides by the coefficient": {
    title: "Divide both sides by the coefficient",
    simpleExplanation: "Divide both sides by the nonzero coefficient multiplying the variable.",
  },
  "Eliminate x": {
    title: "Eliminate x",
    simpleExplanation: "Combine the equations to eliminate the variable x.",
  },
  "Eliminate y": {
    title: "Eliminate y",
    simpleExplanation: "Combine the equations to eliminate the variable y.",
  },
  "Evaluate the arithmetic": {
    title: "Evaluate the arithmetic",
    simpleExplanation: "Compute the numeric arithmetic step following order of operations.",
  },
  "Evaluate the bounds": {
    title: "Evaluate the bounds",
    simpleExplanation: "Substitute the upper and lower integration limits and subtract.",
  },
  "Evaluate the limit": {
    title: "Evaluate the limit",
    simpleExplanation: "Compute the final limiting value once indeterminate forms are resolved.",
  },
  "Evaluate the remaining integral": {
    title: "Evaluate the remaining integral",
    simpleExplanation: "Integrate the remaining term produced after applying an integration rule.",
  },
  "Evaluate the simpler remaining integral": {
    title: "Evaluate the simpler remaining integral",
    simpleExplanation: "Compute the remaining elementary integral after simplification.",
  },
  "Expand and combine like terms": {
    title: "Expand and combine like terms",
    simpleExplanation: "Multiply out grouped factors and collect like powers.",
  },
  "Factor the quadratic": {
    title: "Factor the quadratic",
    simpleExplanation: "Rewrite the quadratic expression as a product of linear factors.",
  },
  "Find the boundary points": {
    title: "Find the boundary points",
    simpleExplanation: "Locate zeros and undefined points that partition the domain into sign intervals.",
  },
  "Finish the arithmetic": {
    title: "Finish the arithmetic",
    simpleExplanation: "Simplify the remaining numeric operations.",
  },
  "Group like terms": {
    title: "Group like terms",
    simpleExplanation: "Collect terms with matching variable powers together.",
  },
  "Move every term to one side": {
    title: "Move every term to one side",
    simpleExplanation: "Subtract terms to bring the equation or inequality into standard zero-comparison form.",
  },
  "Multiply both sides by the denominator": {
    title: "Multiply both sides by the denominator",
    simpleExplanation: "Clear fractions by multiplying each side by the nonzero denominator.",
  },
  "Rewrite the improper integral as a limit": {
    title: "Rewrite the improper integral as a limit",
    simpleExplanation: "Replace infinite or singular bounds with a parameter approaching a limit.",
  },
  "Simplify both sides": {
    title: "Simplify both sides",
    simpleExplanation: "Reduce both sides of the relation cleanly.",
  },
  "Simplify the arithmetic": {
    title: "Simplify the arithmetic",
    simpleExplanation: "Combine constants and reduce numeric fractions.",
  },
  "Simplify the denominator": {
    title: "Simplify the denominator",
    simpleExplanation: "Reduce the denominator expression before proceeding.",
  },
  "Simplify the derivative": {
    title: "Simplify the derivative",
    simpleExplanation: "Combine and tidy the differentiated expression.",
  },
  "Simplify the quotients": {
    title: "Simplify the quotients",
    simpleExplanation: "Reduce rational quotients to lowest terms.",
  },
  "Solve each factor": {
    title: "Solve each factor",
    simpleExplanation: "Solve the resulting simpler equations individually.",
  },
  "Solve for x": {
    title: "Solve for x",
    simpleExplanation: "Isolate x to determine its exact value.",
  },
  "Solve for y": {
    title: "Solve for y",
    simpleExplanation: "Isolate y to determine its exact value.",
  },
  "Substitute back to find x": {
    title: "Substitute back to find x",
    simpleExplanation: "Plug the solved variable back into an earlier equation to determine x.",
  },
  "Substitute back to find y": {
    title: "Substitute back to find y",
    simpleExplanation: "Plug the solved variable back into an earlier equation to determine y.",
  },
  "Substitute into the transformed limit": {
    title: "Substitute into the transformed limit",
    simpleExplanation: "Evaluate the limit after applying the transformation.",
  },
  "Subtract the constant from both sides": {
    title: "Subtract the constant from both sides",
    simpleExplanation: "Isolate variable terms by subtracting the same constant from each side.",
  },
  "Subtract the variable term from both sides": {
    title: "Subtract the variable term from both sides",
    simpleExplanation: "Gather variable terms on one side by subtracting evenly from both sides.",
  },
  "Test one point in each interval": {
    title: "Test one point in each interval",
    simpleExplanation: "Check the sign in each partitioned interval to determine where the inequality holds.",
  },
  "Use a common denominator": {
    title: "Use a common denominator",
    simpleExplanation: "Rewrite fractions with a shared denominator so numerators can be combined.",
  },
  "Use logarithmic differentiation": {
    title: "Use logarithmic differentiation",
    simpleExplanation: "Take the natural logarithm of both sides to differentiate variable exponents cleanly.",
  },
  "Use the power rule": {
    title: "Use the power rule",
    simpleExplanation: "Bring down the exponent and decrement the power by 1.",
  },
  "Use the sum of first integers identity": {
    title: "Use the sum of first integers identity",
    simpleExplanation: "Apply the closed form n(n + 1) / 2 for consecutive integers.",
  },
  "Use the sum of squares identity": {
    title: "Use the sum of squares identity",
    simpleExplanation: "Apply n(n + 1)(2n + 1) / 6 to sum consecutive squares.",
  },
};

export function resolveRuleCopy(ruleId: string): RuleCopyEntry {
  const entry = RULE_COPY[ruleId];
  return entry ?? FALLBACK_RULE_COPY;
}

export function formatCompletenessNotice(
  completeness: ExplanationCompleteness | undefined,
): string | null {
  switch (completeness) {
    case "partial":
      return "Partial steps shown — some intermediate steps are summarized.";
    case "answer_only":
      return "Answer only — full step-by-step derivation is not available for this result.";
    default:
      return null;
  }
}

export function formatStepsAsText(
  steps: readonly StepPayload[],
  resultAscii: string | null = null,
): string {
  const lines = steps.map((step) => {
    const title = resolveRuleCopy(step.rule).title;
    return `${String(step.number)}. ${title}\n   ${step.explanation}\n   ${step.before_ascii} -> ${step.after_ascii}`;
  });
  if (resultAscii) {
    lines.push(`Answer: ${resultAscii}`);
  }
  return lines.join("\n\n");
}

export function formatStepsAsLatex(
  steps: readonly StepPayload[],
  resultLatex: string | null = null,
): string {
  const lines = steps.map((step) => {
    const title = resolveRuleCopy(step.rule).title;
    return `% ${String(step.number)}. ${title}: ${step.explanation}\n${step.before_latex} \\implies ${step.after_latex}`;
  });
  if (resultLatex) {
    lines.push(`\\text{Answer: } ${resultLatex}`);
  }
  return lines.join("\n\n");
}
