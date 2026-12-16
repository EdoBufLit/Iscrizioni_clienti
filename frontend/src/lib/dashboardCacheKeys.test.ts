import { describe, expect, it } from "vitest";

import { membersCacheKey, quotesCacheKey } from "./dashboardCacheKeys";

describe("membersCacheKey", () => {
  it("keeps the default key stable when include_summary is omitted or false", () => {
    const base = { status: "active", order: "joined_at_desc", limit: 25, offset: 0 };

    expect(membersCacheKey(base)).toBe(membersCacheKey({ ...base, include_summary: false }));
    expect(membersCacheKey(base)).toBe("org-admin:members:status=active&order=joined_at_desc&limit=25&offset=0");
  });

  it("separates the cache entry when the summary is requested", () => {
    const base = { status: "active", order: "joined_at_desc", limit: 25, offset: 0 };

    const withoutSummary = membersCacheKey(base);
    const withSummary = membersCacheKey({ ...base, include_summary: true });

    expect(withSummary).not.toBe(withoutSummary);
    expect(withSummary).toContain("include_summary=true");
  });
});

describe("quotesCacheKey", () => {
  it("keeps the existing key shape", () => {
    expect(quotesCacheKey({ year: 2027, limit: 25, offset: 0 })).toBe(
      "org-admin:quotes:year=2027&limit=25&offset=0",
    );
  });
});
