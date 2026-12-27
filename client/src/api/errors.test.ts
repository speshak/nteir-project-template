import { describe, it, expect } from "vitest";
import { ApiError } from "./errors";

describe("ApiError", () => {
  it("stores the message", () => {
    const error = new ApiError("Not found", 404);
    expect(error.message).toBe("Not found");
  });

  it("stores the HTTP status code", () => {
    const error = new ApiError("Unauthorized", 401);
    expect(error.status).toBe(401);
  });

  it("has the name ApiError", () => {
    const error = new ApiError("Server error", 500);
    expect(error.name).toBe("ApiError");
  });

  it("is an instance of Error", () => {
    const error = new ApiError("Bad request", 400);
    expect(error).toBeInstanceOf(Error);
  });

  it("is an instance of ApiError", () => {
    const error = new ApiError("Forbidden", 403);
    expect(error).toBeInstanceOf(ApiError);
  });
});
