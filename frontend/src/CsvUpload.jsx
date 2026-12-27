import React from 'react';

export default function CsvUpload({ busy, onFile, onSample }) {
  return (
    <section>
      <label className="btn primary">
        {busy ? 'Reading…' : 'Upload CSV'}
        <input
          type="file"
          accept=".csv,.tsv,.txt"
          disabled={busy}
          hidden
          onChange={(e) => {
            const file = e.target.files[0];
            e.target.value = ''; // allow re-uploading the same file
            if (file) onFile(file);
          }}
        />
      </label>
      <button className="btn" disabled={busy} onClick={onSample}>Load sample</button>
    </section>
  );
}
