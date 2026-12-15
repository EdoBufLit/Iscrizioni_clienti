import { afterEach, expect, it, vi } from "vitest";
import { onINP } from "web-vitals/attribution";
import { setupPerfInstrumentation } from "./perf";

vi.mock("web-vitals/attribution", () => ({ onINP: vi.fn() }));
vi.mock("./perfConfig", () => ({
  getPerfConfig: () => ({ enabled: true, sampleRate: 1, inpThrottleMs: 2000, longTaskThrottleMs: 2000, maxLogsPerRoute: 5 }),
}));

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

it("stops twice safely and restarts without duplicating the INP registration", () => {
  const disconnect = vi.fn();
  vi.stubGlobal("PerformanceObserver", class {
    observe() {}
    disconnect = disconnect;
  });
  const remove = vi.spyOn(window, "removeEventListener");
  const stop = setupPerfInstrumentation();
  expect(setupPerfInstrumentation()).toBe(stop);
  stop();
  stop();
  expect(remove.mock.calls.map(([name]) => name)).toEqual(["pointerdown", "keydown", "click"]);
  expect(disconnect).toHaveBeenCalledTimes(1);

  const restart = setupPerfInstrumentation();
  expect(restart).not.toBe(stop);
  stop();
  expect(setupPerfInstrumentation()).toBe(restart);
  restart();
  expect(disconnect).toHaveBeenCalledTimes(2);
  expect(onINP).toHaveBeenCalledTimes(1);
});
