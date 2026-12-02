import React, { useCallback, useEffect, useMemo, useState } from "react";
import { FlatList, Pressable, StyleSheet, Text, View } from "react-native";
import type { SupportedLocale } from "../a11y/locale";
import { latexToSpokenText } from "../a11y/spokenMath";
import {
  formatCompletenessNotice,
  formatStepsAsLatex,
  formatStepsAsText,
  resolveRuleCopy,
} from "../steps/ruleCopy";
import { StepsViewController, type StepsRevealMode } from "../steps/stepsController";
import { getKeypadTheme, SPACING, type ThemeMode } from "../theme/tokens";
import type { SolvePayload, StepPayload } from "../types/generated/contracts";

export interface SolutionStepsScreenProps {
  readonly solvePayload: SolvePayload;
  readonly themeMode?: ThemeMode;
  readonly locale?: SupportedLocale;
  readonly initialMode?: StepsRevealMode;
  readonly alternativeMethods?: readonly string[];
  readonly selectedMethod?: string | null;
  readonly onSelectMethod?: (method: string) => void;
  readonly onCopyText?: (text: string) => void;
  readonly onCopyLatex?: (latex: string) => void;
  readonly onShare?: (text: string) => void;
}

export const SolutionStepsScreen = React.memo(function SolutionStepsScreen({
  solvePayload,
  themeMode = "light",
  locale = "en",
  initialMode = "all",
  alternativeMethods = [],
  selectedMethod = null,
  onSelectMethod,
  onCopyText,
  onCopyLatex,
  onShare,
}: SolutionStepsScreenProps): React.ReactElement {
  const theme = useMemo(() => getKeypadTheme(themeMode), [themeMode]);
  const [controller] = useState(() => new StepsViewController());
  const [viewState, setViewState] = useState(() =>
    controller.loadSteps(solvePayload.steps, { mode: initialMode, method: selectedMethod }),
  );

  useEffect(() => {
    setViewState(controller.loadSteps(solvePayload.steps, { method: selectedMethod }));
  }, [controller, solvePayload.steps, selectedMethod]);

  const visibleSteps = useMemo(
    () =>
      viewState.mode === "all"
        ? solvePayload.steps
        : solvePayload.steps.slice(0, viewState.visibleCount),
    [solvePayload.steps, viewState.mode, viewState.visibleCount],
  );

  const completenessNotice = formatCompletenessNotice(solvePayload.explanation_completeness);

  const toggleMode = useCallback(() => {
    setViewState((prev) =>
      prev.mode === "progressive" ? controller.showAll() : controller.setMode("progressive"),
    );
  }, [controller]);

  const handleNextStep = useCallback(() => {
    setViewState(controller.nextStep());
  }, [controller]);

  const handleToggleCollapse = useCallback(
    (stepNumber: number) => {
      setViewState(controller.toggleCollapsed(stepNumber));
    },
    [controller],
  );

  const handleCopyText = useCallback(() => {
    onCopyText?.(formatStepsAsText(solvePayload.steps, solvePayload.formatted_ascii));
  }, [onCopyText, solvePayload.formatted_ascii, solvePayload.steps]);

  const handleCopyLatex = useCallback(() => {
    onCopyLatex?.(formatStepsAsLatex(solvePayload.steps, solvePayload.result_latex));
  }, [onCopyLatex, solvePayload.result_latex, solvePayload.steps]);

  const handleShare = useCallback(() => {
    onShare?.(formatStepsAsText(solvePayload.steps, solvePayload.formatted_ascii));
  }, [onShare, solvePayload.formatted_ascii, solvePayload.steps]);

  const renderStepItem = useCallback(
    ({ item }: { item: StepPayload }): React.ReactElement => {
      const ruleInfo = resolveRuleCopy(item.rule);
      const isCollapsed = viewState.collapsedStepNumbers.has(item.number);
      const spokenTransform = `From ${latexToSpokenText(item.before_latex, locale)} to ${latexToSpokenText(item.after_latex, locale)}`;
      return (
        <View
          testID={`step-card-${String(item.number)}`}
          style={[styles.stepCard, { backgroundColor: theme.bg, borderColor: theme.trayBorder }]}
        >
          <Pressable
            testID={`step-toggle-${String(item.number)}`}
            accessibilityRole="button"
            accessibilityState={{ expanded: !isCollapsed }}
            accessibilityLabel={`Step ${String(item.number)}: ${ruleInfo.title}`}
            onPress={() => {
              handleToggleCollapse(item.number);
            }}
            style={styles.stepHeader}
          >
            <Text style={[styles.stepTitle, { color: theme.keyText }]}>
              {String(item.number)}. {ruleInfo.title}
            </Text>
            <Text style={[styles.collapseLabel, { color: theme.stubText }]}>
              {isCollapsed ? "Expand" : "Collapse"}
            </Text>
          </Pressable>

          {!isCollapsed ? (
            <View testID={`step-body-${String(item.number)}`} style={styles.stepBody}>
              <Text style={[styles.ruleSummary, { color: theme.stubText }]}>
                {ruleInfo.simpleExplanation}
              </Text>

              <View style={styles.explanationRow}>
                {item.explanation_parts.map((part, idx) => (
                  <Text
                    key={String(idx)}
                    style={[
                      part.latex !== null ? styles.inlineMath : styles.explanationText,
                      { color: theme.keyText },
                    ]}
                  >
                    {part.latex ?? part.text ?? ""}
                  </Text>
                ))}
              </View>

              <View
                accessible
                accessibilityLabel={spokenTransform}
                style={[styles.transformBox, { backgroundColor: theme.trayBg, borderColor: theme.trayBorder }]}
              >
                <Text style={[styles.mathText, { color: theme.keyText }]}>{item.before_latex}</Text>
                <Text style={[styles.arrowText, { color: theme.stubText }]}>{"->"}</Text>
                <Text style={[styles.mathText, { color: theme.keyText }]}>{item.after_latex}</Text>
              </View>

              {item.notes.length > 0 ? (
                <View style={styles.notesWrap}>
                  {item.notes.map((note, idx) => (
                    <Text key={String(idx)} style={[styles.noteLine, { color: theme.stubText }]}>
                      {note.label}: {note.expression_latex}
                    </Text>
                  ))}
                </View>
              ) : null}

              {item.introduced_constraints.length > 0 ? (
                <View style={styles.constraintsRow}>
                  {item.introduced_constraints.map((c, idx) => (
                    <View
                      key={String(idx)}
                      style={[
                        styles.constraintChip,
                        { backgroundColor: theme.tabBg, borderColor: theme.trayBorder },
                      ]}
                    >
                      <Text style={[styles.constraintText, { color: theme.keyText }]}>
                        {c.expression_latex} ({c.explanation})
                      </Text>
                    </View>
                  ))}
                </View>
              ) : null}
            </View>
          ) : null}
        </View>
      );
    },
    [handleToggleCollapse, locale, theme, viewState.collapsedStepNumbers],
  );

  const headerElement = (
    <View style={styles.headerContainer}>
      {solvePayload.result_latex ? (
        <View style={[styles.answerBanner, { backgroundColor: theme.trayBg, borderColor: theme.trayBorder }]}>
          <Text style={[styles.answerLabel, { color: theme.stubText }]}>Answer</Text>
          <Text
            testID="steps-answer-latex"
            accessibilityLabel={latexToSpokenText(solvePayload.result_latex, locale)}
            style={[styles.answerLatex, { color: theme.keyText }]}
          >
            {solvePayload.result_latex}
          </Text>
        </View>
      ) : null}

      {completenessNotice ? (
        <View
          testID="completeness-notice"
          style={[styles.noticeBox, { backgroundColor: theme.tabBg, borderColor: theme.trayBorder }]}
        >
          <Text style={[styles.noticeText, { color: theme.keyText }]}>{completenessNotice}</Text>
        </View>
      ) : null}

      {alternativeMethods.length > 0 ? (
        <View testID="method-picker" style={styles.methodsRow}>
          {alternativeMethods.map((method) => {
            const active = method === selectedMethod;
            return (
              <Pressable
                key={method}
                testID={`method-option-${method}`}
                accessibilityRole="button"
                accessibilityState={{ selected: active }}
                onPress={() => {
                  onSelectMethod?.(method);
                }}
                style={[
                  styles.actionChip,
                  {
                    backgroundColor: active ? theme.keyAccentBg : theme.tabBg,
                    borderColor: theme.keyBorder,
                  },
                ]}
              >
                <Text style={[styles.actionChipText, { color: active ? theme.keyOnAccentText : theme.keyText }]}>
                  {method}
                </Text>
              </Pressable>
            );
          })}
        </View>
      ) : null}

      <View style={styles.toolbarRow}>
        <Pressable
          testID="steps-mode-toggle"
          accessibilityRole="button"
          accessibilityState={{ selected: viewState.mode === "progressive" }}
          onPress={toggleMode}
          style={[styles.actionChip, { backgroundColor: theme.tabBg, borderColor: theme.keyBorder }]}
        >
          <Text style={[styles.actionChipText, { color: theme.keyText }]}>
            {viewState.mode === "progressive" ? "Show all steps" : "Step-by-step"}
          </Text>
        </Pressable>

        <Pressable
          testID="copy-steps-text"
          accessibilityRole="button"
          onPress={handleCopyText}
          style={[styles.actionChip, { backgroundColor: theme.tabBg, borderColor: theme.keyBorder }]}
        >
          <Text style={[styles.actionChipText, { color: theme.keyText }]}>Copy Text</Text>
        </Pressable>

        <Pressable
          testID="copy-steps-latex"
          accessibilityRole="button"
          onPress={handleCopyLatex}
          style={[styles.actionChip, { backgroundColor: theme.tabBg, borderColor: theme.keyBorder }]}
        >
          <Text style={[styles.actionChipText, { color: theme.keyText }]}>Copy LaTeX</Text>
        </Pressable>

        {onShare ? (
          <Pressable
            testID="share-steps-button"
            accessibilityRole="button"
            onPress={handleShare}
            style={[styles.actionChip, { backgroundColor: theme.tabBg, borderColor: theme.keyBorder }]}
          >
            <Text style={[styles.actionChipText, { color: theme.keyText }]}>Share</Text>
          </Pressable>
        ) : null}
      </View>
    </View>
  );

  const footerElement =
    viewState.mode === "progressive" && viewState.visibleCount < viewState.totalSteps ? (
      <Pressable
        testID="steps-next-button"
        accessibilityRole="button"
        onPress={handleNextStep}
        style={[styles.nextButton, { backgroundColor: theme.keyAccentBg }]}
      >
        <Text style={[styles.nextButtonText, { color: theme.keyOnAccentText }]}>Next step</Text>
      </Pressable>
    ) : null;

  return (
    <FlatList
      testID="solution-steps-list"
      data={visibleSteps}
      renderItem={renderStepItem}
      keyExtractor={(item) => String(item.number)}
      initialNumToRender={12}
      maxToRenderPerBatch={12}
      windowSize={7}
      ListHeaderComponent={headerElement}
      ListFooterComponent={footerElement}
      contentContainerStyle={styles.listContent}
    />
  );
});

