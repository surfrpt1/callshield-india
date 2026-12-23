/** Client-side Indian phone number normalizer for instant UI & offline feedback. */

export interface ClientNormalizedPhone {
  normalizedNumber: string;
  displayNumber: string;
  numberType: string;
  valid: boolean;
  error?: string;
}

export function normalizeIndianNumberClient(raw: string): ClientNormalizedPhone {
  const trimmed = raw.trim();
  if (!trimmed) {
    return { normalizedNumber: "", displayNumber: "", numberType: "unknown", valid: false, error: "Enter a phone number." };
  }
  const cleaned = trimmed.replace(/[\s\-().]+/g, "");
  const hasPlus = cleaned.startsWith("+");
  const digits = hasPlus ? cleaned.slice(1) : cleaned;
  if (!/^\d+$/.test(digits)) {
    return { normalizedNumber: "", displayNumber: "", numberType: "unknown", valid: false, error: "Digits and standard separators only." };
  }

  let national = digits;
  if (digits.startsWith("0091") && digits.length >= 14) national = digits.slice(4);
  else if (hasPlus && digits.startsWith("91") && digits.length >= 12) national = digits.slice(2);
  else if (!hasPlus && digits.startsWith("91") && digits.length === 12) national = digits.slice(2);
  else if (digits.startsWith("0") && digits.length === 11) national = digits.slice(1);

  if (national.startsWith("0") && national.length === 11) national = national.slice(1);

  if (national.length === 10 && national.startsWith("140")) {
    return {
      normalizedNumber: `+91${national}`,
      displayNumber: `+91 ${national.slice(0, 3)} ${national.slice(3, 6)} ${national.slice(6)}`,
      numberType: "telemarketer_140",
      valid: true,
    };
  }
  if (national.length === 10 && (national.startsWith("1600") || national.startsWith("1601"))) {
    return {
      normalizedNumber: `+91${national}`,
      displayNumber: `+91 ${national.slice(0, 4)} ${national.slice(4, 7)} ${national.slice(7)}`,
      numberType: national.startsWith("1600") ? "service_1600" : "service_1601",
      valid: true,
    };
  }
  if (national.startsWith("1800") && (national.length === 10 || national.length === 11)) {
    return {
      normalizedNumber: `+91${national}`,
      displayNumber: `${national.slice(0, 4)}-${national.slice(4, 7)}-${national.slice(7)}`,
      numberType: "toll_free",
      valid: true,
    };
  }
  if (national.length === 10 && /^[6-9]/.test(national)) {
    return {
      normalizedNumber: `+91${national}`,
      displayNumber: `+91 ${national.slice(0, 5)} ${national.slice(5)}`,
      numberType: "mobile",
      valid: true,
    };
  }
  if (national.length === 10 && /^[1-5]/.test(national)) {
    return {
      normalizedNumber: `+91${national}`,
      displayNumber: `+91 ${national.slice(0, 3)} ${national.slice(3, 6)} ${national.slice(6)}`,
      numberType: "landline",
      valid: true,
    };
  }

  return {
    normalizedNumber: "",
    displayNumber: "",
    numberType: "unknown",
    valid: false,
    error: "Enter a valid Indian 10-digit mobile, STD landline, 140/1600/1601, or 1800 number.",
  };
}
