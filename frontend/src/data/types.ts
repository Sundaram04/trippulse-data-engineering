export type Row = Record<string, unknown>;

export type CubeRow = readonly [
  month: string, pickupZone: number, weekday: number, hour: number,
  payment: number, count: number, distanceSum: number, durationSum: number,
  fareSum: number, totalSum: number,
];

export interface TripZone { id: number; name: string; borough: string }
export interface Payment { id: number; name: string }
export interface RecordCounts { input: number; accepted: number; rejected: number; duplicates: number }
export interface Batch extends RecordCounts {
  month: string;
  status: string;
  durationSeconds?: number | null;
  finishedAt?: string | null;
  runId?: string;
}
export interface Execution {
  month: string;
  status: string;
  runId: string;
  startedAt?: string | null;
  finishedAt?: string | null;
  durationSeconds?: number | null;
}
export interface OpenApiOperation {
  summary?: string;
  description?: string;
  parameters?: Array<{ name?: string; in?: string; required?: boolean; description?: string; schema?: unknown; $ref?: string }>;
  responses?: Record<string, { description?: string; content?: Record<string, { schema?: unknown }> }>;
}
export type OpenApi = {
  paths?: Record<string, { get?: OpenApiOperation }>;
  components?: { schemas?: Record<string, unknown> };
};
export interface TestEvidence { tests?: number; failures?: number; coverage?: number | null }

export interface Dashboard {
  generatedAt: string;
  repository: string;
  workflowUrl: string;
  summary: RecordCounts & { months: number };
  zones: readonly TripZone[];
  payments: readonly Payment[];
  cube: readonly CubeRow[];
  batches: readonly Batch[];
  quality: {
    rejectionReasons: readonly { reason: string; count: number }[];
    trends?: readonly (RecordCounts & { month: string })[];
    metrics?: readonly { month: string; name: string; count: number }[];
  };
  executionHistory: readonly Execution[];
  rerun: { passed: boolean; before?: Row; after?: Row; runs?: number; insertedOnRerun?: number; initialDurationSeconds?: number; rerunDurationSeconds?: number };
  api: { openapi: OpenApi; responses: Record<string, unknown> };
  sql: readonly { title: string; query: string; rows: readonly Row[] }[];
  testing: Partial<Record<'python' | 'java' | 'frontend', TestEvidence>>;
}

export interface ZoneBoundaries {
  type: 'FeatureCollection';
  features: Array<{
    type: 'Feature';
    properties: Record<string, unknown>;
    geometry: { type: string; coordinates: unknown };
  }>;
}
