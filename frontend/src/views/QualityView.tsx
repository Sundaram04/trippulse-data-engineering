import { CircleCheck, CircleSlash, CopyMinus, ShieldCheck } from 'lucide-react';
import { DataTable, Metric, PageIntro, Panel, Status } from '../components/Ui';
import { qualityRate } from '../data/analytics';
import { integer, monthLabel, percent, readableKey } from '../data/display';
import type { Dashboard } from '../data/types';

export function QualityView({ dashboard }: { dashboard: Dashboard }) {
  const { summary, quality, batches } = dashboard;
  const trends = quality.trends ?? batches;
  const rejectionReasons = [...quality.rejectionReasons].sort((first, second) => second.count - first.count || first.reason.localeCompare(second.reason));
  const missing = rejectionReasons.filter(({ reason }) => /missing|null|required/i.test(reason));
  const missingCount = missing.reduce((total, reason) => total + reason.count, 0);

  return <>
    <PageIntro title="Data quality" description="See how the pipeline accounted for every sampled source record." />
    <div className="metrics-grid grid-four">
      <Metric icon={ShieldCheck} label="Accepted share" value={percent(qualityRate(summary))} hint="Unique accepted / input" />
      <Metric icon={CircleCheck} label="Valid records" value={integer(summary.accepted)} />
      <Metric icon={CircleSlash} label="Rejected records" value={integer(summary.rejected)} />
      <Metric icon={CopyMinus} label="Duplicate records" value={integer(summary.duplicates)} hint={summary.input > 0 ? `${percent(100 * summary.duplicates / summary.input)} of sampled input` : undefined} />
    </div>

    <div className="panels-two">
      <Panel title="Rejection reasons" description="Counts grouped by the validation reason selected for each rejected record.">
        <div className="quality-bars">{rejectionReasons.map((entry) => <div className="quality-bar" key={entry.reason}>
          <div><span>{readableKey(entry.reason)}</span><strong>{integer(entry.count)}</strong></div>
          <meter min="0" max={Math.max(1, summary.rejected, entry.count)} value={entry.count} aria-label={readableKey(entry.reason)} />
        </div>)}</div>
        {!rejectionReasons.length && <p className="empty-note">No rejection reasons recorded for this snapshot.</p>}
      </Panel>
      <Panel title="Missing values" description="Required trip attributes recorded as missing during validation.">
        <p className="quality-highlight">{integer(missingCount)} <span>rejections</span></p>
        <DataTable headers={['Missing value reason', 'Records']} rows={missing.map((entry) => [readableKey(entry.reason), integer(entry.count)])} emptyMessage="No missing-value rejection reasons were recorded." />
      </Panel>
    </div>

    <Panel title="Monthly data quality" description="The accepted share is calculated independently for each published batch.">
      <div className="quality-bars trend-bars">{trends.map((batch) => {
        const rate = qualityRate(batch);
        return <div className="quality-bar" key={batch.month}><div><span>{monthLabel(batch.month)}</span><strong>{percent(rate)}</strong></div>
          <meter min="0" max="100" value={rate ?? 0} aria-label={`${monthLabel(batch.month)} accepted share`} />
        </div>;
      })}</div>
    </Panel>

    <Panel title="Record reconciliation" description="Input equals accepted unique records plus rejected records plus duplicate records.">
      <DataTable headers={['Dataset month', 'Input', 'Accepted', 'Rejected', 'Duplicates', 'Check']}
        rows={trends.map((batch) => [monthLabel(batch.month), integer(batch.input), integer(batch.accepted), integer(batch.rejected), integer(batch.duplicates), <Status value={batch.input === batch.accepted + batch.rejected + batch.duplicates ? 'passed' : 'mismatch'} />])} />
      <p className="panel-note">Records rejected by validation were counted separately from accepted-trip duplicate candidates.</p>
    </Panel>
    {quality.metrics && quality.metrics.length > 0 && <Panel title="Recorded validation metrics" description="Checks persisted to the warehouse audit table during the historical backfill.">
      <DataTable headers={['Dataset month', 'Validation metric', 'Records']} rows={quality.metrics.map((metric) => [monthLabel(metric.month), readableKey(metric.name), integer(metric.count)])} />
    </Panel>}
  </>;
}
