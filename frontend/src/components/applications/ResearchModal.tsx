"use client";

import { useQuery } from "@tanstack/react-query";
import { getCompanyResearch } from "@/lib/api";
import { X, BookOpen, Loader2 } from "lucide-react";

export function ResearchModal({
  applicationId,
  onClose,
}: {
  applicationId: string;
  onClose: () => void;
}) {
  const { data, isLoading } = useQuery({
    queryKey: ["research", applicationId],
    queryFn: () => getCompanyResearch(applicationId),
  });

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-2xl max-h-[85vh] flex flex-col">
        <div className="flex items-center justify-between p-5 border-b border-gray-100">
          <div className="flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-brand-600" />
            <h2 className="text-lg font-semibold text-gray-900">Company Research Brief</h2>
          </div>
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded-md">
            <X className="w-4 h-4 text-gray-500" />
          </button>
        </div>

        <div className="overflow-auto p-5 space-y-5">
          {isLoading ? (
            <div className="flex items-center justify-center h-40">
              <Loader2 className="w-6 h-6 animate-spin text-brand-500" />
              <span className="ml-2 text-sm text-gray-500">Generating research brief...</span>
            </div>
          ) : data ? (
            <>
              <Section title="Company Overview">
                <p className="text-sm text-gray-700">{data.company_overview}</p>
              </Section>

              <Section title="Tech Stack">
                <div className="flex flex-wrap gap-2">
                  {data.tech_stack?.map((t: string) => (
                    <span key={t} className="badge bg-blue-50 text-blue-700">{t}</span>
                  ))}
                </div>
              </Section>

              <Section title="Recent News">
                <ul className="space-y-1">
                  {data.recent_news?.map((n: string, i: number) => (
                    <li key={i} className="text-sm text-gray-600 flex gap-2">
                      <span className="text-brand-400 mt-0.5">•</span>
                      {n}
                    </li>
                  ))}
                </ul>
              </Section>

              <Section title="Why This Company (Your Answer)">
                <p className="text-sm text-gray-700 bg-brand-50 p-3 rounded-lg border border-brand-100">
                  {data.why_this_company}
                </p>
              </Section>

              <Section title="Interview Tips">
                <ul className="space-y-1">
                  {data.interview_tips?.map((t: string, i: number) => (
                    <li key={i} className="text-sm text-gray-600 flex gap-2">
                      <span className="text-green-500 font-bold mt-0.5">✓</span>
                      {t}
                    </li>
                  ))}
                </ul>
              </Section>

              <Section title="Sample Questions">
                <ul className="space-y-2">
                  {data.sample_questions?.map((q: string, i: number) => (
                    <li key={i} className="text-sm text-gray-700 bg-gray-50 p-2 rounded-md">
                      {i + 1}. {q}
                    </li>
                  ))}
                </ul>
              </Section>
            </>
          ) : (
            <p className="text-sm text-gray-500 text-center py-8">No research data available</p>
          )}
        </div>
      </div>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">{title}</h3>
      {children}
    </div>
  );
}
