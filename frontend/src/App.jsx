import React, { useMemo, useState } from 'react';
import sampleCsv from '../../samples/ecommerce.csv?raw';
import { parseCsv, renderDiagram } from './api';
import CsvUpload from './CsvUpload';
import ErdDiagram from './ErdDiagram';
import ErdSvgViewer from './ErdSvgViewer';
import ExportButtons from './ExportButtons';
import GetData from './GetData';
import Legend from './Legend';
import TableFilter from './TableFilter';

// Above this many tables, start with names only; full columns get hard to read.
const COMPACT_ABOVE = 60;

export default function App() {
  const [tables, setTables] = useState(null);
  const [selected, setSelected] = useState(new Set());
  const [neighbors, setNeighbors] = useState(false);
  const [mode, setMode] = useState('full');
  const [tab, setTab] = useState('diagram');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [help, setHelp] = useState(false);

  async function load(file) {
    setError('');
    setBusy(true);
    try {
      const parsed = await parseCsv(file);
      setTables(parsed);
      setSelected(new Set(parsed.map((t) => t.name)));
      setMode(parsed.length > COMPACT_ABOVE ? 'compact' : 'full');
      setHelp(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  // What to draw; null when there is nothing to draw.
  const query = useMemo(() => {
    if (!tables || selected.size === 0) return null;
    return {
      tables,
      mode,
      filter: selected.size === tables.length ? null : [...selected],
      include_neighbors: neighbors,
    };
  }, [tables, selected, neighbors, mode]);

  async function exportAs(format) {
    setError('');
    try {
      const res = await renderDiagram({ ...query, format, download: true, filename: 'erd' });
      const url = URL.createObjectURL(await res.blob());
      const link = document.createElement('a');
      link.href = url;
      link.download = `erd.${format}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <h1>ERD Generator</h1>
        <CsvUpload
          busy={busy}
          onFile={load}
          onSample={() => load(new File([sampleCsv], 'ecommerce.csv', { type: 'text/csv' }))}
        />
        {tables && (
          <>
            <button className="link" onClick={() => setHelp(true)}>Get data from your database</button>
            <section>
              <h2>Detail</h2>
              <div className="segmented">
                {['full', 'compact'].map((m) => (
                  <button key={m} className={mode === m ? 'active' : ''} onClick={() => setMode(m)}>
                    {m === 'full' ? 'Columns' : 'Names only'}
                  </button>
                ))}
              </div>
            </section>
            <TableFilter
              tables={tables}
              selected={selected}
              onChange={setSelected}
              neighbors={neighbors}
              onNeighbors={setNeighbors}
            />
            <Legend />
            <ExportButtons disabled={!query} onExport={exportAs} />
          </>
        )}
      </aside>

      <main className="main">
        {error && (
          <div className="banner" role="alert">
            <span>{error}</span>
            <button onClick={() => setError('')} aria-label="Dismiss">×</button>
          </div>
        )}
        {!tables || help ? (
          <GetData busy={busy} onFile={load} />
        ) : (
          <>
            <nav className="tabs">
              <button className={tab === 'diagram' ? 'active' : ''} onClick={() => setTab('diagram')}>Diagram</button>
              <button className={tab === 'tables' ? 'active' : ''} onClick={() => setTab('tables')}>Tables</button>
            </nav>
            {tab === 'tables' ? (
              <ErdDiagram tables={tables.filter((t) => selected.has(t.name))} />
            ) : query ? (
              <ErdSvgViewer query={query} onError={setError} />
            ) : (
              <div className="empty">Select at least one table.</div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
