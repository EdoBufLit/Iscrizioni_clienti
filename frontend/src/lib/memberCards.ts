import { apiFetch, AuthError, type MemberProfile } from "./api";

export type MemberCardItem = MemberProfile & { can_select: boolean };
export type MemberCardsResponse = {
  account: { id: number; email: string | null } | null;
  selected_member_id: number | null;
  items: MemberCardItem[];
};

async function readResponse<T>(response: Response): Promise<T> {
  if (response.status === 401) throw new AuthError("Sessione scaduta. Accedi nuovamente.");
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw new Error(typeof payload?.detail === "string" ? payload.detail : "Operazione non riuscita. Riprova.");
  }
  return response.json();
}

export async function fetchMemberCards(): Promise<MemberCardsResponse> {
  return readResponse(await apiFetch("/api/member/cards", { cache: "no-store" }));
}

export async function selectMemberCard(memberId: number): Promise<void> {
  await readResponse(await apiFetch(`/api/member/cards/${memberId}/select`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: "{}",
  }));
}

export async function requestMemberCardLink(input: { org_slug: string; card_number: string; email: string }): Promise<void> {
  await readResponse(await apiFetch("/api/member/cards/link/email", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  }));
}

export async function confirmMemberCardLink(token: string): Promise<void> {
  await readResponse(await apiFetch("/api/member/cards/link/confirm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  }));
}

export function memberCardLinkToken(hash: string): string | null {
  const token = new URLSearchParams(hash.slice(1)).get("collega");
  return token && /^[\w.-]{20,1024}$/.test(token) ? token : null;
}

/** Recreate every club-specific view after changing the server session. */
export function openSelectedMemberCard(): void {
  window.location.assign("/dashboard");
}
