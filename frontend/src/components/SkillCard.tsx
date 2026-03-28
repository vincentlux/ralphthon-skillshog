"use client";

import Link from "next/link";
import { TrendingUp, TrendingDown, Minus, AlertCircle, BarChart3 } from "lucide-react";
import type { SkillSummary } from "@/lib/api";
import { Sparkline } from "@/components/Sparkline";

function healthColor(score: number): string {
  if (score >= 75) return "text-green-400";
  if (score >= 50) return "text-yellow-400";
  return "text-red-400";
}

function healthBg(score: number): string {
  if (score >= 75) return "bg-green-500/10 border-green-500/20";
  if (score >= 50) return "bg-yellow-500/10 border-yellow-500/20";
  return "bg-red-500/10 border-red-500/20";
}

function sparklineColor(trend: string): string {
  if (trend === "improving") return "#4ade80";
  if (trend === "declining") return "#f87171";
  return "#6b7280";
}

function TrendIcon({ trend }: { trend: string }) {
  switch (trend) {
    case "improving":
      return <TrendingUp className="w-4 h-4 text-green-400" />;
    case "declining":
      return <TrendingDown className="w-4 h-4 text-red-400" />;
    default:
      return <Minus className="w-4 h-4 text-gray-500" />;
  }
}

export function SkillCard({ skill }: { skill: SkillSummary }) {
  return (
    <Link href={`/skills/${skill.id}`}>
      <div className={`aspect-square rounded-xl border p-5 flex flex-col justify-between transition-all hover:scale-[1.02] hover:shadow-lg cursor-pointer ${healthBg(skill.health_score)}`}>
        <div>
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-lg font-semibold text-white truncate">{skill.name}</h3>
            <TrendIcon trend={skill.trend} />
          </div>
          <p className="text-sm text-gray-400 line-clamp-2 mb-2">{skill.description}</p>
          {skill.recent_activity?.some((v) => v > 0) && (
            <div className="flex items-center gap-2">
              <Sparkline
                data={skill.recent_activity}
                width={100}
                height={28}
                color={sparklineColor(skill.trend)}
              />
              <span className="text-[10px] text-gray-500">7d</span>
            </div>
          )}
        </div>

        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className={`text-3xl font-bold ${healthColor(skill.health_score)}`}>
              {Math.round(skill.health_score)}
            </span>
            <div className="flex items-center gap-1 text-gray-400 text-sm">
              <BarChart3 className="w-4 h-4" />
              {skill.report_count} reports
            </div>
          </div>

          {skill.top_issue && (
            <div className="flex items-start gap-1.5 text-xs text-gray-400 bg-gray-800/50 rounded-md p-2">
              <AlertCircle className="w-3.5 h-3.5 mt-0.5 flex-shrink-0 text-yellow-500" />
              <span className="line-clamp-2">{skill.top_issue}</span>
            </div>
          )}
        </div>
      </div>
    </Link>
  );
}
