import { auth } from "@/auth"
import { NextResponse } from "next/server"

const proxyHandler = auth((req) => {
  const { pathname } = req.nextUrl
  const isAuthenticated = !!req.auth

  const protectedPaths = ["/dashboard", "/onboarding", "/settings"]
  const isProtected = protectedPaths.some((p) => pathname.startsWith(p))

  if (isProtected && !isAuthenticated) {
    return NextResponse.redirect(new URL("/login", req.url))
  }
  return NextResponse.next()
})

export const proxy = proxyHandler
export default proxyHandler

export const config = {
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico|u/).*)"],
}
