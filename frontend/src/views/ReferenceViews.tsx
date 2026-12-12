import { ArrowRight, BookOpen, Braces, CodeXml, Database, FileCheck2, FileText, GitBranch, Layers3, RadioTower, SquareTerminal, Workflow } from 'lucide-react';
import { useMemo, useState } from 'react';
import { CopyButton, DataTable, Empty, ExternalLink, PageIntro, Panel, ResultTable, tlcSource } from '../components/Ui';
import { integer, percent } from '../data/display';
import type { Dashboard } from '../data/types';

const sqlPatterns = /(--[^\n]*|\/\*[\s\S]*?\*\/|'(?:''|[^'])*'|\b(?:WITH|RECURSIVE|AS|SELECT|DISTINCT|FROM|JOIN|INNER|LEFT|RIGHT|CROSS|ON|WHERE|AND|OR|NULL|IS|NOT|IN|EXISTS|BETWEEN|GROUP|BY|HAVING|ORDER|ASC|DESC|COALESCE|NULLIF|OVER|PARTITION|LIMIT|OFFSET|COUNT|SUM|AVG|ROUND|CAST|EXTRACT|RANK|DENSE_RANK|ROW_NUMBER|LAG|LEAD|CASE|WHEN|THEN|ELSE|END|UNION|ALL|FILTER)\b|\b\d+(?:\.\d+)?\b)/gi;

function SqlCode({ query }: { query: string }) {
  return <pre className="code-block sql-code"><code>{query.split(sqlPatterns).map((part, index) => {
    if (index % 2 === 0) return part;
    const style = part.startsWith('--') || part.startsWith('/*') ? 'comment' : part.startsWith("'") ? 'string' : /^\d/.test(part) ? 'number' : 'keyword';
    return <span key={index} className={`sql-${style}`}>{part}</span>;
  })}</code></pre>;
}

function JsonCode({ value }: { value: unknown }) {
  return <pre className="code-block"><code>{JSON.stringify(value, null, 2)}</code></pre>;
}

export function SqlView({ dashboard }: { dashboard: Dashboard }) {
  const [selection, setSelection] = useState(0);
  const item = dashboard.sql[selection];
  return <>
    <PageIntro title="SQL analytics" description="Read the queries and their recorded PostgreSQL results from the published warehouse snapshot.">
      <ExternalLink href={`${dashboard.repository}/blob/main/database/queries/analytics.sql`}>SQL source</ExternalLink>
    </PageIntro>
    {item ? <div className="reference-layout">
      <aside className="picker" aria-label="SQL queries">
        {dashboard.sql.map((query, index) => <button key={query.title} type="button" aria-pressed={selection === index} onClick={() => setSelection(index)}><Database size={17} aria-hidden="true" />{query.title}</button>)}
      </aside>
      <div className="reference-content">
        <Panel title={item.title} action={<CopyButton key={item.title} value={item.query} label="Copy SQL" />}><SqlCode query={item.query} /></Panel>
        <Panel title="Recorded results" description={`${integer(item.rows.length)} rows captured during export.`}><ResultTable rows={item.rows} /></Panel>
      </div>
    </div> : <Empty title="No SQL results available">Run the warehouse export to capture the query results.</Empty>}
  </>;
}

