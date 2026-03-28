"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Activity, Send, MessageSquare, AlertTriangle, FileText, Layers } from "lucide-react";
import { api, type SkillDetail, type KnowledgeGraph, type ThemeResponse, type AgentReport, type ChatResponse } from "@/lib/api";
import { SkillGraph } from "@/components/SkillGraph";
import { ReportDetail } from "@/components/ReportDetail";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export default function SkillDetailPage() {
  const params = useParams();
  const id = params.id as string;

  const [skill, setSkill] = useState<SkillDetail | null>(null);
  const [graph, setGraph] = useState<KnowledgeGraph | null>(null);
  const [themes, setThemes] = useState<ThemeResponse[]>([]);
  const [reports, setReports] = useState<AgentReport[]>([]);
  const [selectedNode, setSelectedNode] = useState<string | null>(null);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    Promise.all([
      api.getSkill(id),
      api.getSkillGraph(id),
      api.getSkillThemes(id),
      api.getSkillReports(id),
    ])
      .then(([s, g, t, r]) => {
        setSkill(s);
        setGraph(g);
        setThemes(t);
        setReports(r);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load skill"))
      .finally(() => setLoading(false));
  }, [id]);

  const handleNodeClick = useCallback((nodeId: string) => {
    setSelectedNode(nodeId);
  }, []);

  const handleChat = async () => {
    if (!chatInput.trim() || chatLoading) return;
    const message = chatInput.trim();
    setChatInput("");
    setChatMessages((prev) => [...prev, { role: "user", content: message }]);
    setChatLoading(true);

    try {
      const response = await api.chatAboutSkill(id, message);
      setChatMessages((prev) => [...prev, { role: "assistant", content: response.answer }]);
    } catch {
      setChatMessages((prev) => [...prev, { role: "assistant", content: "Sorry, something went wrong." }]);
    } finally {
      setChatLoading(false);
    }
  };

  const selectedTheme = selectedNode
    ? themes.find((t) => `theme:${t.id}` === selectedNode)
    : null;

  const selectedGraphNode = selectedNode && graph
    ? graph.nodes.find((n) => n.id === selectedNode)
    : null;

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen gap-3">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" />
        <p className="text-sm text-gray-500">Loading skill data...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen gap-4">
        <AlertTriangle className="w-10 h-10 text-red-400" />
        <p className="text-red-400">{error}</p>
        <Link href="/" className="text-sm text-blue-400 hover:text-blue-300">
          Back to dashboard
        </Link>
      </div>
    );
  }

  if (!skill) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen gap-4">
        <AlertTriangle className="w-10 h-10 text-gray-500" />
        <p className="text-gray-400">Skill not found</p>
        <Link href="/" className="text-sm text-blue-400 hover:text-blue-300">
          Back to dashboard
        </Link>
      </div>
    );
  }

  return (
    <main className="min-h-screen flex flex-col">
      <header className="border-b border-gray-800 px-6 py-3">
        <div className="max-w-full flex items-center gap-3">
          <Link href="/" className="text-gray-400 hover:text-white transition-colors">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <Activity className="w-5 h-5 text-blue-500" />
          <span className="text-sm text-gray-500">Skillshog</span>
          <span className="text-gray-600">/</span>
          <h1 className="text-lg font-semibold">{skill.name}</h1>
          {skill.version && (
            <span className="text-xs bg-gray-800 px-2 py-0.5 rounded text-gray-400">v{skill.version}</span>
          )}
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden">
        {/* Left: Knowledge Graph */}
        <div className="flex-1 p-4 border-r border-gray-800">
          <div className="h-full rounded-lg bg-gray-900/50 border border-gray-800 overflow-hidden">
            {graph && graph.nodes.length > 0 ? (
              <SkillGraph graph={graph} onNodeClick={handleNodeClick} selectedNodeId={selectedNode} />
            ) : (
              <div className="flex flex-col items-center justify-center h-full text-gray-500 gap-3">
                <Layers className="w-10 h-10 opacity-50" />
                <p className="text-sm">No graph data yet</p>
                <p className="text-xs text-gray-600">Submit reports to build the knowledge graph</p>
              </div>
            )}
          </div>
        </div>

        {/* Right: Detail Panel + Chat */}
        <div className="w-[420px] flex flex-col border-gray-800">
          {/* Detail Panel */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {/* Skill Overview */}
            <div className="bg-gray-900/50 rounded-lg border border-gray-800 p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-2xl font-bold text-blue-400">{Math.round(skill.health_score)}</span>
                <span className="text-sm text-gray-500">{skill.report_count} reports</span>
              </div>
              <p className="text-sm text-gray-400">{skill.description}</p>
              {skill.top_issue && (
                <div className="mt-3 text-xs bg-yellow-500/10 border border-yellow-500/20 rounded p-2 text-yellow-400">
                  Top issue: {skill.top_issue}
                </div>
              )}
            </div>

            {/* Selected Node Detail */}
            {selectedGraphNode && (
              <div className="bg-gray-900/50 rounded-lg border border-blue-500/30 p-4">
                <h3 className="font-medium text-white mb-1">{selectedGraphNode.label}</h3>
                <span className="text-xs bg-gray-700 px-2 py-0.5 rounded text-gray-300 mb-3 inline-block">
                  {selectedGraphNode.type}
                </span>
                {selectedTheme && (
                  <div className="mt-3 space-y-2">
                    <p className="text-sm text-gray-300">{selectedTheme.summary}</p>
                    <div className="flex items-center gap-3 text-xs text-gray-500">
                      <span>{selectedTheme.report_count} reports</span>
                      <span>Sentiment: {selectedTheme.sentiment > 0 ? "+" : ""}{selectedTheme.sentiment.toFixed(1)}</span>
                    </div>
                  </div>
                )}
                {selectedGraphNode.data && Object.keys(selectedGraphNode.data).length > 0 && !selectedTheme && (
                  <pre className="mt-2 text-xs text-gray-500 bg-gray-800 p-2 rounded overflow-x-auto">
                    {JSON.stringify(selectedGraphNode.data, null, 2)}
                  </pre>
                )}
              </div>
            )}

            {/* Themes List */}
            <div className="bg-gray-900/50 rounded-lg border border-gray-800 p-4">
              <h3 className="font-medium text-white mb-3">Themes</h3>
              {themes.length > 0 ? (
                <div className="space-y-2">
                  {themes.map((theme) => (
                    <button
                      key={theme.id}
                      onClick={() => setSelectedNode(`theme:${theme.id}`)}
                      className={`w-full text-left p-2 rounded text-sm transition-colors ${
                        selectedNode === `theme:${theme.id}`
                          ? "bg-blue-500/20 border border-blue-500/30"
                          : "bg-gray-800/50 hover:bg-gray-800 border border-transparent"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-gray-200">{theme.label}</span>
                        <span className={`text-xs ${theme.sentiment > 0 ? "text-green-400" : theme.sentiment < 0 ? "text-red-400" : "text-gray-500"}`}>
                          {theme.sentiment > 0 ? "+" : ""}{theme.sentiment.toFixed(1)}
                        </span>
                      </div>
                    </button>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-gray-500">No themes discovered yet. Run clustering to analyze reports.</p>
              )}
            </div>

            {/* Reports */}
            <div className="bg-gray-900/50 rounded-lg border border-gray-800 p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-medium text-white">Reports</h3>
                <span className="text-xs text-gray-500">{reports.length} total</span>
              </div>
              {reports.length > 0 ? (
                <div className="space-y-2">
                  {reports.map((report) => (
                    <ReportDetail key={report.id} report={report} />
                  ))}
                </div>
              ) : (
                <div className="text-center py-6 text-gray-500">
                  <FileText className="w-8 h-8 mx-auto mb-2 opacity-50" />
                  <p className="text-sm">No reports yet</p>
                  <p className="text-xs mt-1">Submit an agent report to see it here</p>
                </div>
              )}
            </div>
          </div>

          {/* Chat */}
          <div className="border-t border-gray-800 p-4">
            <div className="flex items-center gap-2 mb-3">
              <MessageSquare className="w-4 h-4 text-gray-500" />
              <span className="text-sm text-gray-500">Ask about this skill</span>
            </div>
            <div className="max-h-48 overflow-y-auto space-y-2 mb-3">
              {chatMessages.map((msg, i) => (
                <div
                  key={i}
                  className={`text-sm p-2 rounded ${
                    msg.role === "user"
                      ? "bg-blue-500/10 text-blue-300 ml-8"
                      : "bg-gray-800 text-gray-300 mr-4"
                  }`}
                >
                  <pre className="whitespace-pre-wrap font-sans">{msg.content}</pre>
                </div>
              ))}
              {chatLoading && (
                <div className="text-sm p-2 rounded bg-gray-800 text-gray-500 mr-4 flex items-center gap-2">
                  <div className="animate-spin rounded-full h-3 w-3 border-b-2 border-gray-400" />
                  Thinking...
                </div>
              )}
            </div>
            <div className="flex gap-2">
              <input
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleChat()}
                placeholder="What should I improve first?"
                className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
              />
              <button
                onClick={handleChat}
                disabled={chatLoading || !chatInput.trim()}
                className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 rounded-lg px-3 py-2 text-sm transition-colors"
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
