import { CalendarDays, CheckCircle2, Clock3, History, Workflow } from 'lucide-react';
import { DataTable, ExternalLink, Metric, PageIntro, Panel, Status } from '../components/Ui';
import { durationLabel, integer, monthLabel, readableKey, timeLabel } from '../data/display';
import type { Dashboard } from '../data/types';

export const processingStages = [
  { name: 'Extract and verify', detail: 'Check source availability, download TLC Parquet files, verify file integrity and validate the schema.' },
  { name: 'Sample and transform', detail: 'Sample each month deterministically, normalize typed columns in PySpark, validate trips and fingerprint record identities.' },
  { name: 'Load and reconcile', detail: 'Load staging, dimensions and facts in PostgreSQL. Reconcile accepted, rejected and duplicate counts with the source sample.' },
  { name: 'Aggregate and export', detail: 'Refresh analytics, export dashboard data and record pipeline execution evidence.' },
];

export function PipelineView({ dashboard }: { dashboard: Dashboard }) {
  const { batches, executionHistory, rerun, workflowUrl } = dashboard;
  const lastSuccess = [...batches, ...executionHistory].filter((record) => ['success', 'succeeded', 'completed'].includes(record.status.toLowerCase()))
    .map((record) => record.finishedAt).filter((value): value is string => Boolean(value)).sort().at(-1);
  const successful = batches.filter((record) => ['success', 'succeeded', 'completed'].includes(record.status.toLowerCase())).length;
  const checks = [...new Set([...Object.keys(rerun.before ?? {}), ...Object.keys(rerun.after ?? {})])];

  return <>
    <PageIntro title="Data engineering pipeline" description="Airflow executions, batch reconciliation and rerun evidence from the published snapshot.">
      <ExternalLink href={workflowUrl || `${dashboard.repository}/actions`}>Workflow execution</ExternalLink>
    </PageIntro>
    <div className="metrics-grid grid-three">
      <Metric icon={CalendarDays} label="Successful monthly batches" value={integer(successful)} />
      <Metric icon={Clock3} label="Last successful execution" value={timeLabel(lastSuccess)} tone="text-metric" />
      <Metric icon={History} label="Recorded executions" value={integer(executionHistory.length)} />
    </div>

    <Panel title="Historical backfill" description="Published results for each monthly dataset batch.">
      <DataTable headers={['Dataset month', 'Status', 'Input', 'Accepted', 'Rejected', 'Duplicates', 'Duration', 'Completed at']}
        rows={batches.map((batch) => [monthLabel(batch.month), <Status value={batch.status} />, integer(batch.input), integer(batch.accepted), integer(batch.rejected), integer(batch.duplicates), durationLabel(batch.durationSeconds), timeLabel(batch.finishedAt)])} />
    </Panel>

    <Panel title="Processing stages" description="The nyc_taxi_monthly_etl DAG coordinates the stages and records task outcomes." action={<Workflow size={19} aria-hidden="true" />}>
      <ol className="stages">{processingStages.map((stage) => <li key={stage.name}><span className="stage-dot" aria-hidden="true" /><div><h3>{stage.name}</h3><p>{stage.detail}</p></div></li>)}</ol>
    </Panel>

    <Panel title="Idempotent rerun verification" description="Warehouse fingerprints and analytics before and after replaying the historical batches."
      action={<Status value={rerun.passed ? 'passed' : 'verification_failed'} />}>
      {rerun.runs !== undefined && <p className="panel-note"><CheckCircle2 aria-hidden="true" size={16} /> {integer(rerun.runs)} executions evaluated by the rerun check.</p>}
      {rerun.insertedOnRerun !== undefined && <DataTable headers={['Check', 'Measured result']} rows={[
        ['Records inserted on rerun', integer(rerun.insertedOnRerun)],
        ['Initial backfill duration', durationLabel(rerun.initialDurationSeconds)],
        ['Rerun duration', durationLabel(rerun.rerunDurationSeconds)],
      ]} />}
      <DataTable headers={['Check', 'Before rerun', 'After rerun']}
        rows={checks.map((key) => [readableKey(key), <code className="hash-text">{String(rerun.before?.[key] ?? '—')}</code>, <code className="hash-text">{String(rerun.after?.[key] ?? '—')}</code>])} />
    </Panel>

    <Panel title="Execution history" description="Audit entries for each original run and rerun.">
      <DataTable headers={['Run ID', 'Month', 'Status', 'Started at', 'Completed at', 'Duration']}
        rows={executionHistory.map((run) => [<code>{run.runId}</code>, monthLabel(run.month), <Status value={run.status} />, timeLabel(run.startedAt), timeLabel(run.finishedAt), durationLabel(run.durationSeconds)])} />
    </Panel>
  </>;
}
