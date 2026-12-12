// Small deterministic data set used only by the unit and browser test runners.
export const dashboard = {
  generatedAt: '2024-07-01T18:30:00Z',
  repository: 'https://github.com/example/trippulse-data-engineering',
  workflowUrl: 'https://github.com/example/trippulse-data-engineering/actions',
  summary: { input: 24, accepted: 20, rejected: 3, duplicates: 1, months: 2 },
  zones: [
    { id: 132, name: 'JFK Airport', borough: 'Queens' },
    { id: 161, name: 'Midtown Center', borough: 'Manhattan' },
  ],
  payments: [{ id: 1, name: 'Credit Card' }, { id: 2, name: 'Cash' }],
  cube: [
    ['2024-01', 132, 2, 17, 1, 9, 45, 3600, 108, 126],
    ['2024-01', 161, 5, 8, 2, 5, 20, 2700, 48, 63],
    ['2024-02', 132, 3, 17, 1, 4, 24, 2400, 25, 33],
    ['2024-02', 161, 2, 23, 2, 2, 2, 300, 12, 16],
  ] as const,
  batches: [
    { month: '2024-01', status: 'success', input: 17, accepted: 14, rejected: 2, duplicates: 1, durationSeconds: 35, finishedAt: '2024-07-01T18:00:00Z', runId: 'january' },
    { month: '2024-02', status: 'success', input: 7, accepted: 6, rejected: 1, duplicates: 0, durationSeconds: 32, finishedAt: '2024-07-01T18:30:00Z', runId: 'february' },
  ],
  quality: { rejectionReasons: [{ reason: 'missing_required_value', count: 2 }, { reason: 'invalid_timestamp', count: 1 }] },
  executionHistory: [{ month: '2024-01', status: 'success', runId: 'january', finishedAt: '2024-07-01T18:00:00Z' }],
  rerun: { passed: true, before: { count: 20 }, after: { count: 20 }, runs: 4 },
  api: {
    openapi: { paths: { '/api/v1/health': { get: { summary: 'Service health', responses: { 200: { description: 'Healthy' } } } } } },
    responses: { '/api/v1/health': { status: 'UP' } },
  },
  sql: [{ title: 'Monthly demand', query: 'SELECT month, COUNT(*)\nFROM trips\nGROUP BY month;', rows: [{ month: '2024-01', trips: 14 }] }],
  testing: { java: { tests: 12, failures: 0 } },
};

export const geojson = {
  type: 'FeatureCollection',
  features: [
    { type: 'Feature', properties: { LocationID: 132 }, geometry: { type: 'Polygon', coordinates: [[[-73.84, 40.62], [-73.77, 40.62], [-73.77, 40.67], [-73.84, 40.67], [-73.84, 40.62]]] } },
    { type: 'Feature', properties: { LocationID: 161 }, geometry: { type: 'Polygon', coordinates: [[[-74.0, 40.74], [-73.96, 40.74], [-73.96, 40.77], [-74.0, 40.77], [-74.0, 40.74]]] } },
  ],
};
