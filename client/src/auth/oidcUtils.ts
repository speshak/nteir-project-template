import type { User } from "oidc-client-ts";

/** True while an oidc-client-ts silent renew runs in a hidden iframe. */
export function isSilentRenewIframe(win: Window = window): boolean {
  return win.self !== win.top;
}

/** Extracts the returnTo path stored in an OIDC sign-in state, if any. */
export function renewStateOf(user: User | undefined | null): { returnTo?: string } {
  const state = user?.state;
  return typeof state === "object" && state !== null ? (state as { returnTo?: string }) : {};
}
