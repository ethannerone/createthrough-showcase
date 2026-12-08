interface Props {
  activeThisMonth: number
  onCadence: number
  goneQuiet: number
  totalPostsThisQuarter: number
}

export default function TeamStatsBar({ activeThisMonth, onCadence, goneQuiet, totalPostsThisQuarter }: Props) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
      <Tile label="Active this month" value={String(activeThisMonth)} />
      <Tile label="On cadence" value={String(onCadence)} className="text-green-600" />
      <Tile label="Gone quiet" value={String(goneQuiet)} className={goneQuiet > 0 ? "text-red-500" : undefined} />
      <Tile label="Posts this quarter" value={String(totalPostsThisQuarter)} />
    </div>
  )
}

function Tile({ label, value, className }: { label: string; value: string; className?: string }) {
  return (
    <div className="border rounded-xl p-4 space-y-1">
      <p className="text-xs text-gray-400 uppercase tracking-wide">{label}</p>
      <p className={`text-2xl font-bold ${className ?? ""}`}>{value}</p>
    </div>
  )
}
