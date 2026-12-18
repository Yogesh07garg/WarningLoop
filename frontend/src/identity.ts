const login = import.meta.env.VITE_COGNITO_LOGIN;
const client = import.meta.env.VITE_CLIENT_ID;
const origin = import.meta.env.VITE_API_ORIGIN;
export const hosted = Boolean(login || client || origin);
export const api = (origin || "") + "/api/v1/";
const redirect = location.origin + "/";
function validate() {
  if (
    !login ||
    !client ||
    !origin ||
    !/^https:\/\/[a-z0-9-]+\.auth\.ap-south-1\.amazoncognito\.com$/.test(
      login,
    ) ||
    !/^https:\/\/[a-z0-9]+\.execute-api\.ap-south-1\.amazonaws\.com$/.test(
      origin,
    ) ||
    location.protocol !== "https:"
  )
    throw Error("Incomplete hosted login configuration");
}
const encode = (bytes: Uint8Array) =>
  btoa(String.fromCharCode(...bytes))
    .replaceAll("+", "-")
    .replaceAll("/", "_")
    .replaceAll("=", "");
export async function signIn() {
  validate();
  const state = crypto.randomUUID();
  const verifier = encode(crypto.getRandomValues(new Uint8Array(48)));
  const code_challenge = encode(
    new Uint8Array(
      await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)),
    ),
  );
  sessionStorage.setItem(
    "pkce",
    JSON.stringify({ state, verifier, until: Date.now() + 600000 }),
  );
  location.assign(
    login +
      "/oauth2/authorize?" +
      new URLSearchParams({
        client_id: client,
        redirect_uri: redirect,
        response_type: "code",
        scope: "openid",
        state,
        code_challenge,
        code_challenge_method: "S256",
      }),
  );
}
export function signOut() {
  validate();
  location.assign(
    login +
      "/logout?" +
      new URLSearchParams({ client_id: client, logout_uri: redirect }),
  );
}
export async function callback() {
  validate();
  const query = new URLSearchParams(location.search);
  if (!query.has("code") && !query.has("error")) return;
  history.replaceState(null, "", "/");
  const saved = JSON.parse(sessionStorage.getItem("pkce") || "null");
  sessionStorage.removeItem("pkce");
  if (
    !saved ||
    !query.get("code") ||
    query.get("state") !== saved.state ||
    saved.until < Date.now()
  )
    throw Error("Sign-in was cancelled or expired");
  const r = await fetch(login + "/oauth2/token", {
    method: "POST",
    body: new URLSearchParams({
      client_id: client,
      grant_type: "authorization_code",
      redirect_uri: redirect,
      code: query.get("code")!,
      code_verifier: saved.verifier,
    }),
  });
  if (!r.ok) throw Error("Unable to verify sign-in");
  const { access_token: token, expires_in } = await r.json();
  if (!token || !(Number(expires_in) > 0))
    throw Error("Sign in again to verify the session.");
  const until = Date.now() + Math.min(3600, Number(expires_in)) * 1000;
  const profile = await fetch(api + "inbox", {
    headers: { Authorization: "Bearer " + token },
  });
  if (!profile.ok) throw Error("This account is not assigned to the drill");
  const { data, storageScope } = await profile.json();
  if (!/^[a-f0-9]{64}$/.test(storageScope))
    throw Error("Missing private storage scope. Sign in again.");
  sessionStorage.setItem("drillUntil", String(until));
  sessionStorage.setItem("drillScope", storageScope);
  sessionStorage.setItem("drillRole", data.role);
  sessionStorage.setItem("drillToken", token);
  return token as string;
}
