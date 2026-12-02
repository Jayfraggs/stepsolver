export const HOLD_INITIAL_DELAY_MS = 350;
export const HOLD_SLOW_INTERVAL_MS = 110;
export const HOLD_FAST_INTERVAL_MS = 55;
export const HOLD_ACCELERATE_AFTER_REPEATS = 6;

export interface HoldRepeatController {
  start(onTick: () => void): void;
  stop(): void;
  isActive(): boolean;
}

export function createHoldRepeatController(): HoldRepeatController {
  let delayTimer: ReturnType<typeof setTimeout> | null = null;
  let repeatTimer: ReturnType<typeof setTimeout> | null = null;
  let active = false;
  let repeatCount = 0;

  const clearTimers = (): void => {
    if (delayTimer !== null) {
      clearTimeout(delayTimer);
      delayTimer = null;
    }
    if (repeatTimer !== null) {
      clearTimeout(repeatTimer);
      repeatTimer = null;
    }
  };

  const scheduleNext = (onTick: () => void): void => {
    if (!active) {
      return;
    }
    const interval =
      repeatCount >= HOLD_ACCELERATE_AFTER_REPEATS ? HOLD_FAST_INTERVAL_MS : HOLD_SLOW_INTERVAL_MS;
    repeatTimer = setTimeout(() => {
      if (!active) {
        return;
      }
      repeatCount += 1;
      onTick();
      scheduleNext(onTick);
    }, interval);
  };

  return {
    start(onTick: () => void): void {
      clearTimers();
      active = true;
      repeatCount = 0;
      delayTimer = setTimeout(() => {
        if (!active) {
          return;
        }
        repeatCount += 1;
        onTick();
        scheduleNext(onTick);
      }, HOLD_INITIAL_DELAY_MS);
    },
    stop(): void {
      active = false;
      repeatCount = 0;
      clearTimers();
    },
    isActive(): boolean {
      return active;
    },
  };
}
