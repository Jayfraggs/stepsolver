import React, { useMemo } from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from "react-native";
import { formatLocalizedNumberDisplay, type SupportedLocale } from "../a11y/locale";
import { latexToSpokenText } from "../a11y/spokenMath";
import type { PreviewState } from "../preview/previewStateMachine";
import { getKeypadTheme, SPACING, type ThemeMode } from "../theme/tokens";

export interface PreviewResultCardProps {
  readonly state: PreviewState;
  readonly themeMode?: ThemeMode;
  readonly locale?: SupportedLocale;
  readonly onToggleAlternative?: () => void;
  readonly onRetry?: () => void;
  readonly onShowSolution?: () => void;
}

export const PreviewResultCard = React.memo(function PreviewResultCard({
  state,
  themeMode = "light",
  locale = "en",
  onToggleAlternative,
  onRetry,
  onShowSolution,
}: PreviewResultCardProps): React.ReactElement | null {
  const theme = useMemo(() => getKeypadTheme(themeMode), [themeMode]);

  if (state.status === "idle" || (state.status === "typing" && !state.preview)) {
    return null;
  }

  const preview = state.preview;
  const hasAlternative = Boolean(preview?.alternative_latex);
  const activeLatex =
    state.displayVariant === "alternative" && preview?.alternative_latex
      ? preview.alternative_latex
      : preview?.result_latex ?? null;

  const isLlmOrigin = state.origin === "llm";
  const showVerifiedBadge = isLlmOrigin && state.verified;
  const isErrorNotice =
    state.status === "limit_exceeded" || state.status === "timeout" || state.status === "offline";
  const spokenResult = activeLatex ? latexToSpokenText(activeLatex, locale) : "";
  const displayedLatex = activeLatex ? formatLocalizedNumberDisplay(activeLatex, locale) : null;

  return (
    <View
      testID="preview-result-card"
      accessible
      accessibilityRole="summary"
      accessibilityLiveRegion="polite"
      style={[
        styles.card,
        {
          backgroundColor: theme.bg,
          borderColor: theme.trayBorder,
        },
      ]}
    >
      <View style={styles.headerRow}>
        <Text style={[styles.eyebrow, { color: theme.stubText }]}>
          {state.status === "typing"
            ? "Updating preview"
            : state.status === "loading"
              ? "Calculating preview"
              : state.status === "offline"
                ? "Offline"
                : state.status === "timeout"
                  ? "Request timed out"
                  : state.status === "limit_exceeded"
                    ? "Expression limit exceeded"
                    : state.status === "invalid_input"
                      ? "Check expression"
                      : isLlmOrigin
                        ? "AI Answer"
                        : "Result"}
        </Text>

        <View style={styles.badgeRow}>
          {isLlmOrigin ? (
            <View
              testID="preview-ai-badge"
              style={[styles.badge, { backgroundColor: theme.tabBg, borderColor: theme.trayBorder }]}
            >
              <Text style={[styles.badgeText, { color: theme.keyText }]}>AI</Text>
            </View>
          ) : null}
          {showVerifiedBadge ? (
            <View
              testID="preview-verified-badge"
              style={[styles.badge, { backgroundColor: theme.keyOperatorBg, borderColor: theme.trayBorder }]}
            >
              <Text style={[styles.badgeText, { color: theme.keyText }]}>Verified</Text>
            </View>
          ) : null}
        </View>
      </View>

      {state.showSpinner ? (
        <View testID="preview-spinner" style={styles.loadingRow}>
          <ActivityIndicator size="small" color={theme.keyAccentBg} />
          <Text style={[styles.subtleMessage, { color: theme.stubText }]}>Solving…</Text>
        </View>
      ) : null}

      {displayedLatex ? (
        <Pressable
          testID="preview-value-toggle"
          accessibilityRole={hasAlternative ? "button" : "text"}
          accessibilityLabel={
            hasAlternative
              ? `Result ${spokenResult}. Tap to switch between exact and decimal form`
              : `Result ${spokenResult}`
          }
          disabled={!hasAlternative}
          onPress={hasAlternative ? onToggleAlternative : undefined}
          style={({ pressed }) => [
            styles.valueWrap,
            pressed && hasAlternative ? { backgroundColor: theme.keyPressedBg } : null,
          ]}
        >
          <Text testID="preview-result-text" style={[styles.resultText, { color: theme.keyText }]}>
            {displayedLatex}
          </Text>
          {hasAlternative ? (
            <Text style={[styles.altHint, { color: theme.stubText }]}>
              {state.displayVariant === "alternative" ? "Decimal · tap for exact" : "Exact · tap for decimal"}
            </Text>
          ) : null}
        </Pressable>
      ) : null}

      {!activeLatex && state.status === "invalid_input" ? (
        <Text testID="preview-subtle-invalid" style={[styles.subtleMessage, { color: theme.stubText }]}>
          {state.message ?? "Keep typing to complete expression"}
        </Text>
      ) : null}

      {(state.status === "unsolved" || state.status === "unknown_status") ? (
        <Text testID="preview-unsolved-reason" style={[styles.subtleMessage, { color: theme.stubText }]}>
          {state.message ?? "No exact simplification found"}
        </Text>
      ) : null}

      {isErrorNotice && state.message ? (
        <Text testID="preview-status-message" style={[styles.subtleMessage, { color: theme.stubText }]}>
          {state.message}
        </Text>
      ) : null}

      <View style={styles.actionsRow}>
        {state.canRetry ? (
          <Pressable
            testID="preview-retry-button"
            accessibilityRole="button"
            accessibilityLabel="Retry calculation"
            onPress={onRetry}
            style={({ pressed }) => [
              styles.secondaryButton,
              {
                borderColor: theme.keyBorder,
                backgroundColor: pressed ? theme.keyPressedBg : theme.tabBg,
              },
            ]}
          >
            <Text style={[styles.secondaryButtonText, { color: theme.keyText }]}>Retry</Text>
          </Pressable>
        ) : null}

        <Pressable
          testID="show-solution-button"
          accessibilityRole="button"
          accessibilityLabel="Show Solution"
          accessibilityState={{ disabled: !state.canShowSolution }}
          disabled={!state.canShowSolution}
          onPress={state.canShowSolution ? onShowSolution : undefined}
          style={({ pressed }) => [
            styles.primaryButton,
            {
              backgroundColor: !state.canShowSolution
                ? theme.stubBg
                : pressed
                  ? theme.keyPressedBg
                  : theme.keyAccentBg,
              opacity: state.canShowSolution ? 1 : 0.55,
            },
          ]}
        >
          <Text
            style={[
              styles.primaryButtonText,
              { color: state.canShowSolution ? theme.keyOnAccentText : theme.stubText },
            ]}
          >
            Show Solution
          </Text>
        </Pressable>
      </View>
    </View>
  );
});

