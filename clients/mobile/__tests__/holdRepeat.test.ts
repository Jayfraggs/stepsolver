import {
  HOLD_ACCELERATE_AFTER_REPEATS,
  HOLD_FAST_INTERVAL_MS,
  HOLD_INITIAL_DELAY_MS,
  HOLD_SLOW_INTERVAL_MS,
  createHoldRepeatController,
} from "../src";

describe("createHoldRepeatController", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it("waits initial delay, repeats at slow interval, then accelerates after 6 ticks", () => {
    const controller = createHoldRepeatController();
    let ticks = 0;

    controller.start(() => {
      ticks += 1;
    });
    expect(controller.isActive()).toBe(true);
    expect(ticks).toBe(0);

    jest.advanceTimersByTime(HOLD_INITIAL_DELAY_MS - 1);
    expect(ticks).toBe(0);

    jest.advanceTimersByTime(1);
    expect(ticks).toBe(1);

    // Advance 5 more slow ticks -> reaches HOLD_ACCELERATE_AFTER_REPEATS (6)
    jest.advanceTimersByTime(HOLD_SLOW_INTERVAL_MS * (HOLD_ACCELERATE_AFTER_REPEATS - 1));
    expect(ticks).toBe(HOLD_ACCELERATE_AFTER_REPEATS);

    // Subsequent repeats fire at accelerated 55ms interval
    jest.advanceTimersByTime(HOLD_FAST_INTERVAL_MS * 3);
    expect(ticks).toBe(HOLD_ACCELERATE_AFTER_REPEATS + 3);

    controller.stop();
    expect(controller.isActive()).toBe(false);
    jest.advanceTimersByTime(1000);
    expect(ticks).toBe(HOLD_ACCELERATE_AFTER_REPEATS + 3);
  });
});
