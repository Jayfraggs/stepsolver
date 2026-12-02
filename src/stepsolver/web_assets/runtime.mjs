// Server-backed solver client used by the FastAPI application.

export function createSolverClient() {
  const readyStatus = Object.freeze({
    state: "ready",
    stage: 1,
    total: 1,
    message: "Solver server ready",
    steps: Object.freeze([])
  });
  return {
    subscribeRuntimeStatus(listener) {
      listener(readyStatus);
      return () => {};
    },
    async warmup() {},
    async capabilities() {
      const response = await fetch("./api/capabilities", {
        method: "GET",
        headers: { Accept: "application/json" }
      });
      if (!response.ok) {
        throw new Error("Could not load solver capabilities.");
      }
      return response.json();
    },
    async preview(payload, signal) {
      const response = await fetch("./api/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.detail ?? "Could not preview this query.");
      }
      return result;
    },
    async solve(payload, onProgress = () => {}) {
      onProgress("Sending the problem to the solver server");
      const response = await fetch("./api/solve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.detail ?? "The server could not solve this query.");
      }
      return result;
    },
    async graph(expressions, viewport, signal) {
      const response = await fetch("./api/graph", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ expressions, viewport }),
        signal
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.detail ?? "Could not graph expression.");
      }
      return result;
    }
  };
}
