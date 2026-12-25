export const fmt = (n?: number | null) => (n == null ? "—" : n.toFixed(2));
export type Quote = {
  connected?: boolean;
  status: string;
  tick?: number;
  bid?: number;
  ask?: number;
  spread?: number;
  age?: number;
  session?: string;
  latest?: { time: number };
  server_time?: number;
};
export type Level = {
  confirmed?: number;
  last?: number;
  id: string;
  role: string;
  lower: number;
  upper: number;
  grade: string;
  distance: number;
  atr_distance: number;
  touches: number;
  frame: string;
  state: string;
  invalidation: string;
};
export type Change = {
  id: string;
  kind: string;
  at: number;
  level: number;
  frame: string;
  side: number;
  points: number;
  why: Record<string, number>;
};
export type Snapshot = {
  snapshot_id?: string;
  candle_audit?: {
    version: string;
    name: string | null;
    body_ticks: number;
    range_ticks: number;
  } | null;
  families: {
    strength?: string;
    volatility?: string;
    up: string[];
    down: string[];
    groups: Record<string, number | null>;
    eligible: string[];
    constraints: string[];
    frames: Record<string, string[]>;
  };
  comparison: Rule13[];
  study: Record<string, Study13>;
  frame: string;
  mode: string;
  as_of: number;
  status: string;
  quote?: Quote;
  session: string;
  broker_zone?: string;
  change?: number;
  spread_median?: number;
  latest?: { close: number; end: number };
  bars: (Record<string, number> & {
    time: number;
    open: number;
    high: number;
    low: number;
    close: number;
  })[];
  levels: Level[];
  marks: {
    at?: number;
    time: number;
    origin?: number;
    kind: string;
    layer: string;
    side: number;
    level: number;
  }[];
  areas: {
    id: string;
    low: number;
    high: number;
    mid: number;
    kind: string;
    origin?: number;
  }[];
  fibonacci?: Record<string, number>;
  matrix: {
    frame: string;
    last: number;
    bars: number;
    late: boolean;
    volatility?: string;
    transition: boolean;
    direction: number | null;
    sequence: string[];
    latest?: { kind: string; level: number; side: number };
    technical: {
      momentum?: string;
      strength: string;
      regime: string;
      trend: string;
      reason: string;
    };
    pattern?: {
      name: string;
      state: string;
      levels: number[];
      formation: number;
      confirmation?: number;
      anchors?: { time: number; price: number }[];
      id: string;
    };
    values: Record<string, number>;
  }[];
  brief: {
    summary: string;
    observations: string[];
    monitor: string[];
    invalid: string[];
    near?: string;
    conflicts?: string[];
  };
  warnings: string[];
  priority: Change[];
  timeline: Change[];
  total: number;
  scenarios: {
    name: string;
    missing: string;
    condition?: string;
    invalidation?: string;
    context?: string;
    support?: string;
    contradiction?: string[];
  }[];
};
export type Rule13 = {
  id: string;
  name: string;
  status: string;
  side: number;
  score: number;
  passed: string[];
  missing: string[];
  invalidation?: number;
  boundary?: number;
  explanation: string;
  trigger: string[];
  risks: string[];
  contradictions: string[];
};
export type Study13 = {
  category: string;
  closed: number;
  expectancy: number | null;
  ci?: { expectancy?: number[] };
  meanCostR?: number;
  total: number;
  grossR: number;
};
