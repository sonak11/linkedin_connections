"use client";

import { useQuery } from "@tanstack/react-query";
import {
  getDashboardStats,
  getWeeklyTrend,
  getConversionFunnel,
  runDiscovery,
  sendApprovedConnections,
  generateDrafts,
} from "@/lib/api";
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
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  Briefcase,
  Users,
  Send,
  CheckCircle,
  TrendingUp,
  MessageSquare,
  Search,
  Star,
  Zap,
  Clock,
  ArrowRight,
} from "lucide-react";
import { toast } from "sonner";
import Link from "next/link";

const FUNNEL_COLORS = ["#6366f1", "#818cf8", "#a5b4fc", "#c7d2fe", "#10b981", "#f59e0b"];

function StatCard({
  label,
  value,
  sub,
  icon: Icon,
  color = "brand",
}: {
  label: string;
  value: string | number;
  sub?: string;
  icon: React.ElementType;
  color?: string;
}) {
  const colorMap: Record<string, string> = {
    brand: "bg-brand-50 text-brand-600",
    green: "bg-green-50 text-green-600",
    yellow: "bg-yellow-50 text-yellow-600",
    purple: "bg-purple-50 text-purple-600",
    blue: "bg-blue-50 text-blue-600",
    red: "bg-red-50 text-red-600",
  };
  return (
    <div className="stat-card">
      <div className="flex items-start justify-between">
        <div>
          <p className="stat-label">{label}</p>
          <p className="stat-value mt-1">{value}</p>
          {sub && <p className="text-xs text-gray-400 mt-0.5">{sub}</p>}
        </div>
        <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${colorMap[color] || colorMap.brand}`}>
          <Icon className="w-5 h-5" />
        </div>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { data: stats, isLoading } = useQuery<DashboardStats>({
    queryKey: ["dashboard-stats"],
    queryFn: getDashboardStats,
    refetchInterval: 60_000,
  });

  const { data: trend } = useQuery({
    queryKey: ["weekly-trend"],
    queryFn: getWeeklyTrend,
  });

  const { data: funnel } = useQuery({
    queryKey: ["funnel"],
    queryFn: getConversionFunnel,
  });

  const handleRunDiscovery = async () => {
    toast.promise(runDiscovery(), {
      loading: "Running job discovery...",
      success: (data: Record<string, unknown>) => `Found ${data.total_new} new listings`,
      error: "Discovery failed",
    });
  };

  const handleSendConnections = async () => {
    toast.promise(sendApprovedConnections(), {
      loading: "Sending approved connections...",
      success: "Connections queued for sending",
      error: "Failed to send",
    });
  };

  const handleGenerateDrafts = async () => {
    toast.promise(generateDrafts(), {
      loading: "Generating follow-up drafts...",
      success: (data: Record<string, unknown>) => `Generated ${data.drafts_generated} drafts`,
      error: "Failed to generate drafts",
    });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  const s = stats;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-sm text-gray-500 mt-0.5">Summer 2027 Internship Recruiting</p>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={handleGenerateDrafts} className="btn-secondary flex items-center gap-2">
            <MessageSquare className="w-4 h-4" />
            Generate Drafts
          </button>
          <button onClick={handleSendConnections} className="btn-secondary flex items-center gap-2">
            <Send className="w-4 h-4" />
            Send Connections
          </button>
          <button onClick={handleRunDiscovery} className="btn-primary flex items-center gap-2">
            <Search className="w-4 h-4" />
            Run Discovery
          </button>
        </div>
      </div>

      {/* Quick Action Alerts */}
      {s && (
        <div className="grid grid-cols-3 gap-3">
          {s.high_match_jobs > 0 && (
            <Link href="/discovery?flagged=true" className="card p-3 flex items-center gap-3 hover:border-brand-300 transition-colors cursor-pointer">
              <div className="w-8 h-8 bg-emerald-50 rounded-lg flex items-center justify-center">
                <Star className="w-4 h-4 text-emerald-600" />
              </div>
              <div>
                <p className="text-sm font-semibold text-gray-900">{s.high_match_jobs} High-Match Jobs</p>
                <p className="text-xs text-gray-400">Review and apply →</p>
              </div>
            </Link>
          )}
          {s.pending_follow_ups > 0 && (
            <Link href="/follow-ups" className="card p-3 flex items-center gap-3 hover:border-brand-300 transition-colors cursor-pointer">
              <div className="w-8 h-8 bg-yellow-50 rounded-lg flex items-center justify-center">
                <Clock className="w-4 h-4 text-yellow-600" />
              </div>
              <div>
                <p className="text-sm font-semibold text-gray-900">{s.pending_follow_ups} Follow-Ups Due</p>
                <p className="text-xs text-gray-400">Send today →</p>
              </div>
            </Link>
          )}
          <div className="card p-3 flex items-center gap-3">
            <div className="w-8 h-8 bg-brand-50 rounded-lg flex items-center justify-center">
              <Zap className="w-4 h-4 text-brand-600" />
            </div>
            <div>
              <p className="text-sm font-semibold text-gray-900">{s.connections_sent_today}/{20} Daily Limit</p>
              <p className="text-xs text-gray-400">Connections sent today</p>
            </div>
          </div>
        </div>
      )}

      {/* KPI Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard
          label="Total Applications"
          value={s?.total_applications ?? 0}
          icon={Briefcase}
          color="brand"
        />
        <StatCard
          label="Active Networking"
          value={s?.active_networking_contacts ?? 0}
          sub="connected contacts"
          icon={Users}
          color="blue"
        />
        <StatCard
          label="Acceptance Rate"
          value={`${s?.connection_acceptance_rate ?? 0}%`}
          sub={`${s?.total_connections_accepted ?? 0} / ${s?.total_connections_sent ?? 0}`}
          icon={CheckCircle}
          color="green"
        />
        <StatCard
          label="Response Rate"
          value={`${s?.response_rate ?? 0}%`}
          sub={`${s?.total_responses_received ?? 0} responses`}
          icon={MessageSquare}
          color="purple"
        />
        <StatCard
          label="Referrals Received"
          value={s?.referrals_received ?? 0}
          sub={`${s?.referrals_requested ?? 0} requested`}
          icon={Star}
          color="yellow"
        />
        <StatCard
          label="Interviews"
          value={s?.interviews_scheduled ?? 0}
          sub={`${s?.interview_conversion_rate ?? 0}% conversion`}
          icon={TrendingUp}
          color="green"
        />
        <StatCard
          label="Jobs This Week"
          value={s?.jobs_discovered_week ?? 0}
          sub={`${s?.jobs_discovered_today ?? 0} today`}
          icon={Search}
          color="blue"
        />
        <StatCard
          label="Offers"
          value={s?.offers_received ?? 0}
          sub={`${s?.offer_conversion_rate ?? 0}% of interviews`}
          icon={CheckCircle}
          color="green"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-3 gap-4">
        {/* Weekly Activity */}
        <div className="card p-5 col-span-2">
          <h3 className="text-sm font-semibold text-gray-900 mb-4">Weekly Activity</h3>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={trend || []}>
              <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(v) => v.slice(5)} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Line type="monotone" dataKey="connections_sent" stroke="#6366f1" strokeWidth={2} dot={false} name="Connections" />
              <Line type="monotone" dataKey="messages_sent" stroke="#10b981" strokeWidth={2} dot={false} name="Messages" />
              <Line type="monotone" dataKey="applications_submitted" stroke="#f59e0b" strokeWidth={2} dot={false} name="Applications" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Application Funnel */}
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-gray-900 mb-4">Application Funnel</h3>
          <div className="space-y-2">
            {funnel?.funnel?.map((item: { stage: string; count: number }, i: number) => (
              <div key={item.stage} className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full" style={{ backgroundColor: FUNNEL_COLORS[i] }} />
                <span className="text-xs text-gray-600 flex-1">{item.stage}</span>
                <span className="text-xs font-semibold text-gray-900">{item.count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Status Breakdown */}
      {s && (
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-gray-900 mb-4">Application Status Breakdown</h3>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={Object.entries(s.applications_by_status).map(([k, v]) => ({ status: k, count: v }))}>
              <XAxis dataKey="status" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
