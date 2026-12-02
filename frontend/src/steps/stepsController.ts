import type { StepPayload } from "../types/generated/contracts";

export type StepsRevealMode = "progressive" | "all";

export interface StepsViewState {
  readonly mode: StepsRevealMode;
  readonly visibleCount: number;
  readonly totalSteps: number;
  readonly collapsedStepNumbers: ReadonlySet<number>;
  readonly selectedMethod: string | null;
}

export class StepsViewController {
  private totalSteps = 0;
  private mode: StepsRevealMode = "all";
  private visibleCount = 0;
  private collapsed = new Set<number>();
  private selectedMethod: string | null = null;

  public loadSteps(
    steps: readonly StepPayload[],
    options: { readonly mode?: StepsRevealMode; readonly method?: string | null } = {},
  ): StepsViewState {
    this.totalSteps = steps.length;
    this.mode = options.mode ?? this.mode;
    this.visibleCount =
      this.mode === "progressive" && this.totalSteps > 0 ? 1 : this.totalSteps;
    this.collapsed = new Set<number>();
    this.selectedMethod = options.method ?? null;
    return this.getState();
  }

  public getState(): StepsViewState {
    return {
      mode: this.mode,
      visibleCount: this.visibleCount,
      totalSteps: this.totalSteps,
      collapsedStepNumbers: new Set(this.collapsed),
      selectedMethod: this.selectedMethod,
    };
  }

  public setMode(nextMode: StepsRevealMode): StepsViewState {
    this.mode = nextMode;
    if (nextMode === "all") {
      this.visibleCount = this.totalSteps;
    } else if (this.visibleCount === 0 && this.totalSteps > 0) {
      this.visibleCount = 1;
    }
    return this.getState();
  }

  public nextStep(): StepsViewState {
    if (this.mode !== "progressive") {
      this.mode = "progressive";
      this.visibleCount = Math.min(this.totalSteps, 1);
      return this.getState();
    }
    this.visibleCount = Math.min(this.totalSteps, this.visibleCount + 1);
    return this.getState();
  }

  public showAll(): StepsViewState {
    this.mode = "all";
    this.visibleCount = this.totalSteps;
    return this.getState();
  }

  public toggleCollapsed(stepNumber: number): StepsViewState {
    if (this.collapsed.has(stepNumber)) {
      this.collapsed.delete(stepNumber);
    } else {
      this.collapsed.add(stepNumber);
    }
    return this.getState();
  }

  public getVisibleSteps(steps: readonly StepPayload[]): readonly StepPayload[] {
    if (this.mode === "all") {
      return steps;
    }
    return steps.slice(0, this.visibleCount);
  }
}
