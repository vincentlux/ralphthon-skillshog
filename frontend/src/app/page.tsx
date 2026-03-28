"use client";

import { useCallback, useEffect, useState } from "react";
import { api, type SkillSummary } from "@/lib/api";
import { SkillCard } from "@/components/SkillCard";
import { Activity, Play, Loader2, CheckCircle } from "lucide-react";

export default function HomePage() {
  const [skills, setSkills] = useState<SkillSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [demoRunning, setDemoRunning] = useState(false);
  const [demoResult, setDemoResult] = useState<string | null>(null);

  const loadSkills = useCallback(() => {
    api
      .listSkills()
      .then(setSkills)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    loadSkills();
  }, [loadSkills]);

  const runDemo = async () => {
    setDemoRunning(true);
    setDemoResult(null);
    try {
      const result = await api.runDemo();
      setDemoResult(
        `Live report submitted for ${result.report.skill_name} (${result.report.framework}, confidence ${result.report.confidence}/10)`
      );
      // Refresh skill list to show updated data
      loadSkills();
    } catch (e) {
      setDemoResult(`Demo failed: ${e instanceof Error ? e.message : "unknown error"}`);
    } finally {
      setDemoRunning(false);
    }
  };

  return (
    <main className="min-h-screen">
      <header className="border-b border-gray-800 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center gap-3">
          <Activity className="w-7 h-7 text-blue-500" />
          <h1 className="text-xl font-bold">Skillshog</h1>
          <span className="text-sm text-gray-500 ml-2">Observability for coding-agent skills</span>
          <div className="ml-auto">
            <button
              onClick={runDemo}
              disabled={demoRunning}
              className="flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {demoRunning ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Play className="w-4 h-4" />
              )}
              {demoRunning ? "Running..." : "Run Live Demo"}
            </button>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-6 py-8">
        {demoResult && (
          <div className="mb-6 flex items-start gap-3 bg-blue-500/10 border border-blue-500/20 rounded-lg p-4 text-blue-300">
            <CheckCircle className="w-5 h-5 mt-0.5 shrink-0" />
            <div>
              <p className="font-medium">Demo Report Submitted</p>
              <p className="text-sm text-blue-400 mt-1">{demoResult}</p>
            </div>
          </div>
        )}

        <div className="flex items-center justify-between mb-6">
          <h2 className="text-2xl font-semibold">Skills</h2>
          <span className="text-sm text-gray-500">
            {skills.length} skill{skills.length !== 1 ? "s" : ""} tracked
          </span>
        </div>

        {loading && (
          <div className="flex items-center justify-center py-20">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" />
          </div>
        )}

        {error && (
          <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-4 text-red-400">
            Failed to load skills: {error}
          </div>
        )}

        {!loading && !error && skills.length === 0 && (
          <div className="text-center py-20 text-gray-500">
            <p className="text-lg mb-2">No skills yet</p>
            <p className="text-sm">Seed the database to get started: POST /api/v1/seed</p>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {skills.map((skill) => (
            <SkillCard key={skill.id} skill={skill} />
          ))}
        </div>
      </div>
    </main>
  );
}
