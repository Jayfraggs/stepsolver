import React, { useEffect, useMemo, useRef } from "react";
import { StyleSheet, View } from "react-native";
import WebView, { type WebViewMessageEvent } from "react-native-webview";
import type { EditorContentSnapshot } from "../bridge/protocol";
import { WebViewBridge, type BridgeConfigOptions } from "../bridge/WebViewBridge";
import { getKeypadTheme, type ThemeMode } from "../theme/tokens";

export const ALLOWED_EDITOR_ORIGINS = ["file://*", "about:blank"] as const;
export const DEFAULT_ANDROID_EDITOR_URI = "file:///android_asset/editor/editor.html";

export function isAllowedEditorUrl(url: string): boolean {
  return url === "about:blank" || url.startsWith("file://");
}

export function buildBridgeInjectionScript(rawJson: string): string {
  const escaped = JSON.stringify(rawJson);
  return `window.__stepSolverReceiveBridgeMessage && window.__stepSolverReceiveBridgeMessage(${escaped}); true;`;
}

export interface MathEditorWebViewProps {
  readonly sourceUri?: string;
  readonly themeMode?: ThemeMode;
  readonly config?: BridgeConfigOptions;
  readonly onBridgeReady?: (bridge: WebViewBridge) => void;
  readonly onContentChange?: (snapshot: EditorContentSnapshot) => void;
  readonly onError?: (payload: { code: string; message: string }) => void;
}

export const MathEditorWebView = React.memo(function MathEditorWebView({
  sourceUri = DEFAULT_ANDROID_EDITOR_URI,
  themeMode = "light",
  config,
  onBridgeReady,
  onContentChange,
  onError,
}: MathEditorWebViewProps): React.ReactElement {
  const webViewRef = useRef<WebView>(null);
  const theme = useMemo(() => getKeypadTheme(themeMode), [themeMode]);

  const bridgeRef = useRef<WebViewBridge | null>(null);
  bridgeRef.current ??= new WebViewBridge(
    {
      sendRaw(rawJson: string): void {
        webViewRef.current?.injectJavaScript(buildBridgeInjectionScript(rawJson));
      },
    },
    {
      onReady: () => {
        if (bridgeRef.current) {
          onBridgeReady?.(bridgeRef.current);
        }
      },
      onContent: (snapshot) => {
        onContentChange?.(snapshot);
      },
      onError: (err) => {
        onError?.(err);
      },
    },
  );

  useEffect(() => {
    const bridge = bridgeRef.current;
    if (!bridge || !config) {
      return;
    }
    void bridge.configure({ ...config, theme: themeMode });
  }, [config, themeMode]);

  useEffect(() => {
    const bridge = bridgeRef.current;
    return () => {
      bridge?.dispose();
    };
  }, []);

  const handleMessage = (event: WebViewMessageEvent): void => {
    bridgeRef.current?.handleRawMessage(event.nativeEvent.data);
  };

  const handleTerminate = (): void => {
    bridgeRef.current?.handleCrashOrReload();
    webViewRef.current?.reload();
  };

  return (
    <View
      testID="math-editor-webview-container"
      style={[
        styles.container,
        { backgroundColor: theme.bg, borderBottomColor: theme.trayBorder },
      ]}
    >
      <WebView
        ref={webViewRef}
        testID="math-editor-webview"
        source={{ uri: sourceUri }}
        originWhitelist={[...ALLOWED_EDITOR_ORIGINS]}
        javaScriptEnabled
        allowFileAccess
        allowFileAccessFromFileURLs
        allowUniversalAccessFromFileURLs={false}
        keyboardDisplayRequiresUserAction
        hideKeyboardAccessoryView
        onShouldStartLoadWithRequest={(req) => isAllowedEditorUrl(req.url)}
        onMessage={handleMessage}
        onContentProcessDidTerminate={handleTerminate}
        onRenderProcessGone={handleTerminate}
        style={styles.webview}
      />
    </View>
  );
});

const styles = StyleSheet.create({
  container: {
    minHeight: 132,
    borderBottomWidth: 1,
    overflow: "hidden",
  },
  webview: {
    flex: 1,
    backgroundColor: "transparent",
  },
});
