import React from 'react';

// Keep in sync with the colors in backend/app/render.py
const ITEMS = [
  ['#28a745', 'References a primary key'],
  ['#d9534f', 'Self-reference'],
  ['#ff8c00', 'ID column, target is not a PK'],
  ['#2b6cb0', 'Other reference'],
];

export default function Legend() {
  return (
    <section className="legend">
      <h2>Legend</h2>
      <ul>
        {ITEMS.map(([color, label]) => (
          <li key={color}>
            <span style={{ background: color }} />
            {label}
          </li>
        ))}
      </ul>
      <p>Crow's foot = many side, bar = one side.</p>
    </section>
  );
}
