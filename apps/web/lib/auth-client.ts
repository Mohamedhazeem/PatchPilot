"use client";
import { createAuthClient } from "better-auth/react";
import { jwtClient } from "better-auth/client/plugins";

export const authClient = createAuthClient({
  plugins: [jwtClient()],
});

export const { signIn, signUp, signOut, useSession } = authClient;

export async function getToken(): Promise<string | null> {
  const res = await authClient.token();
  return (res as any)?.data?.token ?? null;
}