const styles = StyleSheet.create({
  listContent: {
    padding: SPACING.md,
    gap: SPACING.sm,
  },
  headerContainer: {
    gap: SPACING.xs,
    marginBottom: SPACING.xs,
  },
  answerBanner: {
    borderWidth: 1,
    borderRadius: 12,
    padding: SPACING.md,
  },
  answerLabel: {
    fontSize: 12,
    fontWeight: "600",
  },
  answerLatex: {
    fontSize: 20,
    fontWeight: "700",
    marginTop: 4,
  },
  noticeBox: {
    borderWidth: 1,
    borderRadius: 10,
    padding: SPACING.sm,
  },
  noticeText: {
    fontSize: 13,
    fontWeight: "600",
  },
  methodsRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: SPACING.xs,
  },
  toolbarRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: SPACING.xs,
  },
  actionChip: {
    minHeight: 48,
    minWidth: 72,
    borderWidth: 1,
    borderRadius: 10,
    paddingHorizontal: SPACING.sm,
    alignItems: "center",
    justifyContent: "center",
  },
  actionChipText: {
    fontSize: 13,
    fontWeight: "600",
  },
  stepCard: {
    borderWidth: 1,
    borderRadius: 12,
    padding: SPACING.md,
    marginBottom: SPACING.sm,
  },
  stepHeader: {
    minHeight: 48,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: SPACING.xs,
  },
  stepTitle: {
    fontSize: 15,
    fontWeight: "700",
    flex: 1,
  },
  collapseLabel: {
    fontSize: 12,
    fontWeight: "600",
  },
  stepBody: {
    gap: SPACING.xs,
    marginTop: SPACING.xs,
  },
  ruleSummary: {
    fontSize: 12,
  },
  explanationRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 4,
  },
  explanationText: {
    fontSize: 14,
  },
  inlineMath: {
    fontSize: 14,
    fontWeight: "700",
  },
  transformBox: {
    borderWidth: 1,
    borderRadius: 8,
    padding: SPACING.sm,
    gap: 4,
  },
  mathText: {
    fontSize: 15,
    fontWeight: "600",
  },
  arrowText: {
    fontSize: 12,
  },
  notesWrap: {
    gap: 4,
  },
  noteLine: {
    fontSize: 12,
  },
  constraintsRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: SPACING.xs,
  },
  constraintChip: {
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 8,
    paddingVertical: 4,
  },
  constraintText: {
    fontSize: 12,
    fontWeight: "600",
  },
  nextButton: {
    minHeight: 48,
    borderRadius: 12,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: SPACING.md,
  },
  nextButtonText: {
    fontSize: 15,
    fontWeight: "700",
  },
});
