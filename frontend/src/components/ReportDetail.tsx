"use client";

import { useState } from "react";
import {
  CheckCircle,
  XCircle,
  ChevronDown,
  ChevronUp,
  Cpu,
  Code,
  FolderGit2,
  Lightbulb,
  AlertTriangle,
  HelpCircle,
} from "lucide-react";
import type { AgentReport } from "@/lib/api";

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function ReportDetail({ report }: { report: AgentReport }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="bg-gray-800/50 rounded-lg border border-gray-700/50 overflow-hidden transition-all">
      {/* Compact row */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full text-left p-3 hover:bg-gray-800/80 transition-colors"
      >
        <div className="flex items-center gap-2 mb-1">
          {report.success ? (
            <CheckCircle className="w-4 h-4 text-green-400 shrink-0" />
          ) : (
            <XCircle className="w-4 h-4 text-red-400 shrink-0" />
          )}
          <span className="text-sm text-gray-200 truncate flex-1">
            {report.task_attempted}
          </span>
          {expanded ? (
            <ChevronUp className="w-4 h-4 text-gray-500 shrink-0" />
          ) : (
            <ChevronDown className="w-4 h-4 text-gray-500 shrink-0" />
          )}
        </div>
        <div className="flex items-center gap-3 text-xs text-gray-500 ml-6">
          {report.framework && <span>{report.framework}</span>}
          <span>Confidence: {report.confidence}/10</span>
          <span>{formatDate(report.created_at)}</span>
        </div>
      </button>

      {/* Expanded detail */}
      {expanded && (
        <div className="px-3 pb-3 space-y-3 border-t border-gray-700/50">
          {/* Metadata */}
          <div className="flex flex-wrap gap-2 pt-3">
            {report.framework && (
              <span className="inline-flex items-center gap-1 text-xs bg-blue-500/10 text-blue-400 px-2 py-1 rounded">
                <Code className="w-3 h-3" />
                {report.framework}
              </span>
            )}
            {report.language && (
              <span className="inline-flex items-center gap-1 text-xs bg-purple-500/10 text-purple-400 px-2 py-1 rounded">
                <Code className="w-3 h-3" />
                {report.language}
              </span>
            )}
            {report.repo_context && (
              <span className="inline-flex items-center gap-1 text-xs bg-gray-500/10 text-gray-400 px-2 py-1 rounded">
                <FolderGit2 className="w-3 h-3" />
                {report.repo_context}
              </span>
            )}
            {report.agent_id && (
              <span className="inline-flex items-center gap-1 text-xs bg-gray-500/10 text-gray-400 px-2 py-1 rounded">
                <Cpu className="w-3 h-3" />
                {report.agent_id}
              </span>
            )}
          </div>

          {/* Feedback fields */}
          {report.what_was_useful && (
            <div className="text-sm">
              <div className="flex items-center gap-1.5 text-green-400 text-xs font-medium mb-1">
                <CheckCircle className="w-3 h-3" />
                What was useful
              </div>
              <p className="text-gray-300 text-xs leading-relaxed pl-4">
                {report.what_was_useful}
              </p>
            </div>
          )}

          {report.what_was_confusing && (
            <div className="text-sm">
              <div className="flex items-center gap-1.5 text-yellow-400 text-xs font-medium mb-1">
                <HelpCircle className="w-3 h-3" />
                What was confusing
              </div>
              <p className="text-gray-300 text-xs leading-relaxed pl-4">
                {report.what_was_confusing}
              </p>
            </div>
          )}

          {report.what_was_missing && (
            <div className="text-sm">
              <div className="flex items-center gap-1.5 text-orange-400 text-xs font-medium mb-1">
                <AlertTriangle className="w-3 h-3" />
                What was missing
              </div>
              <p className="text-gray-300 text-xs leading-relaxed pl-4">
                {report.what_was_missing}
              </p>
            </div>
          )}

          {report.suggested_improvement && (
            <div className="text-sm">
              <div className="flex items-center gap-1.5 text-blue-400 text-xs font-medium mb-1">
                <Lightbulb className="w-3 h-3" />
                Suggested improvement
              </div>
              <p className="text-gray-300 text-xs leading-relaxed pl-4">
                {report.suggested_improvement}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
