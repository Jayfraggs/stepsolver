import { ComputeEngine } from "@cortex-js/compute-engine";
import { MathfieldElement } from "mathlive";

(
  globalThis as unknown as {
    StepSolverVendor: {
      readonly ComputeEngine: typeof ComputeEngine;
      readonly MathfieldElement: typeof MathfieldElement;
    };
  }
).StepSolverVendor = {
  ComputeEngine,
  MathfieldElement,
};
