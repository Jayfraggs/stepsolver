# M11 — Optional: graph viewer (only after the engine's graph parts exist)

**Goal:** render the engine's `GraphScene` data natively. **Depends on:** engine graph parts and a `graph` capability, M06.

- The engine returns data (polyline segments, markers, annotations, viewport), not images. Render with react-native-skia or
  react-native-svg; keep the key `featureId` gated by a new capability flag (ask the engine team for it).
- Gestures: pinch zoom and pan with debounced `resample(viewport)` requests; trace crosshair with value readout; table of values;
  markers (roots, extrema, holes) tap to explain; overlay multiple functions.
- Budgets: first draw <300 ms after the response, zoom/pan stays at 60 fps with cached segments between resamples.
- Fallback: show the reference SVG if native drawing fails.

## Acceptance
`y=x^2-4` shows roots and the vertex, `1/(x-2)` shows a gap at the pole, and zoom/pan stays smooth on the target device.
