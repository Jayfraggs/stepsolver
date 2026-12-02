import React from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import type { CrashReporter } from "../perf/crashReporter";
import { getKeypadTheme, SPACING, type ThemeMode } from "../theme/tokens";

export interface CalculatorErrorBoundaryProps {
  readonly reporter?: CrashReporter;
  readonly themeMode?: ThemeMode;
  readonly onReset?: () => void;
  readonly children: React.ReactNode;
}

interface CalculatorErrorBoundaryState {
  readonly hasError: boolean;
  readonly errorMessage: string | null;
}

export class CalculatorErrorBoundary extends React.Component<
  CalculatorErrorBoundaryProps,
  CalculatorErrorBoundaryState
> {
  public override state: CalculatorErrorBoundaryState = {
    hasError: false,
    errorMessage: null,
  };

  public static getDerivedStateFromError(error: Error): CalculatorErrorBoundaryState {
    return {
      hasError: true,
      errorMessage: error.message || "Unexpected calculator error",
    };
  }

  public override componentDidCatch(error: Error, info: React.ErrorInfo): void {
    this.props.reporter?.captureError(error, info.componentStack ?? undefined);
  }

  private readonly handleReset = (): void => {
    this.setState({ hasError: false, errorMessage: null });
    this.props.onReset?.();
  };

  public override render(): React.ReactNode {
    if (!this.state.hasError) {
      return this.props.children;
    }
    const theme = getKeypadTheme(this.props.themeMode ?? "light");
    return (
      <View
        testID="calculator-error-fallback"
        accessible
        accessibilityRole="alert"
        style={[styles.container, { backgroundColor: theme.trayBg, borderColor: theme.trayBorder }]}
      >
        <Text style={[styles.title, { color: theme.keyText }]}>Calculator temporarily paused</Text>
        <Text style={[styles.body, { color: theme.stubText }]}>
          {this.state.errorMessage ?? "Please reset the calculator panel."}
        </Text>
        <Pressable
          testID="calculator-error-reset"
          accessibilityRole="button"
          accessibilityLabel="Reset calculator"
          onPress={this.handleReset}
          style={[styles.button, { backgroundColor: theme.keyAccentBg }]}
        >
          <Text style={[styles.buttonText, { color: theme.keyOnAccentText }]}>Reset</Text>
        </Pressable>
      </View>
    );
  }
}

const styles = StyleSheet.create({
  container: {
    borderWidth: 1,
    borderRadius: 12,
    padding: SPACING.md,
    gap: SPACING.sm,
  },
  title: {
    fontSize: 16,
    fontWeight: "700",
  },
  body: {
    fontSize: 13,
  },
  button: {
    minHeight: 48,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: SPACING.md,
  },
  buttonText: {
    fontSize: 14,
    fontWeight: "700",
  },
});
