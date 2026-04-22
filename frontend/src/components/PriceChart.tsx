"use client";

import { useEffect, useState } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from "recharts";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost";

const COLORS = ["#0d9488", "#6366f1", "#f59e0b", "#ef4444", "#8b5cf6"];

interface HistoryLine {
  pharmacy_id: string;
  pharmacy_name?: string;
  points: { date: string; avg_price: number }[];
}

export default function PriceChart({ drugId, ceilingPrice }: { drugId: string; ceilingPrice?: number | null }) {
  const [data, setData] = useState<HistoryLine[]>([]);
  const [days, setDays] = useState(30);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetch(`${API}/api/v1/drugs/${drugId}/history?days=${days}`)
      .then(r => r.ok ? r.json() : { history: [] })
      .then(d => setData(d.history || []))
      .catch(() => setData([]))
      .finally(() => setLoading(false));
  }, [drugId, days]);

  if (loading || data.length === 0) return null;

  // Merge all points into a unified timeline
  const allDates = Array.from(new Set(data.flatMap(l => l.points.map(p => p.date)))).sort();
  const chartData = allDates.map(date => {
    const row: Record<string, string | number> = { date: new Date(date).toLocaleDateString("en-IN", { day: "numeric", month: "short" }) };
    data.forEach((line, i) => {
      const pt = line.points.find(p => p.date === date);
      if (pt) row[`p${i}`] = pt.avg_price;
    });
    return row;
  });

  return (
    <div className="bg-white dark:bg-gray-900 rounded-xl border border-gray-200 dark:border-gray-800 p-6 mb-4">
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Price History</h2>
        <div className="flex gap-1">
          {[7, 30, 90].map(d => (
            <button
              key={d}
              onClick={() => setDays(d)}
              className={`px-3 py-1 text-xs rounded-full ${
                days === d ? "bg-teal-600 text-white" : "bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400"
              }`}
            >
              {d}d
            </button>
          ))}
        </div>
      </div>
      <ResponsiveContainer width="100%" height={200}>
        <LineChart data={chartData}>
          <XAxis dataKey="date" tick={{ fontSize: 11 }} />
          <YAxis tick={{ fontSize: 11 }} tickFormatter={v => `₹${v}`} />
          <Tooltip formatter={(v) => `₹${Number(v).toFixed(2)}`} />
          {ceilingPrice && (
            <ReferenceLine y={ceilingPrice} stroke="#ef4444" strokeDasharray="5 5" label={{ value: `NPPA ₹${ceilingPrice}`, fontSize: 10, fill: "#ef4444" }} />
          )}
          {data.map((line, i) => (
            <Line key={i} type="monotone" dataKey={`p${i}`} stroke={COLORS[i % COLORS.length]} dot={false} strokeWidth={2} name={line.pharmacy_name || `Pharmacy ${i + 1}`} />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
