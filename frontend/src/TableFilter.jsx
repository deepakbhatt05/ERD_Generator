import React, { useState } from 'react';

export default function TableFilter({ tables, selected, onChange, neighbors, onNeighbors }) {
  const [search, setSearch] = useState('');
  const shown = tables.filter((t) => t.name.toLowerCase().includes(search.toLowerCase()));

  function toggle(name) {
    const next = new Set(selected);
    if (!next.delete(name)) next.add(name);
    onChange(next);
  }

  return (
    <section className="filter">
      <h2>Tables ({selected.size}/{tables.length})</h2>
      <input type="search" placeholder="Search tables" value={search} onChange={(e) => setSearch(e.target.value)} />
      <div className="filter-actions">
        {/* with a search term, "All" selects just the matches */}
        <button onClick={() => onChange(new Set(shown.map((t) => t.name)))}>{search ? 'Only matches' : 'All'}</button>
        <button onClick={() => onChange(new Set())}>None</button>
      </div>
      <ul>
        {shown.map((t) => (
          <li key={t.name}>
            <label>
              <input type="checkbox" checked={selected.has(t.name)} onChange={() => toggle(t.name)} />
              {t.name}
            </label>
          </li>
        ))}
      </ul>
      <label>
        <input type="checkbox" checked={neighbors} onChange={(e) => onNeighbors(e.target.checked)} />
        Include related tables
      </label>
    </section>
  );
}
