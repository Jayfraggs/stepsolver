import React, { useImperativeHandle } from "react";

export interface MockWebViewHandle {
  injectJavaScript: (script: string) => void;
  reload: () => void;
}

export interface MockWebViewProps {
  readonly testID?: string;
  readonly source?: { readonly uri: string };
  readonly originWhitelist?: readonly string[];
  readonly javaScriptEnabled?: boolean;
  readonly allowFileAccess?: boolean;
  readonly allowingReadAccessToURL?: string;
  readonly keyboardDisplayRequiresUserAction?: boolean;
  readonly onMessage?: (event: { nativeEvent: { data: string } }) => void;
  readonly onShouldStartLoadWithRequest?: (request: { url: string }) => boolean;
  readonly onContentProcessDidTerminate?: () => void;
  readonly onRenderProcessGone?: () => void;
  readonly style?: unknown;
}

const activeWebViewMocks: Array<{
  readonly props: MockWebViewProps;
  readonly injectedScripts: string[];
  reloadCount: number;
}> = [];

export function getLatestMockWebView():
  | {
      readonly props: MockWebViewProps;
      readonly injectedScripts: string[];
      reloadCount: number;
    }
  | undefined {
  return activeWebViewMocks[activeWebViewMocks.length - 1];
}

export function resetMockWebViews(): void {
  activeWebViewMocks.length = 0;
}

const WebView = React.forwardRef<MockWebViewHandle, MockWebViewProps>(function MockWebView(
  props,
  ref,
): React.ReactElement {
  const entry = {
    props,
    injectedScripts: [] as string[],
    reloadCount: 0,
  };
  activeWebViewMocks.push(entry);

  useImperativeHandle(ref, () => ({
    injectJavaScript(script: string): void {
      entry.injectedScripts.push(script);
    },
    reload(): void {
      entry.reloadCount += 1;
    },
  }));

  return React.createElement("WebView", {
    testID: props.testID ?? "webview",
    source: props.source,
    originWhitelist: props.originWhitelist,
    onMessage: props.onMessage,
    onShouldStartLoadWithRequest: props.onShouldStartLoadWithRequest,
    onContentProcessDidTerminate: props.onContentProcessDidTerminate,
    onRenderProcessGone: props.onRenderProcessGone,
  });
});

export type WebViewMessageEvent = { nativeEvent: { data: string } };
export default WebView;
