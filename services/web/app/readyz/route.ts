export const dynamic = "force-dynamic";

/** Readiness: the storefront can render without its backends (it degrades), so ready once it serves. */
export function GET() {
  return Response.json({ status: "ready" });
}
