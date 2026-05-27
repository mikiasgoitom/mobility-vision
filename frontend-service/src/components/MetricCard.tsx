type MetricCardProps = {
  label: string;
  value: number;
  accent: "tide" | "algae" | "ember";
};

const accentClasses: Record<MetricCardProps["accent"], string> = {
  tide: "bg-tide/15 border-tide/40",
  algae: "bg-algae/15 border-algae/40",
  ember: "bg-ember/15 border-ember/40",
};

export default function MetricCard({ label, value, accent }: MetricCardProps) {
  return (
    <article
      className={`rounded-2xl border p-4 shadow-panel ${accentClasses[accent]}`}
    >
      <p className="text-xs uppercase tracking-[0.2em] text-ink/70">{label}</p>
      <p className="mt-2 text-3xl font-semibold text-ink">
        {value.toLocaleString()}
      </p>
    </article>
  );
}
