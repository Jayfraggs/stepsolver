import { useCallback, useEffect, useRef, useState } from "react";
import type { EditorContentSnapshot } from "../bridge/protocol";
import type { ProblemRequestOptions } from "../types/generated/contracts";
import type { CalcClient, NormalizedPreviewResult, NormalizedSolveResult } from "../services/calcClient";
import { PreviewLruCache } from "../services/previewCache";
import { PreviewController, type PreviewState } from "./previewStateMachine";

export interface UseLivePreviewOptions {
  readonly client: Pick<CalcClient, "preview" | "solve">;
  readonly snapshot: EditorContentSnapshot | null;
  readonly offline?: boolean;
  readonly options?: ProblemRequestOptions;
  readonly debounceMs?: number;
  readonly spinnerDelayMs?: number;
}

export interface UseLivePreviewResult {
  readonly state: PreviewState;
  readonly toggleDisplayVariant: () => void;
  readonly retry: () => void;
  readonly requestSolve: () => Promise<NormalizedSolveResult | null>;
}

export function useLivePreview({
  client,
  snapshot,
  offline = false,
  options,
  debounceMs = 250,
  spinnerDelayMs = 150,
}: UseLivePreviewOptions): UseLivePreviewResult {
  const cacheRef = useRef<PreviewLruCache<NormalizedPreviewResult> | null>(null);
  const cache = cacheRef.current ?? new PreviewLruCache<NormalizedPreviewResult>(100);
  cacheRef.current = cache;

  const controllerRef = useRef<PreviewController | null>(null);
  const [state, setState] = useState<PreviewState>(() => {
    const controller = new PreviewController({
      client,
      cache,
      debounceMs,
      spinnerDelayMs,
      onStateChange: (nextState) => {
        setState(nextState);
      },
    });
    controllerRef.current = controller;
    return controller.getState();
  });

  useEffect(() => {
    controllerRef.current?.setOffline(offline);
  }, [offline]);

  useEffect(() => {
    if (snapshot) {
      controllerRef.current?.handleEditorSnapshot(snapshot, options);
    }
  }, [snapshot, options]);

  useEffect(() => {
    const controller = controllerRef.current;
    return () => {
      controller?.destroy();
    };
  }, []);

  const toggleDisplayVariant = useCallback(() => {
    controllerRef.current?.toggleDisplayVariant();
  }, []);

  const retry = useCallback(() => {
    controllerRef.current?.retry();
  }, []);

  const requestSolve = useCallback(async (): Promise<NormalizedSolveResult | null> => {
    if (!controllerRef.current) {
      return null;
    }
    return controllerRef.current.requestSolve();
  }, []);

  return {
    state,
    toggleDisplayVariant,
    retry,
    requestSolve,
  };
}
