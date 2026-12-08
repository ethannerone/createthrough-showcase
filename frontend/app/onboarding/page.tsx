import { auth } from "@/auth"
import { redirect } from "next/navigation"
import OnboardingWizard from "@/components/OnboardingWizard"

export default async function OnboardingPage() {
  const session = await auth()
  if (!session) redirect("/login")
  return <OnboardingWizard />
}
