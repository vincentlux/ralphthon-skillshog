"use client";

import { useRef, useEffect, useCallback, useState } from "react";
import { Maximize2, RotateCcw } from "lucide-react";
import type { KnowledgeGraph } from "@/lib/api";

// --- Types ---

interface SkillGraphProps {
  graph: KnowledgeGraph;
  onNodeClick: (nodeId: string) => void;
  selectedNodeId: string | null;
}

interface SimNode {
  id: string;
  type: string;
  label: string;
  x: number;
  y: number;
  vx: number;
  vy: number;
  size: number;
}

interface SimEdge {
  source: string;
  target: string;
  type: string;
}

interface Transform {
  x: number;
  y: number;
  scale: number;
}

interface TooltipInfo {
  x: number;
  y: number;
  label: string;
  type: string;
}

// --- Constants ---

const NODE_STYLES: Record<
  string,
  { color: string; baseSize: number; shape: string; label: string }
> = {
  skill: { color: "#3b82f6", baseSize: 26, shape: "diamond", label: "Skill" },
  theme: {
    color: "#8b5cf6",
    baseSize: 20,
    shape: "roundrect",
    label: "Theme",
  },
  framework: {
    color: "#10b981",
    baseSize: 16,
    shape: "hexagon",
    label: "Framework",
  },
  failure_mode: {
    color: "#ef4444",
    baseSize: 13,
    shape: "triangle",
    label: "Failure",
  },
  suggested_fix: {
    color: "#f59e0b",
    baseSize: 14,
    shape: "star",
    label: "Fix",
  },
};

const EDGE_COLORS: Record<string, string> = {
  works_well_for: "#10b981",
  fails_on: "#ef4444",
  mentions: "#64748b",
  similar_to: "#8b5cf6",
  suggests_fix_for: "#f59e0b",
  used_in: "#3b82f6",
  reported_by: "#94a3b8",
  has_theme: "#a78bfa",
};

const DEFAULTS = {
  color: "#64748b",
  baseSize: 14,
  shape: "circle",
  label: "Other",
};

// --- Drawing Helpers ---

function roundedRectPath(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
) {
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
}

function drawShape(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  size: number,
  shape: string,
) {
  ctx.beginPath();
  switch (shape) {
    case "diamond":
      ctx.moveTo(x, y - size);
      ctx.lineTo(x + size, y);
      ctx.lineTo(x, y + size);
      ctx.lineTo(x - size, y);
      break;
    case "roundrect": {
      const w = size * 1.8,
        h = size * 1.2;
      roundedRectPath(ctx, x - w / 2, y - h / 2, w, h, 5);
      break;
    }
    case "hexagon":
      for (let i = 0; i < 6; i++) {
        const a = (Math.PI / 3) * i - Math.PI / 6;
        if (i === 0) ctx.moveTo(x + size * Math.cos(a), y + size * Math.sin(a));
        else ctx.lineTo(x + size * Math.cos(a), y + size * Math.sin(a));
      }
      break;
    case "triangle":
      ctx.moveTo(x, y - size);
      ctx.lineTo(x + size * 0.87, y + size * 0.5);
      ctx.lineTo(x - size * 0.87, y + size * 0.5);
      break;
    case "star":
      for (let i = 0; i < 10; i++) {
        const r = i % 2 === 0 ? size : size * 0.5;
        const a = (Math.PI / 5) * i - Math.PI / 2;
        if (i === 0) ctx.moveTo(x + r * Math.cos(a), y + r * Math.sin(a));
        else ctx.lineTo(x + r * Math.cos(a), y + r * Math.sin(a));
      }
      break;
    default:
      ctx.arc(x, y, size, 0, Math.PI * 2);
      return;
  }
  ctx.closePath();
}