const styles = StyleSheet.create({
  card: {
    borderWidth: 1,
    borderRadius: 12,
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.sm,
    gap: SPACING.xs,
  },
  headerRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: SPACING.xs,
  },
  eyebrow: {
    fontSize: 12,
    fontWeight: "600",
  },
  badgeRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: SPACING.xs,
  },
  badge: {
    borderWidth: 1,
    borderRadius: 6,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  badgeText: {
    fontSize: 11,
    fontWeight: "700",
  },
  loadingRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: SPACING.xs,
    minHeight: 40,
  },
  valueWrap: {
    minHeight: 48,
    justifyContent: "center",
    borderRadius: 8,
    paddingVertical: 4,
    paddingHorizontal: 2,
  },
  resultText: {
    fontSize: 22,
    fontWeight: "700",
  },
  altHint: {
    fontSize: 11,
    marginTop: 2,
  },
  subtleMessage: {
    fontSize: 13,
    lineHeight: 18,
  },
  actionsRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "flex-end",
    gap: SPACING.xs,
    marginTop: 4,
  },
  secondaryButton: {
    minHeight: 48,
    minWidth: 88,
    borderWidth: 1,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: SPACING.md,
  },
  secondaryButtonText: {
    fontSize: 14,
    fontWeight: "600",
  },
  primaryButton: {
    minHeight: 48,
    minWidth: 132,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: SPACING.md,
  },
  primaryButtonText: {
    fontSize: 14,
    fontWeight: "700",
  },
});
