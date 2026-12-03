export interface PasswordCheck {
  ok: boolean;
  errors: string[];
}

export function checkPassword(pw: string): PasswordCheck {
  const errors: string[] = [];
  if (pw.length < 12) errors.push("At least 12 characters");
  if (!/[A-Z]/.test(pw)) errors.push("An uppercase letter");
  if (!/[a-z]/.test(pw)) errors.push("A lowercase letter");
  if (!/[0-9]/.test(pw)) errors.push("A number");
  if (!/[^A-Za-z0-9]/.test(pw)) errors.push("A symbol");
  return { ok: errors.length === 0, errors };
}