function hitTestNode(
  nx: number,
  ny: number,
  size: number,
  shape: string,
  px: number,
  py: number,
): boolean {
  const dx = px - nx,
    dy = py - ny;
  switch (shape) {
    case "roundrect":
      return Math.abs(dx) < size * 0.9 + 4 && Math.abs(dy) < size * 0.6 + 4;
    case "diamond":
      return Math.abs(dx) / size + Math.abs(dy) / size < 1.15;
    default:
      return dx * dx + dy * dy < (size + 4) * (size + 4);
  }
}

function lightenColor(hex: string, amount: number): string {
  const n = parseInt(hex.slice(1), 16);
  const r = Math.min(255, ((n >> 16) & 0xff) + amount);
  const g = Math.min(255, ((n >> 8) & 0xff) + amount);
  const b = Math.min(255, (n & 0xff) + amount);
  return `rgb(${r},${g},${b})`;
}

// --- Component ---

export function SkillGraph({
  graph,
  onNodeClick,
  selectedNodeId,
}: SkillGraphProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const nodesRef = useRef<SimNode[]>([]);
  const nodeMapRef = useRef<Map<string, SimNode>>(new Map());
  const edgesRef = useRef<SimEdge[]>([]);
  const animRef = useRef<number>(0);
  const transformRef = useRef<Transform>({ x: 0, y: 0, scale: 1 });
  const convergedRef = useRef(false);
  const needsRedrawRef = useRef(true);
  const sizeRef = useRef({ w: 800, h: 600 });
  const selectedRef = useRef(selectedNodeId);
  const hoveredRef = useRef<string | null>(null);
  const dragRef = useRef<{
    type: "none" | "node" | "pan";
    node: SimNode | null;
    startX: number;
    startY: number;
    txStart: number;
    tyStart: number;
  }>({ type: "none", node: null, startX: 0, startY: 0, txStart: 0, tyStart: 0 });

  const [tooltip, setTooltip] = useState<TooltipInfo | null>(null);

  // Keep selectedRef in sync
  useEffect(() => {
    selectedRef.current = selectedNodeId;
    needsRedrawRef.current = true;
  }, [selectedNodeId]);

  // Connected set for a node (for highlighting)
  const getConnectedSet = useCallback((nodeId: string | null): Set<string> => {
    if (!nodeId) return new Set();
    const set = new Set<string>([nodeId]);
    for (const e of edgesRef.current) {
      if (e.source === nodeId) set.add(e.target);
      if (e.target === nodeId) set.add(e.source);
    }
    return set;
  }, []);

  // Initialize simulation from graph data
  useEffect(() => {
    const connCount = new Map<string, number>();
    for (const e of graph.edges) {
      connCount.set(e.source, (connCount.get(e.source) || 0) + 1);
      connCount.set(e.target, (connCount.get(e.target) || 0) + 1);
    }

    const { w, h } = sizeRef.current;
    const cx = w / 2,
      cy = h / 2;

    const skillNodes = graph.nodes.filter((n) => n.type === "skill");
    const themeNodes = graph.nodes.filter((n) => n.type === "theme");
    const otherNodes = graph.nodes.filter(
      (n) => n.type !== "skill" && n.type !== "theme",
    );

    const makeNode = (
      n: (typeof graph.nodes)[0],
      x: number,
      y: number,
    ): SimNode => {
      const style = NODE_STYLES[n.type] || DEFAULTS;
      const conns = connCount.get(n.id) || 0;
      return {
        id: n.id,
        type: n.type,
        label: n.label,
        x,
        y,
        vx: 0,
        vy: 0,
        size: style.baseSize + Math.min(conns * 1.5, 8),
      };
    };

    const nodes: SimNode[] = [];
    const nodeMap = new Map<string, SimNode>();

    for (const n of skillNodes) {
      const node = makeNode(n, cx, cy);
      nodes.push(node);
      nodeMap.set(node.id, node);
    }

    themeNodes.forEach((n, i) => {
      const angle = (i / Math.max(themeNodes.length, 1)) * Math.PI * 2;
      const r = 130 + Math.random() * 20;
      const node = makeNode(n, cx + Math.cos(angle) * r, cy + Math.sin(angle) * r);
      nodes.push(node);
      nodeMap.set(node.id, node);
    });

    otherNodes.forEach((n, i) => {
      const angle =
        (i / Math.max(otherNodes.length, 1)) * Math.PI * 2 + 0.3;
      const r = 220 + Math.random() * 30;
      const node = makeNode(n, cx + Math.cos(angle) * r, cy + Math.sin(angle) * r);
      nodes.push(node);
      nodeMap.set(node.id, node);
    });

    nodesRef.current = nodes;
    nodeMapRef.current = nodeMap;
    edgesRef.current = graph.edges.map((e) => ({
      source: e.source,
      target: e.target,
      type: e.type,
    }));
    convergedRef.current = false;
    needsRedrawRef.current = true;
    transformRef.current = { x: 0, y: 0, scale: 1 };
  }, [graph]);

  // Force simulation step
  const simulate = useCallback(() => {
    const nodes = nodesRef.current;
    const nodeMap = nodeMapRef.current;
    const edges = edgesRef.current;
    const damping = 0.9;
    const repulsion = 4000;
    const attraction = 0.004;
    const idealLen = 160;
    const { w, h } = sizeRef.current;
    const cx = w / 2,
      cy = h / 2;

    // Repulsion between all pairs
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i],
          b = nodes[j];
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const force = repulsion / (dist * dist);
        const fx = (dx / dist) * force;
        const fy = (dy / dist) * force;
        a.vx -= fx;
        a.vy -= fy;
        b.vx += fx;
        b.vy += fy;
      }
    }

    // Edge attraction (O(1) lookup via Map)
    for (const edge of edges) {
      const src = nodeMap.get(edge.source);
      const tgt = nodeMap.get(edge.target);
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

    // Center gravity + damping + position update
    let energy = 0;
    for (const node of nodes) {
      node.vx += (cx - node.x) * 0.0008;
      node.vy += (cy - node.y) * 0.0008;
      node.vx *= damping;
      node.vy *= damping;
      if (
        dragRef.current.type !== "node" ||
        dragRef.current.node?.id !== node.id
      ) {
        node.x += node.vx;
        node.y += node.vy;
      }
      energy += node.vx * node.vx + node.vy * node.vy;
    }

    if (energy < 0.05) {
      convergedRef.current = true;
    }
  }, []);

  // Draw frame
  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const { w, h } = sizeRef.current;
    const dpr = window.devicePixelRatio || 1;
    const targetW = Math.round(w * dpr);
    const targetH = Math.round(h * dpr);
    if (canvas.width !== targetW || canvas.height !== targetH) {
      canvas.width = targetW;
      canvas.height = targetH;
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const t = transformRef.current;
    const nodes = nodesRef.current;
    const edges = edgesRef.current;
    const nodeMap = nodeMapRef.current;
    const sel = selectedRef.current;
    const hovered = hoveredRef.current;
    const connectedSet = getConnectedSet(sel);
    const hasSelection = !!sel;

    // Background gradient
    const bgGrad = ctx.createLinearGradient(0, 0, 0, h);
    bgGrad.addColorStop(0, "#0f172a");
    bgGrad.addColorStop(1, "#020617");
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, w, h);

    // Transform into world space
    ctx.save();
    ctx.translate(t.x, t.y);
    ctx.scale(t.scale, t.scale);

    // Grid dots
    const gridSize = 40;
    const startX = Math.floor(-t.x / t.scale / gridSize) * gridSize;
    const startY = Math.floor(-t.y / t.scale / gridSize) * gridSize;
    const endX = startX + w / t.scale + gridSize * 2;
    const endY = startY + h / t.scale + gridSize * 2;
    ctx.fillStyle = "rgba(148, 163, 184, 0.05)";
    for (let gx = startX; gx < endX; gx += gridSize) {
      for (let gy = startY; gy < endY; gy += gridSize) {
        ctx.beginPath();
        ctx.arc(gx, gy, 1, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // --- Edges ---
    for (const edge of edges) {
      const src = nodeMap.get(edge.source);
      const tgt = nodeMap.get(edge.target);
      if (!src || !tgt) continue;

      const isConnected =
        hasSelection &&
        connectedSet.has(edge.source) &&
        connectedSet.has(edge.target);
      const edgeColor = EDGE_COLORS[edge.type] || "#475569";
      const alpha = hasSelection ? (isConnected ? 0.7 : 0.07) : 0.25;
      const lw = isConnected ? 2 : 1;

      // Quadratic bezier curve
      const mx = (src.x + tgt.x) / 2;
      const my = (src.y + tgt.y) / 2;
      const dx = tgt.x - src.x;
      const dy = tgt.y - src.y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 1;
      const offset = Math.min(dist * 0.12, 25);
      const cpx = mx + (dy / dist) * offset;
      const cpy = my - (dx / dist) * offset;

      ctx.beginPath();
      ctx.moveTo(src.x, src.y);
      ctx.quadraticCurveTo(cpx, cpy, tgt.x, tgt.y);
      ctx.strokeStyle = edgeColor;
      ctx.globalAlpha = alpha;
      ctx.lineWidth = lw;
      ctx.stroke();

      // Directional arrow at ~80% along curve (only for visible edges)
      if (alpha > 0.1) {
        const at = 0.8;
        const ax =
          (1 - at) * (1 - at) * src.x +
          2 * (1 - at) * at * cpx +
          at * at * tgt.x;
        const ay =
          (1 - at) * (1 - at) * src.y +
          2 * (1 - at) * at * cpy +
          at * at * tgt.y;
        const tdx = 2 * (1 - at) * (cpx - src.x) + 2 * at * (tgt.x - cpx);
        const tdy = 2 * (1 - at) * (cpy - src.y) + 2 * at * (tgt.y - cpy);
        const ang = Math.atan2(tdy, tdx);
        const aSize = 3 + lw;

        ctx.beginPath();
        ctx.moveTo(
          ax + aSize * Math.cos(ang),
          ay + aSize * Math.sin(ang),
        );
        ctx.lineTo(
          ax - aSize * Math.cos(ang - 0.5),
          ay - aSize * Math.sin(ang - 0.5),
        );
        ctx.lineTo(
          ax - aSize * Math.cos(ang + 0.5),
          ay - aSize * Math.sin(ang + 0.5),
        );
        ctx.closePath();
        ctx.fillStyle = edgeColor;
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    }

    // --- Nodes ---
    for (const node of nodes) {
      const style = NODE_STYLES[node.type] || DEFAULTS;
      const isSelected = node.id === sel;
      const isHovered = node.id === hovered;
      const isConnected = hasSelection ? connectedSet.has(node.id) : true;
      const dimmed = hasSelection && !isConnected;
      const effectiveSize =
        isHovered && !isSelected ? node.size * 1.08 : node.size;

      ctx.save();

      // Shadow / glow
      if (isSelected) {
        ctx.shadowColor = style.color;
        ctx.shadowBlur = 20;
      } else if (isHovered) {
        ctx.shadowColor = style.color;
        ctx.shadowBlur = 12;
      } else if (!dimmed) {
        ctx.shadowColor = "rgba(0, 0, 0, 0.4)";
        ctx.shadowBlur = 6;
        ctx.shadowOffsetX = 2;
        ctx.shadowOffsetY = 2;
      }

      // Shape with gradient fill
      drawShape(ctx, node.x, node.y, effectiveSize, style.shape);

      const grad = ctx.createRadialGradient(
        node.x - effectiveSize * 0.3,
        node.y - effectiveSize * 0.3,
        0,
        node.x,
        node.y,
        effectiveSize * 1.2,
      );
      grad.addColorStop(0, lightenColor(style.color, 40));
      grad.addColorStop(1, style.color);
      ctx.fillStyle = grad;
      ctx.globalAlpha = dimmed
        ? 0.15
        : isSelected || isHovered
          ? 1
          : 0.85;
      ctx.fill();

      // Border
      ctx.shadowColor = "transparent";
      ctx.shadowBlur = 0;
      ctx.shadowOffsetX = 0;
      ctx.shadowOffsetY = 0;
      ctx.strokeStyle = isSelected
        ? "#ffffff"
        : lightenColor(style.color, 60);
      ctx.lineWidth = isSelected ? 2.5 : 1;
      ctx.globalAlpha = dimmed ? 0.1 : isSelected ? 1 : 0.5;
      ctx.stroke();

      ctx.restore();

      // Inner icon for certain types
      if (!dimmed) {
        ctx.globalAlpha = isSelected || isHovered ? 0.9 : 0.6;
        ctx.fillStyle = "rgba(255, 255, 255, 0.9)";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        const iconSize = Math.round(effectiveSize * 0.5);
        ctx.font = `bold ${iconSize}px Inter, system-ui, sans-serif`;
        if (node.type === "framework") ctx.fillText("</>", node.x, node.y);
        else if (node.type === "failure_mode")
          ctx.fillText("!", node.x, node.y + 1);
        else if (node.type === "suggested_fix")
          ctx.fillText("\u2713", node.x, node.y);
        ctx.globalAlpha = 1;
      }

      // Label with background pill
      if (!dimmed || isSelected) {
        const label =
          node.label.length > 22
            ? node.label.substring(0, 20) + "\u2026"
            : node.label;
        ctx.font =
          node.type === "skill"
            ? "bold 12px Inter, system-ui, sans-serif"
            : "11px Inter, system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "top";

        const textWidth = ctx.measureText(label).width;
        const px = 5,
          py = 2;
        const labelY = node.y + effectiveSize + 6;

        // Pill background
        ctx.fillStyle = "rgba(15, 23, 42, 0.85)";
        ctx.beginPath();
        roundedRectPath(
          ctx,
          node.x - textWidth / 2 - px,
          labelY - py,
          textWidth + px * 2,
          16,
          4,
        );
        ctx.fill();

        // Text
        ctx.fillStyle = dimmed ? "rgba(148, 163, 184, 0.3)" : "#e2e8f0";
        ctx.fillText(label, node.x, labelY + 1);
      }
    }

    ctx.restore(); // world transform
  }, [getConnectedSet]);

  // Animation loop
  useEffect(() => {
    const tick = () => {
      if (!convergedRef.current) {
        simulate();
        needsRedrawRef.current = true;
      }
      if (needsRedrawRef.current) {
        draw();
        needsRedrawRef.current = false;
      }
      animRef.current = requestAnimationFrame(tick);
    };
    animRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animRef.current);
  }, [simulate, draw]);

  // ResizeObserver for responsive sizing
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    const obs = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect;
        if (width > 0 && height > 0) {
          sizeRef.current = { w: width, h: height };
          needsRedrawRef.current = true;
        }
      }
    });
    obs.observe(container);
    const rect = container.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      sizeRef.current = { w: rect.width, h: rect.height };
    }
    return () => obs.disconnect();
  }, []);

  // Native wheel handler for zoom (avoids passive event issues)
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const handleWheel = (e: WheelEvent) => {
      e.preventDefault();
      const rect = canvas.getBoundingClientRect();
      const sx = e.clientX - rect.left;
      const sy = e.clientY - rect.top;
      const t = transformRef.current;
      const factor = e.deltaY < 0 ? 1.08 : 0.92;
      const newScale = Math.max(0.2, Math.min(5, t.scale * factor));
      t.x = sx - (sx - t.x) * (newScale / t.scale);
      t.y = sy - (sy - t.y) * (newScale / t.scale);
      t.scale = newScale;
      needsRedrawRef.current = true;
    };
    canvas.addEventListener("wheel", handleWheel, { passive: false });
    return () => canvas.removeEventListener("wheel", handleWheel);
  }, []);

  // --- Event Handlers ---

  const screenToWorld = useCallback(
    (sx: number, sy: number): [number, number] => {
      const t = transformRef.current;
      return [(sx - t.x) / t.scale, (sy - t.y) / t.scale];
    },
    [],
  );

  const getNodeAt = useCallback(
    (wx: number, wy: number): SimNode | null => {
      const nodes = nodesRef.current;
      for (let i = nodes.length - 1; i >= 0; i--) {
        const n = nodes[i];
        const style = NODE_STYLES[n.type] || DEFAULTS;
        if (hitTestNode(n.x, n.y, n.size, style.shape, wx, wy)) return n;
      }
      return null;
    },
    [],
  );

  const handleMouseDown = useCallback(
    (e: React.MouseEvent) => {
      const rect = canvasRef.current?.getBoundingClientRect();
      if (!rect) return;
      const sx = e.clientX - rect.left;
      const sy = e.clientY - rect.top;
      const [wx, wy] = screenToWorld(sx, sy);
      const node = getNodeAt(wx, wy);

      if (node) {
        dragRef.current = {
          type: "node",
          node,
          startX: wx,
          startY: wy,
          txStart: 0,
          tyStart: 0,
        };
        onNodeClick(node.id);
        convergedRef.current = false;
      } else {
        const t = transformRef.current;
        dragRef.current = {
          type: "pan",
          node: null,
          startX: sx,
          startY: sy,
          txStart: t.x,
          tyStart: t.y,
        };
      }
    },
    [screenToWorld, getNodeAt, onNodeClick],
  );

  const handleMouseMove = useCallback(
    (e: React.MouseEvent) => {
      const rect = canvasRef.current?.getBoundingClientRect();
      if (!rect) return;
      const canvas = canvasRef.current;
      const sx = e.clientX - rect.left;
      const sy = e.clientY - rect.top;
      const drag = dragRef.current;

      if (drag.type === "node" && drag.node) {
        const [wx, wy] = screenToWorld(sx, sy);
        drag.node.x = wx;
        drag.node.y = wy;
        drag.node.vx = 0;
        drag.node.vy = 0;
        convergedRef.current = false;
        needsRedrawRef.current = true;
        if (canvas) canvas.style.cursor = "grabbing";
      } else if (drag.type === "pan") {
        transformRef.current.x = drag.txStart + (sx - drag.startX);
        transformRef.current.y = drag.tyStart + (sy - drag.startY);
        needsRedrawRef.current = true;
        if (canvas) canvas.style.cursor = "grabbing";
      } else {
        // Hover detection
        const [wx, wy] = screenToWorld(sx, sy);
        const node = getNodeAt(wx, wy);
        const newHovered = node?.id || null;
        if (newHovered !== hoveredRef.current) {
          hoveredRef.current = newHovered;
          needsRedrawRef.current = true;
        }
        if (node) {
          setTooltip({
            x: sx + 14,
            y: sy - 10,
            label: node.label,
            type: node.type,
          });
          if (canvas) canvas.style.cursor = "pointer";
        } else {
          setTooltip(null);
          if (canvas) canvas.style.cursor = "grab";
        }
      }
    },
    [screenToWorld, getNodeAt],
  );

  const handleMouseUp = useCallback(() => {
    dragRef.current = {
      type: "none",
      node: null,
      startX: 0,
      startY: 0,
      txStart: 0,
      tyStart: 0,
    };
    const canvas = canvasRef.current;
    if (canvas && !hoveredRef.current) canvas.style.cursor = "grab";
  }, []);

  const handleMouseLeave = useCallback(() => {
    dragRef.current = {
      type: "none",
      node: null,
      startX: 0,
      startY: 0,
      txStart: 0,
      tyStart: 0,
    };
    hoveredRef.current = null;
    setTooltip(null);
    needsRedrawRef.current = true;
    const canvas = canvasRef.current;
    if (canvas) canvas.style.cursor = "grab";
  }, []);

  // Fit to view
  const fitToView = useCallback(() => {
    const nodes = nodesRef.current;
    if (nodes.length === 0) return;
    const { w, h } = sizeRef.current;

    let minX = Infinity,
      minY = Infinity,
      maxX = -Infinity,
      maxY = -Infinity;
    for (const n of nodes) {
      minX = Math.min(minX, n.x - n.size - 20);
      minY = Math.min(minY, n.y - n.size - 20);
      maxX = Math.max(maxX, n.x + n.size + 20);
      maxY = Math.max(maxY, n.y + n.size + 30);
    }

    const padding = 60;
    const gw = maxX - minX + padding * 2;
    const gh = maxY - minY + padding * 2;
    const scale = Math.min(w / gw, h / gh, 2);
    const graphCx = (minX + maxX) / 2;
    const graphCy = (minY + maxY) / 2;

    transformRef.current = {
      x: w / 2 - graphCx * scale,
      y: h / 2 - graphCy * scale,
      scale,
    };
    needsRedrawRef.current = true;
  }, []);

  // Reset layout
  const resetLayout = useCallback(() => {
    convergedRef.current = false;
    const { w, h } = sizeRef.current;
    const cx = w / 2,
      cy = h / 2;

    nodesRef.current.forEach((node, i) => {
      if (node.type === "skill") {
        node.x = cx;
        node.y = cy;
      } else {
        const angle = (i / nodesRef.current.length) * Math.PI * 2;
        const r = node.type === "theme" ? 130 : 220;
        node.x = cx + Math.cos(angle) * r;
        node.y = cy + Math.sin(angle) * r;
      }
      node.vx = 0;
      node.vy = 0;
    });

    transformRef.current = { x: 0, y: 0, scale: 1 };
    needsRedrawRef.current = true;
  }, []);

  return (
    <div ref={containerRef} className="relative w-full h-full overflow-hidden">
      <canvas
        ref={canvasRef}
        className="w-full h-full"
        style={{ cursor: "grab" }}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseLeave}
      />

      {/* Tooltip */}
      {tooltip && (
        <div
          className="absolute pointer-events-none bg-gray-900/95 border border-gray-700 rounded-lg px-3 py-2 shadow-xl backdrop-blur-sm z-10"
          style={{
            left: tooltip.x,
            top: tooltip.y,
            transform: "translateY(-100%)",
          }}
        >
          <div className="text-sm font-medium text-white">{tooltip.label}</div>
          <div className="text-xs text-gray-400 capitalize">
            {tooltip.type.replace("_", " ")}
          </div>
        </div>
      )}

      {/* Controls */}
      <div className="absolute top-3 right-3 flex flex-col gap-1.5 z-10">
        <button
          onClick={fitToView}
          className="p-1.5 bg-gray-800/80 hover:bg-gray-700/80 border border-gray-700 rounded-md text-gray-400 hover:text-white transition-colors backdrop-blur-sm"
          title="Fit to view"
        >
          <Maximize2 className="w-3.5 h-3.5" />
        </button>
        <button
          onClick={resetLayout}
          className="p-1.5 bg-gray-800/80 hover:bg-gray-700/80 border border-gray-700 rounded-md text-gray-400 hover:text-white transition-colors backdrop-blur-sm"
          title="Reset layout"
        >
          <RotateCcw className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Legend */}
      <div className="absolute bottom-3 left-3 bg-gray-900/80 border border-gray-800 rounded-lg p-2.5 backdrop-blur-sm z-10">
        <div className="text-[10px] text-gray-500 uppercase tracking-wider mb-1.5 font-medium">
          Node Types
        </div>
        <div className="space-y-1">
          {Object.entries(NODE_STYLES).map(([, style]) => (
            <div key={style.label} className="flex items-center gap-2">
              <div
                className="w-2.5 h-2.5 rounded-sm"
                style={{ backgroundColor: style.color }}
              />
              <span className="text-[11px] text-gray-400">{style.label}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
