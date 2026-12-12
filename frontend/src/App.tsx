import { Activity, ArrowUpRight, Barcode, BookOpen, CarTaxiFront, ChartNoAxesCombined, ChevronRight, CircleGauge, Database, GitBranch, Menu, Network, ShieldCheck, Workflow, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Empty, PageIntro, tlcSource } from './components/Ui';
import { emptyFilters, type Filters } from './data/analytics';
import { dateLabel } from './data/display';
import { useSnapshot } from './data/useSnapshot';
import { DashboardView } from './views/DashboardView';
import { PipelineView } from './views/PipelineView';
import { QualityView } from './views/QualityView';
import { ApiView, ArchitectureView, DocsView, SqlView } from './views/ReferenceViews';

const pages = {
  overview: { title: 'Executive dashboard', nav: 'Executive dashboard', icon: CircleGauge },
  demand: { title: 'Demand analytics', nav: 'Demand analytics', icon: ChartNoAxesCombined },
  pipeline: { title: 'Data engineering pipeline', nav: 'Data pipeline', icon: Workflow },
  quality: { title: 'Data quality', nav: 'Data quality', icon: ShieldCheck },
  sql: { title: 'SQL analytics', nav: 'SQL analytics', icon: Database },
  api: { title: 'API documentation', nav: 'API documentation', icon: Barcode },
  architecture: { title: 'Architecture', nav: 'Architecture', icon: Network },
  documentation: { title: 'Project documentation', nav: 'Project documentation', icon: BookOpen },
};

type Page = keyof typeof pages;
const navigation: Array<{ label: string; pages: Page[] }> = [
  { label: 'Analytics', pages: ['overview', 'demand'] },
  { label: 'Engineering', pages: ['pipeline', 'quality', 'sql', 'api'] },
  { label: 'Project', pages: ['architecture', 'documentation'] },
];

function currentPage(): Page {
  const hash = window.location.hash.slice(1);
  return Object.hasOwn(pages, hash) ? hash as Page : 'overview';
}

function githubRepository(value?: string) {
  return value && /^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/?$/i.test(value) ? value.replace(/\/$/, '') : undefined;
}

