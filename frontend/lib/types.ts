// Shared API response shapes used across server actions and components.

export interface ApiUser {
  id: string
  email: string
  name: string
  tier: string
  avatar_url?: string
  cadence_goal_per_week: number
}

export interface Suggestion {
  title: string
  rationale: string
  suggested_platform: string
  suggested_topic: string
}

export interface Idea {
  id: string
  title: string
  body: string | null
  target_platform: string
  status: string
  topic_ids: string[]
}

export interface Topic {
  id: string
  name: string
  color: string | null
}
