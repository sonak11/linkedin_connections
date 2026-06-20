"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getContacts, getPendingRequests, approveRequest, rejectRequest, generateNote, sendApprovedConnections } from "@/lib/api";
import type { Contact, ConnectionRequest } from "@/lib/types";
import { useState } from "react";
import {
  Users,
  CheckCircle,
  XCircle,
  RefreshCw,
  Send,
  Copy,
  ExternalLink,
  Star,
  Shield,
} from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

type Tab = "queue" | "contacts";

export default function NetworkingPage() {
  const qc = useQueryClient();
  const [tab, setTab] = useState<Tab>("queue");
  const [regeneratingId, setRegeneratingId] = useState<string | null>(null);

  const { data: pendingRequests = [], isLoading: loadingQueue } = useQuery<ConnectionRequest[]>({
    queryKey: ["pending-requests"],
    queryFn: getPendingRequests,
    refetchInterval: 30_000,
  });

  const { data: contacts = [], isLoading: loadingContacts } = useQuery<Contact[]>({
    queryKey: ["contacts"],
    queryFn: () => getContacts(),
    enabled: tab === "contacts",
  });

  const approveMutation = useMutation({
    mutationFn: approveRequest,
    onSuccess: () => {
      toast.success("Approved — ready to send");
      qc.invalidateQueries({ queryKey: ["pending-requests"] });
    },
  });

  const rejectMutation = useMutation({
    mutationFn: rejectRequest,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["pending-requests"] });
    },
  });

  const sendMutation = useMutation({
    mutationFn: sendApprovedConnections,
    onSuccess: () => toast.success("Sending connections via LinkedIn..."),
    onError: () => toast.error("Failed to send — check LinkedIn credentials"),
  });

  const handleRegenerate = async (contactId: string, requestId: string) => {
    setRegeneratingId(requestId);
    try {
      const data = await generateNote(contactId);
      toast.success(`New note generated (${data.character_count} chars)`);
      qc.invalidateQueries({ queryKey: ["pending-requests"] });
    } catch {
      toast.error("Failed to regenerate");
    } finally {
      setRegeneratingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Networking Agent</h1>
          <p className="text-sm text-gray-500 mt-0.5">Approval queue and contact management</p>
        </div>
        <button
          onClick={() => sendMutation.mutate()}
          disabled={sendMutation.isPending}
          className="btn-primary flex items-center gap-2"
        >
          {sendMutation.isPending ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
          Send Approved Connections
        </button>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-gray-100 p-1 rounded-lg w-fit">
        {(["queue", "contacts"] as Tab[]).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={cn(
              "px-4 py-2 rounded-md text-sm font-medium transition-colors capitalize",
              tab === t ? "bg-white text-gray-900 shadow-sm" : "text-gray-500 hover:text-gray-700"
            )}
          >
            {t === "queue" ? `Approval Queue (${pendingRequests.length})` : "All Contacts"}
          </button>
        ))}
      </div>

      {/* Approval Queue */}
      {tab === "queue" && (
        <div className="space-y-3">
          {loadingQueue ? (
            <div className="flex items-center justify-center h-40">
              <div className="animate-spin w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full" />
            </div>
          ) : pendingRequests.length === 0 ? (
            <div className="card p-12 text-center">
              <CheckCircle className="w-8 h-8 text-green-400 mx-auto mb-3" />
              <p className="text-sm font-medium text-gray-500">Queue is clear</p>
              <p className="text-xs text-gray-400 mt-1">No pending connection requests</p>
            </div>
          ) : (
            pendingRequests.map((req) => (
              <div key={req.request_id} className="card p-5 space-y-4">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <h3 className="font-semibold text-gray-900 text-sm">{req.contact.name}</h3>
                      {req.contact.is_rutgers_alum && (
                        <span className="badge bg-red-100 text-red-700">
                          <Star className="w-3 h-3 mr-1" />
                          Rutgers Alum
                        </span>
                      )}
                      {req.contact.is_recruiter && (
                        <span className="badge bg-blue-100 text-blue-700">
                          <Shield className="w-3 h-3 mr-1" />
                          Recruiter
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-gray-500 mt-0.5">{req.contact.role} · {req.contact.company}</p>
                    <div className="flex items-center gap-3 mt-1">
                      <span className="text-xs text-gray-400">Score: {req.contact.priority_score}</span>
                      <span className="text-xs text-gray-400">
                        AI Confidence: {Math.round(req.confidence_score * 100)}%
                      </span>
                    </div>
                  </div>
                  {req.contact.linkedin_url && (
                    <a
                      href={req.contact.linkedin_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-gray-400 hover:text-brand-500 p-1.5"
                    >
                      <ExternalLink className="w-4 h-4" />
                    </a>
                  )}
                </div>

                {/* Generated Note */}
                <div className="bg-gray-50 rounded-lg p-3 relative">
                  <p className="text-sm text-gray-700 leading-relaxed">{req.note}</p>
                  <div className="flex items-center justify-between mt-2">
                    <span className={cn(
                      "text-xs font-medium",
                      req.character_count > 290 ? "text-red-500" : req.character_count > 260 ? "text-yellow-600" : "text-green-600"
                    )}>
                      {req.character_count} / 300 chars
                    </span>
                    <button
                      onClick={() => {
                        navigator.clipboard.writeText(req.note);
                        toast.success("Copied to clipboard");
                      }}
                      className="text-gray-400 hover:text-gray-600 p-1"
                    >
                      <Copy className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                {/* Actions */}
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => approveMutation.mutate(req.request_id)}
                    disabled={approveMutation.isPending}
                    className="btn-primary flex items-center gap-1.5 flex-1 justify-center"
                  >
                    <CheckCircle className="w-4 h-4" />
                    Approve
                  </button>
                  <button
                    onClick={() => handleRegenerate(req.contact.id, req.request_id)}
                    disabled={regeneratingId === req.request_id}
                    className="btn-secondary flex items-center gap-1.5 flex-1 justify-center"
                  >
                    {regeneratingId === req.request_id ? (
                      <RefreshCw className="w-4 h-4 animate-spin" />
                    ) : (
                      <RefreshCw className="w-4 h-4" />
                    )}
                    Regenerate
                  </button>
                  <button
                    onClick={() => rejectMutation.mutate(req.request_id)}
                    className="p-2 rounded-lg border border-gray-200 hover:bg-red-50 hover:border-red-200 text-gray-400 hover:text-red-500 transition-colors"
                  >
                    <XCircle className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Contacts */}
      {tab === "contacts" && (
        <div className="card overflow-hidden">
          {loadingContacts ? (
            <div className="flex items-center justify-center h-40">
              <div className="animate-spin w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full" />
            </div>
          ) : (
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-100">
                <tr>
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wide">Name</th>
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wide">Role / Company</th>
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wide">Tags</th>
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wide">Status</th>
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wide">Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {contacts.map((c) => (
                  <tr key={c.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <p className="text-sm font-medium text-gray-900">{c.full_name}</p>
                        {c.linkedin_url && (
                          <a href={c.linkedin_url} target="_blank" rel="noopener noreferrer">
                            <ExternalLink className="w-3 h-3 text-gray-400 hover:text-brand-500" />
                          </a>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <p className="text-xs text-gray-600">{c.role}</p>
                      <p className="text-xs text-gray-400">{c.company_name}</p>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex gap-1 flex-wrap">
                        {c.is_rutgers_alum && <span className="badge bg-red-50 text-red-600">Rutgers</span>}
                        {c.is_recruiter && <span className="badge bg-blue-50 text-blue-600">Recruiter</span>}
                        {c.ai_ml_team && <span className="badge bg-purple-50 text-purple-600">AI/ML</span>}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span className={cn(
                        "badge",
                        c.connection_status === "connected" ? "bg-green-100 text-green-700" :
                        c.connection_status === "pending" ? "bg-yellow-100 text-yellow-700" :
                        "bg-gray-100 text-gray-600"
                      )}>
                        {c.connection_status.replace("_", " ")}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-sm font-semibold text-brand-600">{c.priority_score}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {contacts.length === 0 && !loadingContacts && (
            <div className="p-12 text-center">
              <Users className="w-8 h-8 text-gray-300 mx-auto mb-3" />
              <p className="text-sm font-medium text-gray-500">No contacts yet</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
