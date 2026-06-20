"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getJobs, runDiscovery, dismissJob, flagJob } from "@/lib/api";
import type { JobListing } from "@/lib/types";
import { useState } from "react";
import {
  Search,
  Star,
  ExternalLink,
  X,
  RefreshCw,
  MapPin,
  Calendar,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";
import { cn, ROLE_TYPE_COLORS, matchScoreColor, formatDate } from "@/lib/utils";

const ROLE_TYPES = ["ML", "AI", "DS", "SWE", "TA", "QT"];

export default function DiscoveryPage() {
  const qc = useQueryClient();
  const [roleFilter, setRoleFilter] = useState<string>("");
  const [flaggedOnly, setFlaggedOnly] = useState(false);
  const [minScore, setMinScore] = useState<number | undefined>();

  const { data: jobs = [], isLoading } = useQuery<JobListing[]>({
    queryKey: ["jobs", roleFilter, flaggedOnly, minScore],
    queryFn: () =>
      getJobs({
        role_type: roleFilter || undefined,
        flagged_only: flaggedOnly,
        min_match_score: minScore,
      }),
  });

  const runMutation = useMutation({
    mutationFn: runDiscovery,
    onSuccess: (data) => {
      toast.success(`Found ${data.total_new} new listings`);
      qc.invalidateQueries({ queryKey: ["jobs"] });
    },
    onError: () => toast.error("Discovery failed"),
  });

  const dismissMutation = useMutation({
    mutationFn: (id: string) => dismissJob(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["jobs"] }),
  });

  const flagMutation = useMutation({
    mutationFn: (id: string) => flagJob(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["jobs"] }),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Job Discovery</h1>
          <p className="text-sm text-gray-500 mt-0.5">{jobs.length} listings found</p>
        </div>
        <button
          onClick={() => runMutation.mutate()}
          disabled={runMutation.isPending}
          className="btn-primary flex items-center gap-2"
        >
          {runMutation.isPending ? (
            <RefreshCw className="w-4 h-4 animate-spin" />
          ) : (
            <Search className="w-4 h-4" />
          )}
          Run Discovery
        </button>
      </div>

      {/* Filters */}
      <div className="card p-4 flex items-center gap-3 flex-wrap">
        <div className="flex gap-2">
          <button
            onClick={() => setFlaggedOnly(!flaggedOnly)}
            className={cn(
              "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors",
              flaggedOnly ? "bg-yellow-100 text-yellow-700" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            )}
          >
            <Star className="w-3.5 h-3.5" />
            High Match Only
          </button>
        </div>

        <div className="flex gap-1.5">
          {ROLE_TYPES.map((rt) => (
            <button
              key={rt}
              onClick={() => setRoleFilter(roleFilter === rt ? "" : rt)}
              className={cn(
                "px-2.5 py-1 rounded-md text-xs font-medium transition-colors",
                roleFilter === rt
                  ? ROLE_TYPE_COLORS[rt]
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200"
              )}
            >
              {rt}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2 ml-auto">
          <label className="text-xs text-gray-500">Min Match:</label>
          <select
            value={minScore || ""}
            onChange={(e) => setMinScore(e.target.value ? Number(e.target.value) : undefined)}
            className="text-xs border border-gray-200 rounded-md px-2 py-1"
          >
            <option value="">Any</option>
            <option value="60">60+</option>
            <option value="70">70+</option>
            <option value="80">80+</option>
            <option value="90">90+</option>
          </select>
        </div>
      </div>

      {/* Job Grid */}
      {isLoading ? (
        <div className="flex items-center justify-center h-40">
          <div className="animate-spin w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full" />
        </div>
      ) : (
        <div className="grid gap-3">
          {jobs.map((job) => (
            <div key={job.id} className="card p-4 flex items-start gap-4 hover:border-brand-200 transition-colors">
              <div className="flex-1 min-w-0">
                <div className="flex items-start gap-2 flex-wrap">
                  <h3 className="font-semibold text-gray-900 text-sm">{job.title}</h3>
                  {job.is_flagged && (
                    <span className="badge bg-yellow-100 text-yellow-700">
                      <Star className="w-3 h-3 mr-1" />
                      Flagged
                    </span>
                  )}
                  {job.role_type && (
                    <span className={cn("badge", ROLE_TYPE_COLORS[job.role_type] || "bg-gray-100 text-gray-600")}>
                      {job.role_type}
                    </span>
                  )}
                </div>

                <p className="text-sm font-medium text-brand-600 mt-0.5">{job.company.name}</p>

                <div className="flex items-center gap-4 mt-2 text-xs text-gray-500 flex-wrap">
                  {job.location && (
                    <span className="flex items-center gap-1">
                      <MapPin className="w-3 h-3" />
                      {job.location}
                    </span>
                  )}
                  {job.deadline && (
                    <span className="flex items-center gap-1">
                      <Calendar className="w-3 h-3" />
                      Deadline: {formatDate(job.deadline)}
                    </span>
                  )}
                  <span className="text-gray-400">Source: {job.source}</span>
                  <span className="text-gray-400">Found: {formatDate(job.discovered_at)}</span>
                </div>
              </div>

              <div className="flex items-center gap-3 shrink-0">
                {job.match_score !== undefined && job.match_score !== null && (
                  <div className="text-right">
                    <p className={cn("text-lg font-bold", matchScoreColor(job.match_score))}>
                      {Math.round(job.match_score)}
                    </p>
                    <p className="text-xs text-gray-400">match</p>
                  </div>
                )}

                {job.application_url && (
                  <a
                    href={job.application_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn-primary flex items-center gap-1.5 text-xs"
                  >
                    Apply
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                )}

                <button
                  onClick={() => flagMutation.mutate(job.id)}
                  className="p-1.5 rounded-md hover:bg-yellow-50 text-gray-400 hover:text-yellow-600 transition-colors"
                  title="Toggle flag"
                >
                  <Sparkles className="w-4 h-4" />
                </button>

                <button
                  onClick={() => dismissMutation.mutate(job.id)}
                  className="p-1.5 rounded-md hover:bg-red-50 text-gray-400 hover:text-red-500 transition-colors"
                  title="Dismiss"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}

          {jobs.length === 0 && (
            <div className="card p-12 text-center">
              <Search className="w-8 h-8 text-gray-300 mx-auto mb-3" />
              <p className="text-sm font-medium text-gray-500">No jobs found</p>
              <p className="text-xs text-gray-400 mt-1">Run discovery to find new listings</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
