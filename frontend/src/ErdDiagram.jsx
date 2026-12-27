import React from 'react';

// Card and list view of the parsed schema.
export default function ErdDiagram({ tables }) {
  const relations = tables.flatMap((t) =>
    t.columns.flatMap((c) =>
      c.refs.map((ref) => ({
        key: `${t.name}.${c.name}>${ref.table}.${ref.column}`,
        from: `${t.name}.${c.name}`,
        to: ref.column ? `${ref.table}.${ref.column}` : ref.table,
      })),
    ),
  );

  return (
    <div className="erd-container">
      <div className="erd-grid">
        {tables.map((table) => (
          <div key={table.name} className="table-card">
            <div className="table-card-header">
              <div className="table-name">{table.name}</div>
              <div className="col-count">{table.columns.length}</div>
            </div>
            <ul className="column-list">
              {table.columns.map((c) => (
                <li key={c.name} className="column-row">
                  <span className="col-name" title={c.name}>{c.name}</span>
                  <span className="col-type">{c.type}</span>
                  {c.pk && <span className="badge pk">PK</span>}
                  {c.fk && <span className="badge fk">FK</span>}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      <div className="erd-relations">
        <h2>Relationships</h2>
        {relations.length === 0 ? (
          <div>No foreign key relationships detected.</div>
        ) : (
          <ul>
            {relations.map((r) => (
              <li key={r.key} className="relation-row">
                <strong>{r.from}</strong> → <strong>{r.to}</strong>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
