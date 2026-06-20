"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getApplications, updateApplication, deleteApplication, getCompanyResearch } from "@/lib/api";
import type { Application, ApplicationStatus } from "@/lib/types";
import { useState } from "react";
import {
  Briefcase,
  Plus,
  Trash2,
  BookOpen,
  ChevronDown,
} from "lucide-react";
import { toast } from "sonner";
import { cn, STATUS_COLORS, STATUS_LABELS, formatDate } from "@/lib/utils";
import { AddApplicationModal } from "@/components/applications/AddApplicationModal";
import { ResearchModal } from "@/components/applications/ResearchModal";

const STATUSES: ApplicationStatus[] = [
  "interested",
  "networking",
  "referral_requested",
  "referral_received",
  "applied",
  "oa_received",
  "interview",
  "offer",
  "rejected",
];

export default function ApplicationsPage() {
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState<ApplicationStatus | "">("");
  const [showAdd, setShowAdd] = useState(false);
  const [researchAppId, setResearchAppId] = useState<string | null>(null);

  const { data: applications = [], isLoading } = useQuery<Application[]>({
    queryKey: ["applications", statusFilter],
    queryFn: () => getApplications({ status: statusFilter || undefined }),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Record<string, unknown> }) =>
      updateApplication(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["applications"] });
      toast.success("Updated");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteApplication,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["applications"] });
      toast.success("Deleted");
    },
  });

  const handleStatusChange = (id: string, status: ApplicationStatus) => {
    updateMutation.mutate({ id, data: { status } });
  };

  const grouped = STATUSES.reduce((acc, status) => {
    acc[status] = applications.filter((a) => a.status === status);
    return acc;
  }, {} as Record<string, Application[]>);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Applications</h1>
          <p className="text-sm text-gray-500 mt-0.5">{applications.length} total</p>
        </div>
        <button
          onClick={() => setShowAdd(true)}
          className="btn-primary flex items-center gap-2"
        >
          <Plus className="w-4 h-4" />
          Add Application
        </button>
      </div>

      {/* Status Filter */}
      <div className="flex gap-2 flex-wrap">
        <button
          onClick={() => setStatusFilter("")}
          className={cn(
            "px-3 py-1.5 rounded-lg text-xs font-medium transition-colors",
            statusFilter === "" ? "bg-brand-600 text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
          )}
        >
          All ({applications.length})
        </button>
        {STATUSES.map((s) => (
          <button
            key={s}
            onClick={() => setStatusFilter(s === statusFilter ? "" : s)}
            className={cn(
              "px-3 py-1.5 rounded-lg text-xs font-medium transition-colors",
              statusFilter === s ? "bg-brand-600 text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            )}
          >
            {STATUS_LABELS[s]} ({applications.filter((a) => a.status === s).length})
          </button>
        ))}
      </div>

      {/* Applications Table */}
      {isLoading ? (
        <div className="flex items-center justify-center h-40">
          <div className="animate-spin w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full" />
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full">
            <thead className="bg-gray-50 border-b border-gray-100">
              <tr>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wide">Company / Role</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wide">Status</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wide">Applied</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wide">Contacts</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wide">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50">
              {(statusFilter ? applications : applications).map((app) => (
                <tr key={app.id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-4 py-3">
                    <p className="text-sm font-semibold text-gray-900">{app.company.name}</p>
                    <p className="text-xs text-gray-500 mt-0.5">{app.role}</p>
                    {app.role_type && (
                      <span className="badge bg-gray-100 text-gray-600 mt-1 text-xs">{app.role_type}</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <div className="relative">
                      <select
                        value={app.status}
                        onChange={(e) => handleStatusChange(app.id, e.target.value as ApplicationStatus)}
                        className={cn(
                          "badge pr-6 appearance-none cursor-pointer border-0 focus:ring-1 focus:ring-brand-400",
                          STATUS_COLORS[app.status]
                        )}
                      >
                        {STATUSES.map((s) => (
                          <option key={s} value={s}>{STATUS_LABELS[s]}</option>
                        ))}
                      </select>
                      <ChevronDown className="w-3 h-3 absolute right-1.5 top-1/2 -translate-y-1/2 pointer-events-none text-current opacity-60" />
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs text-gray-500">
                    {formatDate(app.applied_date)}
                    {app.interview_date && (
                      <p className="text-green-600 mt-0.5">Interview: {formatDate(app.interview_date)}</p>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    {app.recruiter_name && (
                      <p className="text-xs text-gray-600">👤 {app.recruiter_name}</p>
                    )}
                    {app.referral_name && (
                      <p className="text-xs text-purple-600">🔗 {app.referral_name}</p>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => setResearchAppId(app.id)}
                        className="p-1.5 rounded-md hover:bg-brand-50 text-gray-400 hover:text-brand-600 transition-colors"
                        title="Company Research"
                      >
                        <BookOpen className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => deleteMutation.mutate(app.id)}
                        className="p-1.5 rounded-md hover:bg-red-50 text-gray-400 hover:text-red-500 transition-colors"
                        title="Delete"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {applications.length === 0 && (
            <div className="p-12 text-center">
              <Briefcase className="w-8 h-8 text-gray-300 mx-auto mb-3" />
              <p className="text-sm font-medium text-gray-500">No applications yet</p>
              <p className="text-xs text-gray-400 mt-1">Add your first application to get started</p>
            </div>
          )}
        </div>
      )}

      {showAdd && <AddApplicationModal onClose={() => setShowAdd(false)} />}
      {researchAppId && (
        <ResearchModal applicationId={researchAppId} onClose={() => setResearchAppId(null)} />
      )}
    </div>
  );
}
