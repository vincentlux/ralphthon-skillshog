"use client";

import { useRef, useEffect, useCallback } from "react";
import type { KnowledgeGraph } from "@/lib/api";

interface SkillGraphProps {
  graph: KnowledgeGraph;
  onNodeClick: (nodeId: string) => void;
  selectedNodeId: string | null;
}

const NODE_COLORS: Record<string, string> = {
  skill: "#3b82f6",
  theme: "#8b5cf6",
  framework: "#10b981",
  failure_mode: "#ef4444",
  suggested_fix: "#f59e0b",
};

const NODE_RADII: Record<string, number> = {
  skill: 30,
  theme: 20,
  framework: 16,
  failure_mode: 14,
  suggested_fix: 14,
};

interface SimNode {
  id: string;
  type: string;
  label: string;
  x: number;
  y: number;
  vx: number;
  vy: number;
}

interface SimEdge {
  source: string;
  target: string;
  type: string;
}

export function SkillGraph({ graph, onNodeClick, selectedNodeId }: SkillGraphProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const nodesRef = useRef<SimNode[]>([]);
  const edgesRef = useRef<SimEdge[]>([]);
  const animRef = useRef<number>(0);
  const dragRef = useRef<{ node: SimNode | null; offsetX: number; offsetY: number }>({
    node: null,
    offsetX: 0,
    offsetY: 0,
  });

  // Initialize simulation nodes with force-directed layout
  useEffect(() => {
    const centerX = 400;
    const centerY = 300;

    nodesRef.current = graph.nodes.map((n, i) => {
      const angle = (i / graph.nodes.length) * 2 * Math.PI;
      const radius = n.type === "skill" ? 0 : 120 + Math.random() * 80;
      return {
        id: n.id,
        type: n.type,
        label: n.label,
        x: centerX + Math.cos(angle) * radius,
        y: centerY + Math.sin(angle) * radius,
        vx: 0,
        vy: 0,
      };
    });

    edgesRef.current = graph.edges.map((e) => ({
      source: e.source,
      target: e.target,
      type: e.type,
    }));
  }, [graph]);

  const getNodeAt = useCallback((x: number, y: number): SimNode | null => {
    for (const node of nodesRef.current) {
      const r = NODE_RADII[node.type] || 14;
      const dx = x - node.x;
      const dy = y - node.y;
      if (dx * dx + dy * dy < r * r) return node;
    }
    return null;
  }, []);

  // Simple force simulation
  const simulate = useCallback(() => {
    const nodes = nodesRef.current;
    const edges = edgesRef.current;
    const damping = 0.92;
    const repulsion = 3000;
    const attraction = 0.005;
    const idealLen = 150;

    // Repulsion between all pairs
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const dx = nodes[j].x - nodes[i].x;
        const dy = nodes[j].y - nodes[i].y;
        const dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const force = repulsion / (dist * dist);
        const fx = (dx / dist) * force;
        const fy = (dy / dist) * force;
        nodes[i].vx -= fx;
        nodes[i].vy -= fy;
        nodes[j].vx += fx;
        nodes[j].vy += fy;
      }
    }

    // Attraction along edges
    for (const edge of edges) {
      const src = nodes.find((n) => n.id === edge.source);
      const tgt = nodes.find((n) => n.id === edge.target);
      if (!src || !tgt) continue;
      const dx = tgt.x - src.x;
      const dy = tgt.y - src.y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 1;
      const force = (dist - idealLen) * attraction;
      const fx = (dx / dist) * force;
      const fy = (dy / dist) * force;
      src.vx += fx;
      src.vy += fy;
      tgt.vx -= fx;
      tgt.vy -= fy;
    }

    // Center gravity
    const cx = 400;
    const cy = 300;
    for (const node of nodes) {
      node.vx += (cx - node.x) * 0.001;
      node.vy += (cy - node.y) * 0.001;
      node.vx *= damping;
      node.vy *= damping;
      if (dragRef.current.node?.id !== node.id) {
        node.x += node.vx;
        node.y += node.vy;
      }
    }
  }, []);

  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * window.devicePixelRatio;
    canvas.height = rect.height * window.devicePixelRatio;
    ctx.scale(window.devicePixelRatio, window.devicePixelRatio);

    ctx.clearRect(0, 0, rect.width, rect.height);

    const nodes = nodesRef.current;
    const edges = edgesRef.current;

    // Draw edges
    for (const edge of edges) {
      const src = nodes.find((n) => n.id === edge.source);
      const tgt = nodes.find((n) => n.id === edge.target);
      if (!src || !tgt) continue;

      ctx.beginPath();
      ctx.moveTo(src.x, src.y);
      ctx.lineTo(tgt.x, tgt.y);
      ctx.strokeStyle = "rgba(100, 116, 139, 0.3)";
      ctx.lineWidth = 1;
      ctx.stroke();
    }

    // Draw nodes
    for (const node of nodes) {
      const r = NODE_RADII[node.type] || 14;
      const color = NODE_COLORS[node.type] || "#64748b";
      const isSelected = node.id === selectedNodeId;

      ctx.beginPath();
      ctx.arc(node.x, node.y, r, 0, 2 * Math.PI);
      ctx.fillStyle = isSelected ? color : color + "80";
      ctx.fill();

      if (isSelected) {
        ctx.strokeStyle = "#fff";
        ctx.lineWidth = 2;
        ctx.stroke();
      }

      // Label
      ctx.fillStyle = "#e2e8f0";
      ctx.font = node.type === "skill" ? "bold 13px sans-serif" : "11px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      const label = node.label.length > 20 ? node.label.substring(0, 18) + "..." : node.label;
      ctx.fillText(label, node.x, node.y + r + 4);
    }

    simulate();
    animRef.current = requestAnimationFrame(draw);
  }, [simulate, selectedNodeId]);

  useEffect(() => {
    animRef.current = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(animRef.current);
  }, [draw]);

  const handleMouseDown = useCallback(
    (e: React.MouseEvent<HTMLCanvasElement>) => {
      const rect = canvasRef.current?.getBoundingClientRect();
      if (!rect) return;
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const node = getNodeAt(x, y);
      if (node) {
        dragRef.current = { node, offsetX: x - node.x, offsetY: y - node.y };
        onNodeClick(node.id);
      }
    },
    [getNodeAt, onNodeClick],
  );

  const handleMouseMove = useCallback((e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!dragRef.current.node) return;
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;
    dragRef.current.node.x = e.clientX - rect.left - dragRef.current.offsetX;
    dragRef.current.node.y = e.clientY - rect.top - dragRef.current.offsetY;
  }, []);

  const handleMouseUp = useCallback(() => {
    dragRef.current.node = null;
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className="w-full h-full cursor-grab active:cursor-grabbing"
      onMouseDown={handleMouseDown}
      onMouseMove={handleMouseMove}
      onMouseUp={handleMouseUp}
      onMouseLeave={handleMouseUp}
    />
  );
}
