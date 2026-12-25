// Fingerprint or face check in the browser (WebAuthn). The server sends the options as JSON.
import { Json } from "./api";

const bytes = (text: string) =>
  Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const text = (buffer: ArrayBuffer) =>
  btoa(String.fromCharCode(...new Uint8Array(buffer))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const ids = (list: Json[] = []) => list.map((c) => ({ ...c, id: bytes(c.id) }));

/** Whether this browser made a key before; the server cannot know which device it is talking to. */
const mark = (options: Json) => `tl-key:${options.user.name}`;
const seen = (key: string) => {
  try { return localStorage.getItem(key); } catch { return null; }
};
const remember = (key: string, id: string) => {
  try { localStorage.setItem(key, id); } catch { /* private window: a new key next time */ }
};

export const biometricSupported = () => typeof window.PublicKeyCredential === "function";

async function use(options: Json) {
  const found = await navigator.credentials.get({
    publicKey: { ...options, challenge: bytes(options.challenge), allowCredentials: ids(options.allowCredentials) },
  }) as PublicKeyCredential;
  const r = found.response as AuthenticatorAssertionResponse;
  return {
    id: found.id, rawId: found.id, type: found.type,
    response: { clientDataJSON: text(r.clientDataJSON), authenticatorData: text(r.authenticatorData), signature: text(r.signature) },
  };
}

async function create(options: Json) {
  const made = await navigator.credentials.create({
    publicKey: {
      ...options, challenge: bytes(options.challenge),
      user: { ...options.user, id: bytes(options.user.id) },
      excludeCredentials: ids(options.excludeCredentials),
    },
  }) as PublicKeyCredential;
  const r = made.response as AuthenticatorAttestationResponse;
  return {
    id: made.id, rawId: made.id, type: made.type,
    response: { clientDataJSON: text(r.clientDataJSON), attestationObject: text(r.attestationObject), transports: r.getTransports?.() ?? [] },
  };
}

/** Uses this device's key, or makes one the first time. Throws when the person cancels. */
export async function checkBiometric(step: { web_create: Json; web_get?: Json }): Promise<Json> {
  const key = mark(step.web_create);
  const known = seen(key);
  if (step.web_get && step.web_get.allowCredentials.some((c: Json) => c.id === known)) return use(step.web_get);
  try {
    const made = await create(step.web_create);
    remember(key, made.id);
    return made;
  } catch (error) {
    // The device already holds a key for this account
    if (step.web_get && error instanceof DOMException && error.name === "InvalidStateError") {
      const used = await use(step.web_get);
      remember(key, used.id);
      return used;
    }
    throw error;
  }
}
