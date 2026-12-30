import { problem } from "@/lib/bff";
import { config } from "@/lib/config";
import { logoutUrl } from "@/lib/oidc";
import { sameOrigin } from "@/lib/routes";
import { begin, userSession } from "@/lib/session";

const LOCAL = /^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/;

/** Demo login: any user number, no proof. It only works on the developer's own machine. */
export async function POST(request: Request) {
  if (!sameOrigin(request.headers, config.siteUrl)) return problem(403, "forbidden");
  if (config.authMode !== "demo") return problem(404, "not_found");
  const host = config.siteUrl ? new URL(config.siteUrl).host : (request.headers.get("host") ?? "");
  if (!LOCAL.test(host)) return problem(403, "demo_login_is_local");
  const body: unknown = await request.json().catch(() => null);
  const userId = (body as { userId?: unknown } | null)?.userId;
  if (typeof userId !== "string" || !/^[A-Za-z0-9-]{3,40}$/.test(userId)) return problem(422, "validation_failed");
  await begin(await userSession(), { userId });
  return Response.json({ ok: true });
}

export async function DELETE(request: Request) {
  if (!sameOrigin(request.headers, config.siteUrl)) return problem(403, "forbidden");
  (await userSession()).destroy();
  return Response.json({ next: config.authMode === "oidc" ? await logoutUrl() : "/login" });
}
