const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const PHONE_REGEX = /^\+?[0-9\s\-()]{7,20}$/;
const POSTAL_REGEX = /^[A-Za-z0-9\s-]{3,16}$/;

export function validateEmail(value: string): string | null {
  const cleaned = value.trim();
  if (!cleaned) return "Email address is required.";
  if (!EMAIL_REGEX.test(cleaned)) return "Enter a valid email address.";
  return null;
}

export function validateOptionalPhone(value: string): string | null {
  const cleaned = value.trim();
  if (!cleaned) return null;
  if (!PHONE_REGEX.test(cleaned)) {
    return "Enter a valid phone number (7–20 characters, optional leading +).";
  }
  const digits = cleaned.replace(/\D/g, "");
  if (digits.length < 7 || digits.length > 15) {
    return "Phone number must contain between 7 and 15 digits.";
  }
  return null;
}

export function validateOptionalPostalCode(value: string): string | null {
  const cleaned = value.trim();
  if (!cleaned) return null;
  if (!POSTAL_REGEX.test(cleaned)) {
    return "Postal code must be 3–16 alphanumeric characters.";
  }
  return null;
}

export function validatePastOrTodayDate(value: string, label = "Date"): string | null {
  if (!value) return null;
  const dt = new Date(value);
  if (Number.isNaN(dt.getTime())) return `${label} is invalid.`;
  const today = new Date();
  today.setHours(23, 59, 59, 999);
  if (dt > today) return `${label} cannot be in the future.`;
  return null;
}

export function validateDateTimeWindow(startValue: string, endValue: string): string | null {
  if (!startValue || !endValue) return "Start and end timestamps are required.";
  const s = new Date(startValue);
  const e = new Date(endValue);
  if (Number.isNaN(s.getTime()) || Number.isNaN(e.getTime())) {
    return "Invalid start or end timestamp.";
  }
  if (e <= s) {
    return "End date and time must be strictly after start date and time.";
  }
  return null;
}
