import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiFetch } from "./http";

function stubFetch(response: Response) {
  const mock = vi.fn().mockResolvedValue(response);
  vi.stubGlobal("fetch", mock);
  return mock;
}

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("apiFetch", () => {
  it("returns parsed JSON on success", async () => {
    stubFetch(new Response(JSON.stringify({ ok: true }), { status: 200 }));
    await expect(apiFetch("/api/test/")).resolves.toEqual({ ok: true });
  });

  it("targets the configured base URL and sends JSON headers", async () => {
    vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "https://api.example.com/");
    const mock = stubFetch(new Response("{}", { status: 200 }));

    await apiFetch("/api/test/", { method: "POST", body: "{}" });

    const [url, init] = mock.mock.calls[0];
    expect(url).toBe("https://api.example.com/api/test/");
    expect(init.method).toBe("POST");
    expect(init.headers["Content-Type"]).toBe("application/json");
  });

  it("throws ApiError with the backend detail message", async () => {
    stubFetch(
      new Response(JSON.stringify({ detail: "Meta account is not connected" }), { status: 400 })
    );

    const error = (await apiFetch("/api/test/").catch((e) => e)) as ApiError;
    expect(error).toBeInstanceOf(ApiError);
    expect(error.message).toBe("Meta account is not connected");
    expect(error.status).toBe(400);
  });

  it("throws a generic ApiError when the error body is not JSON", async () => {
    stubFetch(new Response("<html>Server Error</html>", { status: 500 }));

    const error = (await apiFetch("/api/test/").catch((e) => e)) as ApiError;
    expect(error).toBeInstanceOf(ApiError);
    expect(error.message).toBe("Request failed with status 500");
    expect(error.status).toBe(500);
  });

  it("propagates network failures unchanged", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));
    await expect(apiFetch("/api/test/")).rejects.toThrow(TypeError);
  });
});
