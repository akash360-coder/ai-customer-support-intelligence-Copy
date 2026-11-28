import { describe, expect, it } from "vitest";
import axios from "axios";
import { getApiError } from "./api";

describe("API error handling", () => {
  it("maps network failures", () => {
    const error = new axios.AxiosError("Network Error");
    error.code = "ERR_NETWORK";
    expect(getApiError(error, "fallback")).toBe("Unable to reach the server.");
  });

  it("maps forbidden responses", () => {
    const error = new axios.AxiosError("Forbidden");
    error.response = { status: 403, data: { detail: "Forbidden" } } as never;
    expect(getApiError(error, "fallback")).toContain("permission");
  });

  it("uses backend validation detail", () => {
    const error = new axios.AxiosError("Validation");
    error.response = { status: 422, data: { detail: "Invalid request data" } } as never;
    expect(getApiError(error, "fallback")).toBe("Invalid request data");
  });
});
