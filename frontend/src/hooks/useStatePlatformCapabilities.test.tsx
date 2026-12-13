import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({ fetch: vi.fn() }));
vi.mock("../lib/api", () => ({ fetchPlatformCapabilities: (signal: AbortSignal) => mocks.fetch(signal) }));
const enabled = { affiliazioneEnabled: true, stripeEnabled: false, stripeConnectDemoEnabled: false,
  affiliationVideoEnabled: false, videoWorkerEnabled: false };

describe("platform capability recovery", () => {
  beforeEach(() => { vi.resetModules(); vi.useFakeTimers(); mocks.fetch.mockReset(); });
  afterEach(() => vi.useRealTimers());

  it("shares an inflight request and recovers from a transient error", async () => {
    mocks.fetch.mockRejectedValueOnce(new Error("network")).mockResolvedValue(enabled);
    const { useStatePlatformCapabilities } = await import("./useStatePlatformCapabilities");
    const first = renderHook(useStatePlatformCapabilities);
    const second = renderHook(useStatePlatformCapabilities);
    await act(async () => { await vi.advanceTimersByTimeAsync(300); });
    expect(mocks.fetch).toHaveBeenCalledTimes(2);
    expect(first.result.current.capabilities?.affiliazioneEnabled).toBe(true);
    expect(second.result.current.capabilities?.affiliazioneEnabled).toBe(true);
  });

  it("never caches failure as disabled and updates every consumer after retry", async () => {
    mocks.fetch.mockRejectedValue(new Error("network"));
    const { useStatePlatformCapabilities } = await import("./useStatePlatformCapabilities");
    const first = renderHook(useStatePlatformCapabilities);
    const second = renderHook(useStatePlatformCapabilities);
    await act(async () => { await vi.advanceTimersByTimeAsync(1000); });
    expect(first.result.current.error).toBe(true);
    expect(first.result.current.capabilities).toBeNull();
    mocks.fetch.mockResolvedValue(enabled);
    await act(async () => { await first.result.current.refresh(); });
    expect(first.result.current.error).toBe(false);
    expect(second.result.current.capabilities?.affiliazioneEnabled).toBe(true);
  });

  it("interrompe una richiesta senza risposta e permette di riprovare", async () => {
    mocks.fetch.mockImplementationOnce((signal: AbortSignal) => new Promise((_, reject) => {
      signal.addEventListener("abort", () => reject(new DOMException("Timeout", "AbortError")), { once: true });
    })).mockResolvedValue(enabled);
    const { useStatePlatformCapabilities } = await import("./useStatePlatformCapabilities");
    const state = renderHook(useStatePlatformCapabilities);
    await act(async () => { await vi.advanceTimersByTimeAsync(6_001); });
    expect(mocks.fetch).toHaveBeenCalledTimes(1);
    expect(state.result.current).toMatchObject({ loading: false, error: true, capabilities: null });
    await act(async () => { await state.result.current.refresh(); });
    expect(state.result.current).toMatchObject({ loading: false, error: false, capabilities: enabled });
  });
});
