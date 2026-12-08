// Shared handling for answers from the backend that aren't what a screen
// expects, so a failed request shows a message instead of doing nothing.

// fetch rejects when there's no answer at all: no connection, the server is
// down, or the address is wrong
export const NETWORK_ERROR = "Couldn't reach the server. Check your connection and try again.";

// The server answered, but not with an error the app can show
export const SERVER_ERROR = "Something went wrong on the server. Please try again.";

// Reads a response body as a JSON object. Not every answer is one: a crash or
// a proxy can send an HTML page, which made response.json() throw, and the
// sign-in token checks answer {"msg": ...} without an "error". Either way the
// result always has an error message when the request failed, so screens can
// keep checking result.error.
export async function readJson(response: Response): Promise<Record<string, any>> {
  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    // Not JSON; handled below
  }
  const isObject = body !== null && typeof body === "object" && !Array.isArray(body);
  if (response.ok) return isObject ? body as Record<string, any> : { error: SERVER_ERROR };
  const result = isObject ? body as Record<string, any> : {};
  return typeof result.error === "string" && result.error ? result : { ...result, error: SERVER_ERROR };
}
