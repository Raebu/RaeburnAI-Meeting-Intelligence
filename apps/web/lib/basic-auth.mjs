// HTTP Basic check for the approval dashboard. Fails closed in production.
export function authorise(header, password, production) {
  if (!password) return production ? 503 : 200;
  const [scheme, encoded] = (header || "").split(" ");
  if (scheme?.toLowerCase() !== "basic" || !encoded) return 401;
  let decoded;
  try {
    decoded = atob(encoded);
  } catch {
    return 401;
  }
  const supplied = decoded.slice(decoded.indexOf(":") + 1);
  let diff = supplied.length ^ password.length;
  for (let i = 0; i < password.length; i++) diff |= password.charCodeAt(i) ^ supplied.charCodeAt(i);
  return diff === 0 ? 200 : 401;
}
