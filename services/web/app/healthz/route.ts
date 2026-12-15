export const dynamic = "force-dynamic";

/** Liveness: the Node process is up. Never checks dependencies. */
export function GET() {
  return Response.json({ status: "ok" });
}
