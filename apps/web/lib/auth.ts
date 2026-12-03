import { betterAuth } from "better-auth";
import { APIError, createAuthMiddleware } from "better-auth/api";
import { jwt } from "better-auth/plugins";
import { Pool } from "pg";

const BASE_URL = process.env.BETTER_AUTH_URL || "http://localhost:3000";

function passwordIssue(pw: unknown): string | null {
  if (typeof pw !== "string") return "Password is required";
  if (pw.length < 12) return "Password must be at least 12 characters";
  if (!/[A-Z]/.test(pw)) return "Password needs an uppercase letter";
  if (!/[a-z]/.test(pw)) return "Password needs a lowercase letter";
  if (!/[0-9]/.test(pw)) return "Password needs a number";
  if (!/[^A-Za-z0-9]/.test(pw)) return "Password needs a symbol";
  return null;
}

export const auth = betterAuth({
  secret: process.env.BETTER_AUTH_SECRET!,
  baseURL: BASE_URL,
  database: new Pool({ connectionString: process.env.DATABASE_URL }),
  emailAndPassword: {
    enabled: true,
    minPasswordLength: 12,
    disableSignUp: process.env.AUTH_ALLOW_SIGNUP !== "true",
  },
  plugins: [
    jwt({ jwt: { issuer: BASE_URL, audience: "patchpilot-api", expirationTime: "15m" } }),
  ],
  session: { expiresIn: 60 * 60 * 24 * 7 },
  telemetry: { enabled: false },
  rateLimit: { enabled: true, window: 300, max: 10 },
  hooks: {
    before: createAuthMiddleware(async (ctx) => {
      if (ctx.path === "/sign-up/email" || ctx.path === "/reset-password") {
        const issue = passwordIssue((ctx.body as { password?: unknown } | undefined)?.password);
        if (issue) throw new APIError(400, { message: issue, code: "PASSWORD_POLICY" });
      }
    }),
  },
});