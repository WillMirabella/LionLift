import { router } from "expo-router";

// Keeps the sign-in token from /api/auth/login or /api/auth/set-password and
// sends it with every request to the backend, so the routes that need a
// login (#44) work without each screen adding the header itself.
//
// On web the token is also saved in the browser, so a page reload stays
// signed in. On a phone it lives in memory, so closing the app signs out.

const API_URL = process.env.EXPO_PUBLIC_API_URL ?? "";
const STORAGE_KEY = "lionlift.token";

// Browser storage, or null on a phone or when the browser blocks it
function browserStorage(): Storage | null {
  try {
    return (globalThis as { localStorage?: Storage }).localStorage ?? null;
  } catch {
    return null;
  }
}

function readSaved(): string | null {
  try {
    return browserStorage()?.getItem(STORAGE_KEY) ?? null;
  } catch {
    return null;
  }
}

let token: string | null = readSaved();

export function getToken(): string | null {
  return token;
}

export function isSignedIn(): boolean {
  return token !== null;
}

export function setToken(value: string) {
  token = value;
  try {
    browserStorage()?.setItem(STORAGE_KEY, value);
  } catch {
    // Saving is only a convenience; the token is still kept in memory
  }
}

export function clearToken() {
  token = null;
  try {
    browserStorage()?.removeItem(STORAGE_KEY);
  } catch {
    // Nothing saved to remove
  }
}

// Forgets the token and goes back to the sign-in screen. A sign out button
// should call this so the protected screens can't be reopened afterwards.
export function signOut() {
  clearToken();
  router.replace("/sign-in");
}

// The address a fetch call is going to, or "" if it can't be read
function urlOf(input: RequestInfo | URL): string {
  if (typeof input === "string") return input;
  if (input instanceof URL) return input.href;
  return (input as Request).url ?? "";
}

let installed = false;

// Wraps fetch once, at app start. Requests to the backend get the
// Authorization header when signed in (unless the caller set their own).
// A 401 from the backend means the token is missing or no longer valid,
// so the user is signed out and sent to sign in.
export function installAuthFetch() {
  if (installed || !API_URL) return;
  installed = true;
  const plainFetch = globalThis.fetch.bind(globalThis);

  globalThis.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    if (!urlOf(input).startsWith(API_URL)) {
      return plainFetch(input, init);
    }

    const headers = new Headers(init?.headers);
    if (token && !headers.has("Authorization")) {
      headers.set("Authorization", `Bearer ${token}`);
    }
    const response = await plainFetch(input, { ...init, headers });

    // Sign-in itself answers 400 for a wrong password, so a 401 is always
    // about the token
    if (response.status === 401 && token) {
      signOut();
    }
    return response;
  };
}
