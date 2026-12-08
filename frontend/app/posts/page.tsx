import { auth } from "@/auth"
import { redirect } from "next/navigation"
import { apiRequest } from "@/lib/api"
import Link from "next/link"
import Image from "next/image"

interface Post {
  id: string
  platform: string
  platform_post_id: string | null
  title: string | null
  content: string | null
  post_type: string
  published_at: string
  url: string | null
  thumbnail_url: string | null
  view_count: number | null
  like_count: number | null
  comment_count: number | null
}

interface PostsPage {
  posts: Post[]
  total: number
  page: number
  pages: number
}

const PLATFORM_LABELS: Record<string, string> = {
  youtube: "YouTube",
  instagram: "Instagram",
  linkedin: "LinkedIn",
}

const TYPE_COLORS: Record<string, string> = {
  video: "bg-red-100 text-red-700",
  reel: "bg-purple-100 text-purple-700",
  image: "bg-pink-100 text-pink-700",
  carousel: "bg-orange-100 text-orange-700",
  text: "bg-blue-100 text-blue-700",
  article: "bg-green-100 text-green-700",
}

export default async function PostsPage({
  searchParams,
}: {
  searchParams: Promise<{ platform?: string; page?: string; topic_id?: string }>
}) {
  const session = await auth()
  if (!session) redirect("/login")

  const params = await searchParams
  const platform = params.platform || ""
  const topic_id = params.topic_id || ""
  const page = parseInt(params.page || "1", 10)

  const token = session.accessToken as string
  const qs = new URLSearchParams({ page: String(page), limit: "20" })
  if (platform) qs.set("platform", platform)
  if (topic_id) qs.set("topic_id", topic_id)

  let data: PostsPage = { posts: [], total: 0, page: 1, pages: 1 }
  try {
    data = await apiRequest<PostsPage>(`/posts?${qs}`, token)
  } catch {}

  const platforms = ["", "youtube", "instagram", "linkedin"]

  return (
    <div className="max-w-4xl mx-auto space-y-6 py-8">
      <h1 className="text-2xl font-bold">Posts</h1>

      <div className="flex gap-2 flex-wrap">
        {platforms.map((p) => (
          <Link
            key={p}
            href={p ? `/posts?platform=${p}` : "/posts"}
            className={`px-4 py-1.5 rounded-full text-sm border ${
              platform === p && !topic_id ? "bg-green-600 text-white border-green-600" : "hover:bg-green-50"
            }`}
          >
            {p ? PLATFORM_LABELS[p] : "All"}
          </Link>
        ))}
      </div>

      {topic_id && (
        <div className="flex items-center gap-2 text-sm">
          <span className="text-gray-500">Filtered by topic</span>
          <Link href="/posts" className="text-xs underline text-gray-400 hover:text-black">Clear</Link>
        </div>
      )}

      {data.total === 0 ? (
        <div className="text-center py-16 text-gray-400">
          <p>No posts yet.</p>
          <Link href="/connections" className="text-black underline text-sm mt-2 inline-block">
            Connect a platform to get started
          </Link>
        </div>
      ) : (
        <>
          <p className="text-sm text-gray-500">{data.total} posts</p>
          <div className="space-y-3">
            {data.posts.map((post) => (
              <div key={post.id} className="border rounded-xl p-4 flex gap-4">
                {post.thumbnail_url && (
                  <Image
                    src={post.thumbnail_url}
                    alt=""
                    width={80}
                    height={56}
                    className="rounded object-cover flex-shrink-0"
                  />
                )}
                <div className="flex-1 min-w-0 space-y-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-xs text-gray-400">{PLATFORM_LABELS[post.platform]}</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${TYPE_COLORS[post.post_type] || "bg-gray-100 text-gray-600"}`}>
                      {post.post_type}
                    </span>
                    <span className="text-xs text-gray-400 ml-auto">
                      {new Date(post.published_at).toLocaleDateString()}
                    </span>
                  </div>
                  {post.title && <p className="font-medium text-sm truncate">{post.title}</p>}
                  {post.content && (
                    <p className="text-sm text-gray-500 line-clamp-2">{post.content}</p>
                  )}
                  {post.url && (
                    <a href={post.url} target="_blank" rel="noopener" className="text-xs text-blue-600 hover:underline">
                      View post ↗
                    </a>
                  )}
                  {(post.platform === "youtube" || post.platform === "instagram") &&
                    (post.view_count !== null || post.like_count !== null) && (
                      <div className="flex gap-3 text-xs text-gray-400 pt-0.5">
                        {post.view_count !== null && <span>👁 {post.view_count.toLocaleString()}</span>}
                        {post.like_count !== null && <span>❤ {post.like_count.toLocaleString()}</span>}
                        {post.comment_count !== null && <span>💬 {post.comment_count.toLocaleString()}</span>}
                      </div>
                    )}
                </div>
              </div>
            ))}
          </div>

          {data.pages > 1 && (
            <div className="flex gap-2 justify-center pt-4">
              {page > 1 && (
                <Link
                  href={`/posts?${new URLSearchParams({ ...(platform ? { platform } : {}), ...(topic_id ? { topic_id } : {}), page: String(page - 1) })}`}
                  className="px-4 py-2 border rounded-lg hover:bg-gray-50 text-sm"
                >
                  Previous
                </Link>
              )}
              <span className="px-4 py-2 text-sm text-gray-500">
                Page {page} of {data.pages}
              </span>
              {page < data.pages && (
                <Link
                  href={`/posts?${new URLSearchParams({ ...(platform ? { platform } : {}), ...(topic_id ? { topic_id } : {}), page: String(page + 1) })}`}
                  className="px-4 py-2 border rounded-lg hover:bg-gray-50 text-sm"
                >
                  Next
                </Link>
              )}
            </div>
          )}
        </>
      )}
    </div>
  )
}
