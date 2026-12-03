"use client";
import {
  ResponsiveContainer, AreaChart, Area, BarChart, Bar, XAxis, YAxis, Tooltip as RTooltip, CartesianGrid,
} from "recharts";
import { formatUsd } from "../../lib/format";
import type { UsageDay, UsageModel } from "../../lib/api/types";

const axis = { stroke: "#5b6474", fontSize: 11 } as const;

export function SpendChart({ days }: { days: UsageDay[] }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <AreaChart data={days} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="spend" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#f5b04c" stopOpacity={0.4} />
            <stop offset="100%" stopColor="#f5b04c" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#1f2937" vertical={false} />
        <XAxis dataKey="date" tick={axis} tickLine={false} axisLine={false} minTickGap={24} />
        <YAxis tick={axis} tickLine={false} axisLine={false} width={48} tickFormatter={(v) => `$${v}`} />
        <RTooltip contentStyle={{ background: "#11161f", border: "1px solid #1f2937", borderRadius: 8, fontSize: 12 }} labelStyle={{ color: "#8b94a7" }} formatter={(v) => formatUsd(Number(v ?? 0))} />
        <Area type="monotone" dataKey="cost_usd" stroke="#f5b04c" strokeWidth={2} fill="url(#spend)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function TokensChart({ models }: { models: UsageModel[] }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={models} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
        <CartesianGrid stroke="#1f2937" vertical={false} />
        <XAxis dataKey="model" tick={axis} tickLine={false} axisLine={false} />
        <YAxis tick={axis} tickLine={false} axisLine={false} width={48} />
        <RTooltip contentStyle={{ background: "#11161f", border: "1px solid #1f2937", borderRadius: 8, fontSize: 12 }} labelStyle={{ color: "#8b94a7" }} />
        <Bar dataKey="tokens" fill="#60a5fa" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}