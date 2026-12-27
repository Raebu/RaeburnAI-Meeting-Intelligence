import { NextResponse, type NextRequest } from "next/server";
import { authorise } from "./lib/basic-auth.mjs";

// The dashboard reads and approves with a server-held key, so it must ask who is there
// itself and not rely only on whatever sits in front of it.
export function middleware(request: NextRequest) {
  if (request.nextUrl.pathname === "/healthz") return new NextResponse("ok");
  const status = authorise(
    request.headers.get("authorization"),
    process.env.MEETING_WEB_PASSWORD,
    process.env.NODE_ENV === "production",
  );
  if (status === 200) return NextResponse.next();
  return new NextResponse(status === 401 ? "Sign in required" : "Access control is not configured", {
    status,
    headers: status === 401 ? { "WWW-Authenticate": "Basic realm=\"RaeburnAI Meeting\"" } : {},
  });
}

export const config = { matcher: ["/((?!_next/static|favicon.ico).*)"] };
