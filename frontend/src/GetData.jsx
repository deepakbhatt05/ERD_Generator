import React, { useState } from 'react';
import mysql from '../../sql/mysql.sql?raw';
import oracle from '../../sql/oracle.sql?raw';
import postgres from '../../sql/postgres.sql?raw';
import sqlserver from '../../sql/sqlserver.sql?raw';

// The queries live in /sql, so the app and the repo always show the same text.
const DATABASES = [
  {
    id: 'sqlserver',
    name: 'SQL Server',
    query: sqlserver,
    tool: 'SQL Server Management Studio (SSMS)',
    run: 'Open a new query on your database, paste the query and press F5.',
    copy: 'Click the top-left corner of the result grid to select everything, then press Ctrl+Shift+C (or right-click and choose Copy with Headers).',
  },
  {
    id: 'oracle',
    name: 'Oracle',
    query: oracle,
    tool: 'Oracle SQL Developer',
    run: 'Open a SQL worksheet on your connection, paste the query and press Ctrl+Enter. It exports the schema you are logged in as; the first lines of the query explain how to pick another.',
    copy: 'Click a cell in the Query Result grid, press Ctrl+A, then Ctrl+Shift+C, which copies with column headings.',
  },
  {
    id: 'postgres',
    name: 'PostgreSQL',
    query: postgres,
    tool: 'pgAdmin',
    run: 'Open the Query Tool on your database, paste the query and press F5.',
    copy: 'Click the top-left corner of the Data Output grid to select everything, then use the Copy button\'s drop-down and choose the option that copies with headers.',
  },
  {
    id: 'mysql',
    name: 'MySQL',
    query: mysql,
    tool: 'MySQL Workbench',
    run: 'Open a query tab with your database selected as the default schema, paste the query and press Ctrl+Enter.',
    copy: 'Select all cells in the result grid, then right-click and choose the copy option that includes the column headers (the wording varies by version).',
  },
];

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    // clipboard API needs a secure context; fall back for plain http on a network address
    const area = document.createElement('textarea');
    area.value = text;
    document.body.appendChild(area);
    area.select();
    document.execCommand('copy');
    area.remove();
  }
}

export default function GetData({ busy, onFile }) {
  const [active, setActive] = useState(DATABASES[0].id);
  const [copied, setCopied] = useState(false);
  const [pasted, setPasted] = useState('');
  const db = DATABASES.find((d) => d.id === active);

  async function copy() {
    await copyText(db.query);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <div className="getdata">
      <h2>Get your schema from your database</h2>
      <p className="note">The query reads table and column names only, never your data.</p>

      <div className="tabs" role="tablist">
        {DATABASES.map((d) => (
          <button
            key={d.id}
            role="tab"
            aria-selected={d.id === active}
            className={d.id === active ? 'active' : ''}
            onClick={() => { setActive(d.id); setCopied(false); }}
          >
            {d.name}
          </button>
        ))}
      </div>

      <ol className="steps">
        <li>
          <strong>Copy the query.</strong>
          <button className="btn" onClick={copy}>{copied ? 'Copied' : 'Copy query'}</button>
        </li>
        <li><strong>Run it in {db.tool}.</strong> {db.run}</li>
        <li><strong>Copy the results.</strong> {db.copy}</li>
        <li><strong>Paste them here:</strong></li>
      </ol>

      <textarea
        className="paste"
        placeholder="Paste the copied results here (the first line should start with Table, Column, ...)"
        value={pasted}
        onChange={(e) => setPasted(e.target.value)}
        spellCheck={false}
      />
      <button
        className="btn primary"
        disabled={busy || !pasted.trim()}
        onClick={() => onFile(new File([pasted], 'pasted.tsv', { type: 'text/tab-separated-values' }))}
      >
        {busy ? 'Reading…' : 'Draw diagram'}
      </button>
      <p className="note">Prefer a file? Export the results to CSV and use Upload CSV on the left.</p>

      <details>
        <summary>Show the {db.name} query</summary>
        <pre className="query">{db.query}</pre>
      </details>
    </div>
  );
}
