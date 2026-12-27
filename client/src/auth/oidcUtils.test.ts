import { describe, it, expect } from "vitest";
import { isSilentRenewIframe, renewStateOf } from "./oidcUtils";

describe("isSilentRenewIframe", () => {
  it("returns false in the top-level window", () => {
    // jsdom tests run in the top window
    expect(isSilentRenewIframe()).toBe(false);
  });
});

describe("renewStateOf", () => {
  it("returns an empty object for undefined users", () => {
    expect(renewStateOf(undefined)).toEqual({});
  });

  it("returns an empty object when state is not an object", () => {
    expect(renewStateOf({ state: "str" } as never)).toEqual({});
  });

  it("extracts the returnTo path from sign-in state", () => {
    expect(renewStateOf({ state: { returnTo: "/notes" } } as never)).toEqual({
      returnTo: "/notes",
    });
  });
});
