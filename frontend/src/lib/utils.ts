import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const STATUS_COLORS: Record<string, string> = {
  interested: "bg-slate-100 text-slate-700",
  networking: "bg-blue-100 text-blue-700",
  referral_requested: "bg-purple-100 text-purple-700",
  referral_received: "bg-indigo-100 text-indigo-700",
  applied: "bg-yellow-100 text-yellow-700",
  oa_received: "bg-orange-100 text-orange-700",
  interview: "bg-green-100 text-green-700",
  offer: "bg-emerald-100 text-emerald-700",
  rejected: "bg-red-100 text-red-700",
  withdrawn: "bg-gray-100 text-gray-500",
};

export const STATUS_LABELS: Record<string, string> = {
  interested: "Interested",
  networking: "Networking",
  referral_requested: "Referral Requested",
  referral_received: "Referral Received",
  applied: "Applied",
  oa_received: "OA Received",
  interview: "Interview",
  offer: "Offer",
  rejected: "Rejected",
  withdrawn: "Withdrawn",
};

export const FOLLOW_UP_LABELS: Record<string, string> = {
  thank_you: "Thank You (Day 0)",
  career_question: "Career Question (Day 3)",
  share_project: "Share Project (Day 7)",
  mention_application: "Mention Application (Day 14)",
  referral_request: "Referral Request (Day 21)",
};

export const ROLE_TYPE_COLORS: Record<string, string> = {
  ML: "bg-violet-100 text-violet-700",
  AI: "bg-purple-100 text-purple-700",
  DS: "bg-blue-100 text-blue-700",
  SWE: "bg-sky-100 text-sky-700",
  TA: "bg-teal-100 text-teal-700",
  QT: "bg-indigo-100 text-indigo-700",
};

export function formatDate(dateStr: string | undefined): string {
  if (!dateStr) return "—";
  return new Date(dateStr).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function matchScoreColor(score: number | undefined): string {
  if (!score) return "text-gray-400";
  if (score >= 85) return "text-emerald-600 font-semibold";
  if (score >= 70) return "text-yellow-600";
  return "text-gray-500";
}