export function ApiView({ dashboard }: { dashboard: Dashboard }) {
  const { openapi, responses } = dashboard.api;
  const paths = useMemo(() => [...new Set([...Object.keys(openapi.paths ?? {}), ...Object.keys(responses)])].filter((key) => key.startsWith('/api/v1/')).sort(), [openapi, responses]);
  const [selection, setSelection] = useState<string>();
  const path = selection ?? paths[0];
  const operation = openapi.paths?.[path]?.get;
  const capture = responses[path];
  const statuses = Object.entries(operation?.responses ?? {});
  const javaTests = dashboard.testing.java;
  const request = `curl 'http://localhost:8080${path?.replace('{id}', '1') ?? ''}'`;

  return <>
    <PageIntro title="API documentation" description="Explore the Spring Boot API contract and responses captured during the pipeline run.">
      <ExternalLink href="http://localhost:8080/swagger-ui/index.html">Local Swagger UI</ExternalLink>
    </PageIntro>
    <div className="advisory"><RadioTower size={18} aria-hidden="true" /><div><strong>Recorded API demonstration</strong><p>GitHub Pages serves captured responses. Start the backend locally to send live requests through Swagger UI.</p></div></div>
    {javaTests && <Panel title="API test results">
      <DataTable headers={['Test suite', 'Tests', 'Failures', 'Line coverage']} rows={[[
        'Java backend', integer(javaTests.tests), integer(javaTests.failures), percent(javaTests.coverage),
      ]]} />
    </Panel>}
    {path ? <div className="reference-layout api-layout">
      <aside className="picker" aria-label="API endpoints">{paths.map((endpoint) => <button key={endpoint} type="button" aria-pressed={endpoint === path} onClick={() => setSelection(endpoint)}>
        <span className="method">GET</span><span>{endpoint.replace('/api/v1/', '')}</span>
      </button>)}</aside>
      <div className="reference-content">
        <Panel title={operation?.summary ?? path} description={operation?.description} action={<span className="method">GET</span>}>
          {operation?.summary && <code className="api-path">{path}</code>}
          <h3 className="subheading">Request parameters</h3>
          <DataTable headers={['Parameter', 'Location', 'Required', 'Schema', 'Description']} emptyMessage="This endpoint has no documented parameters." rows={(operation?.parameters ?? []).map((parameter) => [
            parameter.name ?? parameter.$ref ?? '—', parameter.in ?? '—', parameter.required ? 'Yes' : 'No',
            parameter.schema ? <code>{JSON.stringify(parameter.schema)}</code> : '—', parameter.description ?? '—',
          ])} />
          <div className="inline-heading"><h3 className="subheading">Example local request</h3><CopyButton key={path} value={request} label="Copy request" /></div>
          <pre className="code-block"><code>{request}</code></pre>
          <h3 className="subheading">Response schemas</h3>
          {statuses.length ? statuses.map(([status, schema]) => <details key={status} className="response-details"><summary>HTTP {status}{schema.description && ` · ${schema.description}`}</summary>
            {schema.content ? <JsonCode value={schema.content} /> : <p>No response body schema was recorded for this status.</p>}
          </details>) : <p className="empty-note">No response schema was captured for this endpoint.</p>}
          {Object.keys(openapi.components?.schemas ?? {}).length > 0 && <details className="response-details"><summary>OpenAPI schema definitions</summary><JsonCode value={openapi.components?.schemas} /></details>}
        </Panel>
        <Panel title="Captured response" description="Response stored during the published pipeline execution.">
          {capture !== undefined ? <JsonCode value={capture} /> : <p className="empty-note">No response was captured for this endpoint.</p>}
        </Panel>
      </div>
    </div> : <Empty title="No API capture available">Run the backend export to capture its OpenAPI contract and aggregate responses.</Empty>}
  </>;
}

const warehouseNodes = [
  { name: 'NYC TLC data', details: 'Official Yellow Taxi Parquet and Taxi Zone Lookup', icon: Layers3 },
  { name: 'Python extraction', details: 'Source downloads, integrity and reproducible sampling', icon: SquareTerminal },
  { name: 'PySpark transformation', details: 'Typed validation, cleaning and record fingerprints', icon: Braces },
  { name: 'PostgreSQL warehouse', details: 'Staging, dimensions, facts, audit and analytics', icon: Database },
];
const deliveryNodes = [
  { name: 'Spring Boot REST API', details: 'Read-only endpoints and OpenAPI on a running backend', icon: CodeXml },
  { name: 'React analytics', details: 'Interactive charts over validated aggregate exports', icon: Layers3 },
  { name: 'GitHub Pages', details: 'Versioned static site and recorded API responses', icon: GitBranch },
];

