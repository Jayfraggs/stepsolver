import React, { act } from "react";
import { fireEvent, render, waitFor } from "@testing-library/react-native";
import {
  DEFAULT_SOFT_LIMITS,
  DevCapabilityMenu,
  KNOWN_SCHEMA_VERSION,
  MemoryCapabilitiesStorage,
  createDevOverrideController,
  useCapabilities,
  type UseCapabilitiesOptions,
  type UseCapabilitiesResult,
} from "../src";

function CapabilitiesHarness(props: {
  readonly options: UseCapabilitiesOptions;
  readonly onUpdate: (result: UseCapabilitiesResult) => void;
}): React.ReactElement | null {
  const result = useCapabilities(props.options);
  React.useEffect(() => {
    props.onUpdate(result);
  }, [result, props]);
  return null;
}

describe("useCapabilities and DevCapabilityMenu", () => {
  it("starts conservative in loading, persists good response keyed by schema_version, and falls back to cache on error", async () => {
    const storage = new MemoryCapabilitiesStorage();
    const reconnectHolder: { current: (() => void) | null } = { current: null };
    let shouldFail = false;

    const fetcher = (): Promise<unknown> => {
      if (shouldFail) {
        return Promise.reject(new Error("network down"));
      }
      return Promise.resolve({
        schema_version: KNOWN_SCHEMA_VERSION,
        engine_version: "0.1.0",
        limits: { ...DEFAULT_SOFT_LIMITS, max_rows: 6 },
        features: { arith: true, equation: true, integral: false },
      });
    };

    const snapshots: UseCapabilitiesResult[] = [];
    render(
      <CapabilitiesHarness
        options={{
          fetcher,
          storage,
          subscribeReconnect: (cb) => {
            reconnectHolder.current = cb;
            return () => {
              reconnectHolder.current = null;
            };
          },
        }}
        onUpdate={(res) => snapshots.push(res)}
      />,
    );

    // Initial conservative loading state
    expect(snapshots[0]?.status).toBe("loading");
    expect(snapshots[0]?.isEnabled(null)).toBe(true);
    expect(snapshots[0]?.isEnabled("arith")).toBe(false);

    await waitFor(() => {
      expect(snapshots.at(-1)?.status).toBe("ready");
    });
    expect(snapshots.at(-1)?.isEnabled("arith")).toBe(true);
    expect(snapshots.at(-1)?.isEnabled("integral")).toBe(false);
    expect(snapshots.at(-1)?.limits.max_rows).toBe(6);

    const cached = await storage.get(KNOWN_SCHEMA_VERSION);
    expect(cached?.features.arith).toBe(true);

    // Reconnect while offline -> falls back to cached response
    shouldFail = true;
    act(() => {
      reconnectHolder.current?.();
    });
    await waitFor(() => {
      expect(snapshots.at(-1)?.status).toBe("failed");
    });
    expect(snapshots.at(-1)?.fromCache).toBe(true);
    expect(snapshots.at(-1)?.isEnabled("arith")).toBe(true);
    expect(snapshots.at(-1)?.isEnabled("integral")).toBe(false);
  });

  it("stays conservative on failed without cache", async () => {
    const storage = new MemoryCapabilitiesStorage();
    const snapshots: UseCapabilitiesResult[] = [];

    render(
      <CapabilitiesHarness
        options={{
          fetcher: () => Promise.reject(new Error("offline")),
          storage,
        }}
        onUpdate={(res) => snapshots.push(res)}
      />,
    );

    await waitFor(() => {
      expect(snapshots.at(-1)?.status).toBe("failed");
    });
    expect(snapshots.at(-1)?.fromCache).toBe(false);
    expect(snapshots.at(-1)?.isEnabled(null)).toBe(true);
    expect(snapshots.at(-1)?.isEnabled("arith")).toBe(false);
  });

  it("supports local dev overrides in dev builds and hides menu in prod", () => {
    const devCtrl = createDevOverrideController(true);
    const { getByLabelText, queryByLabelText, rerender } = render(
      <DevCapabilityMenu
        isDev={true}
        controller={devCtrl}
        effectiveFeatures={{ arith: false }}
        overrides={devCtrl.getOverrides()}
      />,
    );

    fireEvent.press(getByLabelText("Toggle arith, currently OFF"));
    expect(devCtrl.getOverrides().arith).toBe(true);

    fireEvent.press(getByLabelText("Reset capability overrides"));
    expect(devCtrl.getOverrides()).toEqual({});

    rerender(
      <DevCapabilityMenu
        isDev={false}
        controller={createDevOverrideController(false)}
        effectiveFeatures={{ arith: false }}
        overrides={{}}
      />,
    );
    expect(queryByLabelText("Developer capability overrides")).toBeNull();
  });
});
