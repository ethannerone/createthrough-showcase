// Liveness endpoint for the ALB target group / container healthcheck.
export const dynamic = "force-dynamic"

export function GET() {
  return Response.json({ status: "ok" })
}