export function ArchitectureView({ repository }: { repository?: string }) {
  return <>
    <PageIntro title="Architecture" description="How the official TLC source becomes a verified, browser-ready analytics release.">
      {repository && <ExternalLink href={`${repository}/tree/main/docs/architecture`}>Architecture notes</ExternalLink>}
    </PageIntro>
    <Panel title="Source to warehouse" description="Airflow schedules and tracks the extraction, transformation, load and export stages.">
      <div className="orchestration"><Workflow size={23} aria-hidden="true" /><div><h3>Apache Airflow orchestration</h3><p>Monthly schedule, historical backfills, retries, reconciliation and release exports.</p></div></div>
      <ol className="architecture-flow">{warehouseNodes.map(({ name, details, icon: Icon }) => <li key={name}>
        <div className="architecture-node"><span><Icon size={21} aria-hidden="true" /></span><h3>{name}</h3><p>{details}</p></div><ArrowRight className="flow-arrow" size={18} aria-hidden="true" />
      </li>)}</ol>
    </Panel>
    <Panel title="Warehouse to dashboard" description="GitHub Actions validates exports from PostgreSQL and the Java service before publication.">
      <ol className="architecture-flow delivery-flow">{deliveryNodes.map(({ name, details, icon: Icon }) => <li key={name}>
        <div className="architecture-node"><span><Icon size={21} aria-hidden="true" /></span><h3>{name}</h3><p>{details}</p></div><ArrowRight className="flow-arrow" size={18} aria-hidden="true" />
      </li>)}</ol>
      <p className="panel-note">The locally running Spring Boot API reads the warehouse directly. The public React dashboard reads generated snapshot files packaged with the Pages build.</p>
    </Panel>
  </>;
}

export function DocsView({ repository, dashboard }: { repository?: string; dashboard?: Dashboard }) {
  const documents = repository ? [
    { label: 'GitHub repository', href: repository, caption: 'Project overview and setup', icon: GitBranch },
    { label: 'Source code', href: `${repository}/tree/main`, caption: 'Browse the platform implementation', icon: CodeXml },
    { label: 'Database ER diagram', href: `${repository}/blob/main/docs/database/README.md`, caption: 'Warehouse relationships and data dictionary', icon: Database },
    { label: 'Airflow DAG', href: `${repository}/blob/main/airflow/dags/nyc_taxi_monthly_etl.py`, caption: 'Schedule and task dependencies', icon: Workflow },
    { label: 'SQL queries', href: `${repository}/blob/main/database/queries/analytics.sql`, caption: 'Warehouse analysis source', icon: SquareTerminal },
    { label: 'API reference', href: `${repository}/blob/main/docs/api/README.md`, caption: 'Local service and Swagger documentation', icon: Braces },
    { label: 'Testing reports', href: `${repository}/tree/main/reports/testing`, caption: 'Coverage and integration evidence', icon: FileCheck2 },
    { label: 'Rerun report', href: `${repository}/tree/main/reports/reconciliation`, caption: 'Historical loads and idempotency evidence', icon: FileText },
    { label: 'GitHub Actions executions', href: dashboard?.workflowUrl ?? `${repository}/actions`, caption: 'GitHub Actions run and artifacts', icon: RadioTower },
    { label: 'Operational runbook', href: `${repository}/blob/main/docs/runbooks/operations.md`, caption: 'Recovery and troubleshooting', icon: BookOpen },
  ] : [];
  return <>
    <PageIntro title="Project documentation" description="Source code, data provenance, testing and operational guidance." />
    <div className="docs-grid">{[...documents, { label: 'Official NYC TLC data', href: tlcSource, caption: 'Yellow Taxi Trip Record Data and zone documentation', icon: Database }].map(({ label, href, caption, icon: Icon }) => <div className="doc-card" key={label}>
      <span className="doc-icon"><Icon size={22} aria-hidden="true" /></span><div><ExternalLink className="doc-link" href={href}>{label}</ExternalLink><p>{caption}</p></div>
    </div>)}</div>
    {dashboard && Object.keys(dashboard.testing).length > 0 && <Panel title="Published test evidence" description="Recorded suite results associated with this release.">
      <DataTable headers={['Suite', 'Tests', 'Failures', 'Line coverage']}
        rows={Object.entries(dashboard.testing).map(([suite, result]) => [({ python: 'Python', java: 'Java', frontend: 'Frontend' })[suite as keyof Dashboard['testing']], integer(result.tests), integer(result.failures), percent(result.coverage)])} />
    </Panel>}
    <Panel title="About TripPulse"><p className="about">Built by <strong>Sundaram Pandey</strong> to demonstrate reproducible batch engineering, analytical SQL, Java services and data visualization on NYC Yellow Taxi Trip Record Data.</p></Panel>
  </>;
}