export default function App() {
  const [page, setPage] = useState<Page>(currentPage);
  const [filters, setFilters] = useState<Filters>(emptyFilters);
  const [navigationOpen, setNavigationOpen] = useState(false);
  const menuButton = useRef<HTMLButtonElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  const main = useRef<HTMLElement>(null);
  const { snapshot, boundaries, state, retry } = useSnapshot();
  const repository = githubRepository(snapshot?.repository) ?? githubRepository(import.meta.env.VITE_REPOSITORY_URL);

  useEffect(() => {
    function navigate() {
      setPage(currentPage());
      setNavigationOpen(false);
      window.scrollTo(0, 0);
      main.current?.focus({ preventScroll: true });
    }
    window.addEventListener('hashchange', navigate);
    return () => window.removeEventListener('hashchange', navigate);
  }, []);

  useEffect(() => {
    document.title = `${page === 'overview' ? 'TripPulse | NYC Taxi Demand Analytics' : `${pages[page].title} | TripPulse`}`;
  }, [page]);

  useEffect(() => {
    if (!navigationOpen) return;
    closeButton.current?.focus();
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') closeNavigation();
    }
    window.addEventListener('keydown', closeOnEscape);
    return () => window.removeEventListener('keydown', closeOnEscape);
  }, [navigationOpen]);

  function closeNavigation() {
    setNavigationOpen(false);
    menuButton.current?.focus();
  }

  let content;
  if (page === 'architecture') content = <ArchitectureView repository={repository} />;
  else if (page === 'documentation') content = <DocsView repository={repository} dashboard={snapshot} />;
  else if (!snapshot) content = <>
    <PageIntro title={pages[page].title} description="NYC Yellow Taxi Trip Record Data and batch pipeline evidence." />
    {state === 'loading' ? <div className="loading-panel" role="status">Loading pipeline snapshot…</div> : <Empty title="No snapshot available">
      <p>The dashboard needs a generated TripPulse release. Run the project export locally or open the GitHub Pages release.</p>
      <button type="button" className="button secondary" onClick={retry}>Retry loading</button>
    </Empty>}
  </>;
  else if (page === 'overview' || page === 'demand') content = <DashboardView dashboard={snapshot} boundaries={boundaries} demand={page === 'demand'} filters={filters} setFilters={setFilters} />;
  else if (page === 'pipeline') content = <PipelineView dashboard={snapshot} />;
  else if (page === 'quality') content = <QualityView dashboard={snapshot} />;
  else if (page === 'sql') content = <SqlView dashboard={snapshot} />;
  else content = <ApiView dashboard={snapshot} />;

  return <div className="app-layout">
    <button type="button" className="skip-link" onClick={() => main.current?.focus()}>Skip to dashboard content</button>
    {navigationOpen && <button className="drawer-overlay" type="button" aria-label="Dismiss navigation" onClick={closeNavigation} />}
    <aside className={`sidebar ${navigationOpen ? 'sidebar-open' : ''}`} id="primary-navigation">
      <div className="sidebar-heading">
        <a className="brand" href="#overview" onClick={() => setNavigationOpen(false)}>
          <span className="brand-icon"><CarTaxiFront aria-hidden="true" size={23} /></span>
          <span><strong>TripPulse</strong><small>NYC TAXI ANALYTICS</small></span>
        </a>
        <button ref={closeButton} type="button" className="icon-button close-navigation" onClick={closeNavigation} aria-label="Close navigation"><X size={19} aria-hidden="true" /></button>
      </div>
      <nav aria-label="Main navigation">
        {navigation.map((group) => <div className="nav-group" key={group.label}>
          <h2>{group.label}</h2>
          {group.pages.map((key) => {
            const { icon: Icon, nav } = pages[key];
            return <a key={key} href={`#${key}`} aria-current={page === key ? 'page' : undefined} onClick={() => setNavigationOpen(false)}>
              <Icon size={17} aria-hidden="true" /><span>{nav}</span>{page === key && <ChevronRight size={15} className="active-arrow" aria-hidden="true" />}
            </a>;
          })}
        </div>)}
      </nav>
      <div className="sidebar-source">
        <div className="sidebar-source-label"><Activity size={16} aria-hidden="true" /> Data source</div>
        <a href={tlcSource} target="_blank" rel="noreferrer">NYC Taxi &amp; Limousine Commission <ArrowUpRight size={13} aria-hidden="true" /></a>
      </div>
    </aside>

    <div className="workspace">
      <header className="topbar">
        <div className="breadcrumbs">
          <button ref={menuButton} type="button" className="icon-button open-navigation" aria-label="Open navigation" aria-expanded={navigationOpen} aria-controls="primary-navigation" onClick={() => setNavigationOpen(true)}><Menu size={22} aria-hidden="true" /></button>
          <span className="breadcrumb-project">TripPulse</span><ChevronRight size={15} className="breadcrumb-separator" aria-hidden="true" /><span className="breadcrumb-current">{pages[page].nav}</span>
        </div>
        <div className="topbar-actions">
          {snapshot && <span className="snapshot-marker"><i aria-hidden="true" /> Pipeline snapshot</span>}
          {repository && <a aria-label="GitHub repository" className="topbar-link" href={repository} target="_blank" rel="noreferrer"><GitBranch size={16} aria-hidden="true" /><span>Repository</span><ArrowUpRight size={14} aria-hidden="true" /></a>}
        </div>
      </header>
      <main className="main-content" id="main-content" ref={main} tabIndex={-1}>{content}
        <footer className="footer"><span>TripPulse · NYC Taxi Demand Analytics</span>{snapshot && <span>Snapshot generated {dateLabel(snapshot.generatedAt)} · UTC</span>}</footer>
      </main>
    </div>
  </div>;
}
