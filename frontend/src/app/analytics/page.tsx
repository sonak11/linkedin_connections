"use client";

import { useQuery } from "@tanstack/react-query";
import { getDashboardStats, getWeeklyTrend, getConversionFunnel } from "@/lib/api";
import type { DashboardStats } from "@/lib/types";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  Legend,
  FunnelChart,
  Funnel,
  LabelList,
} from "recharts";
import { TrendingUp, Target, Zap } from "lucide-react";

const COLORS = ["#6366f1", "#818cf8", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6"];

export default function AnalyticsPage() {
  const { data: stats } = useQuery<DashboardStats>({
    queryKey: ["dashboard-stats"],
    queryFn: getDashboardStats,
  });

  const { data: trend } = useQuery({
    queryKey: ["weekly-trend"],
    queryFn: getWeeklyTrend,
  });

  const { data: funnelData } = useQuery({
    queryKey: ["funnel"],
    queryFn: getConversionFunnel,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
        <p className="text-sm text-gray-500 mt-0.5">Recruiting performance metrics</p>
      </div>

      {/* Key Rates */}
      <div className="grid grid-cols-3 gap-4">
        <div className="card p-5">
          <div className="flex items-center gap-2 mb-3">
            <div className="w-8 h-8 bg-blue-50 rounded-lg flex items-center justify-center">
              <Zap className="w-4 h-4 text-blue-600" />
            </div>
            <h3 className="text-sm font-semibold text-gray-700">Connection Rate</h3>
          </div>
          <p className="text-3xl font-bold text-gray-900">{stats?.connection_acceptance_rate ?? 0}%</p>
          <p className="text-xs text-gray-400 mt-1">
            {stats?.total_connections_accepted ?? 0} accepted / {stats?.total_connections_sent ?? 0} sent
          </p>
          <div className="mt-3 h-1.5 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-blue-500 rounded-full"
              style={{ width: `${Math.min(stats?.connection_acceptance_rate ?? 0, 100)}%` }}
            />
          </div>
        </div>

        <div className="card p-5">
          <div className="flex items-center gap-2 mb-3">
            <div className="w-8 h-8 bg-green-50 rounded-lg flex items-center justify-center">
              <TrendingUp className="w-4 h-4 text-green-600" />
            </div>
            <h3 className="text-sm font-semibold text-gray-700">Interview Rate</h3>
          </div>
          <p className="text-3xl font-bold text-gray-900">{stats?.interview_conversion_rate ?? 0}%</p>
          <p className="text-xs text-gray-400 mt-1">
            {stats?.interviews_scheduled ?? 0} interviews from applications
          </p>
          <div className="mt-3 h-1.5 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-green-500 rounded-full"
              style={{ width: `${Math.min(stats?.interview_conversion_rate ?? 0, 100)}%` }}
            />
          </div>
        </div>

        <div className="card p-5">
          <div className="flex items-center gap-2 mb-3">
            <div className="w-8 h-8 bg-purple-50 rounded-lg flex items-center justify-center">
              <Target className="w-4 h-4 text-purple-600" />
            </div>
            <h3 className="text-sm font-semibold text-gray-700">Response Rate</h3>
          </div>
          <p className="text-3xl font-bold text-gray-900">{stats?.response_rate ?? 0}%</p>
          <p className="text-xs text-gray-400 mt-1">
            {stats?.total_responses_received ?? 0} responses / {stats?.total_messages_sent ?? 0} sent
          </p>
          <div className="mt-3 h-1.5 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-purple-500 rounded-full"
              style={{ width: `${Math.min(stats?.response_rate ?? 0, 100)}%` }}
            />
          </div>
        </div>
      </div>

      {/* Weekly Trend */}
      <div className="card p-5">
        <h3 className="text-sm font-semibold text-gray-900 mb-4">7-Day Activity</h3>
        <ResponsiveContainer width="100%" height={240}>
          <LineChart data={trend || []}>
            <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(v: string) => v.slice(5)} />
            <YAxis tick={{ fontSize: 11 }} />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="connections_sent" stroke="#6366f1" strokeWidth={2} dot name="Connections Sent" />
            <Line type="monotone" dataKey="messages_sent" stroke="#10b981" strokeWidth={2} dot name="Messages Sent" />
            <Line type="monotone" dataKey="applications_submitted" stroke="#f59e0b" strokeWidth={2} dot name="Applications" />
            <Line type="monotone" dataKey="responses_received" stroke="#8b5cf6" strokeWidth={2} dot name="Responses" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {/* Application Funnel */}
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-gray-900 mb-4">Application Funnel</h3>
          <div className="space-y-2.5">
            {funnelData?.funnel?.map((item: { stage: string; count: number }, i: number) => {
              const max = funnelData.funnel[0]?.count || 1;
              const pct = (item.count / max) * 100;
              return (
                <div key={item.stage} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-gray-600">{item.stage}</span>
                    <span className="font-semibold text-gray-900">{item.count}</span>
                  </div>
                  <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all"
                      style={{ width: `${pct}%`, backgroundColor: COLORS[i] || "#6366f1" }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Status Distribution */}
        {stats && (
          <div className="card p-5">
            <h3 className="text-sm font-semibold text-gray-900 mb-4">Application Status</h3>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart
                data={Object.entries(stats.applications_by_status).map(([k, v]) => ({
                  status: k.replace("_", " "),
                  count: v,
                }))}
                layout="vertical"
              >
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis dataKey="status" type="category" tick={{ fontSize: 10 }} width={80} />
                <Tooltip />
                <Bar dataKey="count" fill="#6366f1" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Referral Stats */}
      <div className="grid grid-cols-4 gap-4">
        {[
          { label: "Referrals Requested", value: stats?.referrals_requested ?? 0, color: "text-purple-600" },
          { label: "Referrals Received", value: stats?.referrals_received ?? 0, color: "text-indigo-600" },
          { label: "Interviews", value: stats?.interviews_scheduled ?? 0, color: "text-green-600" },
          { label: "Offers", value: stats?.offers_received ?? 0, color: "text-emerald-600" },
        ].map(({ label, value, color }) => (
          <div key={label} className="card p-4 text-center">
            <p className={`text-2xl font-bold ${color}`}>{value}</p>
            <p className="text-xs text-gray-500 mt-1">{label}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
