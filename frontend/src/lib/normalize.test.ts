import { describe, expect, it } from "vitest";
import { normalizeIndianNumberClient } from "./normalize";

describe("normalizeIndianNumberClient", () => {
  it("normalizes 10-digit mobile numbers with or without +91 or 0", () => {
    expect(normalizeIndianNumberClient("9876543210").normalizedNumber).toBe("+919876543210");
    expect(normalizeIndianNumberClient("+91 98765-43210").displayNumber).toBe("+91 98765 43210");
    expect(normalizeIndianNumberClient("09876543210").numberType).toBe("mobile");
  });

  it("classifies TRAI 140, 1600, and 1601 series accurately", () => {
    expect(normalizeIndianNumberClient("1409876543").numberType).toBe("telemarketer_140");
    expect(normalizeIndianNumberClient("1600123456").numberType).toBe("service_1600");
    expect(normalizeIndianNumberClient("1601123456").numberType).toBe("service_1601");
  });

  it("rejects invalid numbers", () => {
    expect(normalizeIndianNumberClient("1234").valid).toBe(false);
    expect(normalizeIndianNumberClient("not-a-number").valid).toBe(false);
  });
});
