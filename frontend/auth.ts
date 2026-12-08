import NextAuth from "next-auth"
import Google from "next-auth/providers/google"
import Credentials from "next-auth/providers/credentials"
import "next-auth/jwt"

declare module "next-auth" {
  interface Session {
    user: { id: string; email: string; name: string; image?: string }
    accessToken?: string
    tier?: string
  }
  interface User {
    accessToken?: string
    tier?: string
  }
}

declare module "next-auth/jwt" {
  interface JWT {
    id?: string
    accessToken?: string
    tier?: string
  }
}

export const { handlers, signIn, signOut, auth } = NextAuth({
  providers: [
    Google,
    Credentials({
      credentials: {
        email: { label: "Email", type: "email" },
        password: { label: "Password", type: "password" },
      },
      async authorize(credentials) {
        const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/auth/session`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            provider: "credentials",
            email: credentials.email,
            password: credentials.password,
          }),
        })
        if (!res.ok) return null
        const data = await res.json()
        return {
          id: data.user.id,
          email: data.user.email,
          name: data.user.name,
          image: data.user.avatar_url,
          accessToken: data.access_token,
          tier: data.user.tier,
        }
      },
    }),
  ],
  callbacks: {
    async signIn({ user, account }) {
      if (account?.provider === "google") {
        const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/auth/session`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          // Send the signed token, not our own claims about who this is.
          // The API derives the account from its verified contents.
          body: JSON.stringify({
            provider: "google",
            id_token: account.id_token,
          }),
        })
        if (!res.ok) return false
        const data = await res.json()
        user.id = data.user.id
        user.accessToken = data.access_token
        user.tier = data.user.tier
      }
      return true
    },
    jwt({ token, user }) {
      if (user) {
        token.id = user.id
        token.accessToken = user.accessToken
        token.tier = user.tier
      }
      return token
    },
    session({ session, token }) {
      session.user.id = token.id as string
      session.accessToken = token.accessToken
      session.tier = token.tier
      return session
    },
  },
  pages: {
    signIn: "/login",
  },
})
