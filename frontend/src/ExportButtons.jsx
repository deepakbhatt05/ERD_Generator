import React from 'react';

export default function ExportButtons({ disabled, onExport }) {
  return (
    <section>
      <h2>Export</h2>
      <div className="row">
        {['svg', 'png', 'pdf'].map((format) => (
          <button key={format} className="btn" disabled={disabled} onClick={() => onExport(format)}>
            {format.toUpperCase()}
          </button>
        ))}
      </div>
    </section>
  );
}
