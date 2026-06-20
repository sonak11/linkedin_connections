"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getPendingFollowUps, generateDrafts, sendFollowUp, skipFollowUp, editDraft } from "@/lib/api";
import type { FollowUp } from "@/lib/types";
import { useState } from "react";
import {
  MessageSquare,
  Send,
  SkipForward,
  Edit3,
  Check,
  Loader2,
  Clock,
} from "lucide-react";
import { toast } from "sonner";
import { cn, FOLLOW_UP_LABELS, formatDate } from "@/lib/utils";

const TYPE_COLORS: Record<string, string> = {
  thank_you: "bg-green-100 text-green-700",
  career_question: "bg-blue-100 text-blue-700",
  share_project: "bg-purple-100 text-purple-700",
  mention_application: "bg-yellow-100 text-yellow-700",
  referral_request: "bg-red-100 text-red-700",
};

export default function FollowUpsPage() {
  const qc = useQueryClient();
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editText, setEditText] = useState("");

  const { data: followUps = [], isLoading } = useQuery<FollowUp[]>({
    queryKey: ["follow-ups"],
    queryFn: getPendingFollowUps,
    refetchInterval: 60_000,
  });

  const generateMutation = useMutation({
    mutationFn: generateDrafts,
    onSuccess: (data) => {
      toast.success(`Generated ${data.drafts_generated} drafts`);
      qc.invalidateQueries({ queryKey: ["follow-ups"] });
    },
  });

  const sendMutation = useMutation({
    mutationFn: ({ id, message }: { id: string; message?: string }) => sendFollowUp(id, message),
    onSuccess: () => {
      toast.success("Follow-up sent");
      qc.invalidateQueries({ queryKey: ["follow-ups"] });
    },
  });

  const skipMutation = useMutation({
    mutationFn: skipFollowUp,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["follow-ups"] }),
  });

  const editMutation = useMutation({
    mutationFn: ({ id, message }: { id: string; message: string }) => editDraft(id, message),
    onSuccess: () => {
      toast.success("Draft updated");
      setEditingId(null);
      qc.invalidateQueries({ queryKey: ["follow-ups"] });
    },
  });

  const handleStartEdit = (fu: FollowUp) => {
    setEditingId(fu.id);
    setEditText(fu.draft_message || "");
  };

  const handleSaveEdit = (id: string) => {
    editMutation.mutate({ id, message: editText });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Follow-Up Agent</h1>
          <p className="text-sm text-gray-500 mt-0.5">{followUps.length} pending follow-ups</p>
        </div>
        <button
          onClick={() => generateMutation.mutate()}
          disabled={generateMutation.isPending}
          className="btn-primary flex items-center gap-2"
        >
          {generateMutation.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <MessageSquare className="w-4 h-4" />
          )}
          Generate AI Drafts
        </button>
      </div>

      {/* Timeline info */}
      <div className="card p-4">
        <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-3">Follow-Up Sequence</h3>
        <div className="flex items-center gap-1 flex-wrap">
          {Object.entries(FOLLOW_UP_LABELS).map(([key, label], i, arr) => (
            <div key={key} className="flex items-center gap-1">
              <span className={cn("badge text-xs", TYPE_COLORS[key] || "bg-gray-100 text-gray-600")}>
                {label}
              </span>
              {i < arr.length - 1 && <span className="text-gray-300 text-xs">→</span>}
            </div>
          ))}
        </div>
      </div>

      {/* Follow-up Cards */}
      {isLoading ? (
        <div className="flex items-center justify-center h-40">
          <div className="animate-spin w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full" />
        </div>
      ) : followUps.length === 0 ? (
        <div className="card p-12 text-center">
          <Check className="w-8 h-8 text-green-400 mx-auto mb-3" />
          <p className="text-sm font-medium text-gray-500">All caught up</p>
          <p className="text-xs text-gray-400 mt-1">No pending follow-ups for today</p>
        </div>
      ) : (
        <div className="space-y-3">
          {followUps.map((fu) => (
            <div key={fu.id} className="card p-5 space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className="text-sm font-semibold text-gray-900">{fu.contact_name}</h3>
                    <span className={cn("badge", TYPE_COLORS[fu.follow_up_type] || "bg-gray-100 text-gray-600")}>
                      {FOLLOW_UP_LABELS[fu.follow_up_type] || fu.follow_up_type}
                    </span>
                  </div>
                  <p className="text-xs text-gray-500 mt-0.5">{fu.contact_role}</p>
                </div>
                {fu.scheduled_date && (
                  <div className="flex items-center gap-1 text-xs text-gray-400">
                    <Clock className="w-3 h-3" />
                    {formatDate(fu.scheduled_date)}
                  </div>
                )}
              </div>

              {/* Message / Editor */}
              {editingId === fu.id ? (
                <div className="space-y-2">
                  <textarea
                    value={editText}
                    onChange={(e) => setEditText(e.target.value)}
                    rows={5}
                    className="w-full border border-brand-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-400 resize-none"
                  />
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleSaveEdit(fu.id)}
                      disabled={editMutation.isPending}
                      className="btn-primary flex items-center gap-1.5 text-xs"
                    >
                      <Check className="w-3.5 h-3.5" />
                      Save Draft
                    </button>
                    <button onClick={() => setEditingId(null)} className="btn-secondary text-xs">
                      Cancel
                    </button>
                  </div>
                </div>
              ) : fu.draft_message ? (
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap">
                    {fu.draft_message}
                  </p>
                </div>
              ) : (
                <div className="bg-gray-50 rounded-lg p-3 text-center">
                  <p className="text-xs text-gray-400">No draft yet — click "Generate AI Drafts" above</p>
                </div>
              )}

              {/* Actions */}
              <div className="flex items-center gap-2">
                {fu.draft_message && (
                  <button
                    onClick={() => sendMutation.mutate({ id: fu.id })}
                    disabled={sendMutation.isPending}
                    className="btn-primary flex items-center gap-1.5 flex-1 justify-center text-sm"
                  >
                    <Send className="w-3.5 h-3.5" />
                    Send
                  </button>
                )}
                <button
                  onClick={() => handleStartEdit(fu)}
                  className="btn-secondary flex items-center gap-1.5 flex-1 justify-center text-sm"
                >
                  <Edit3 className="w-3.5 h-3.5" />
                  Edit
                </button>
                <button
                  onClick={() => skipMutation.mutate(fu.id)}
                  className="p-2 rounded-lg border border-gray-200 hover:bg-gray-50 text-gray-400 hover:text-gray-600 transition-colors"
                  title="Skip"
                >
                  <SkipForward className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
