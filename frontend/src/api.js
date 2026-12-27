async function request(url, options) {
  let res;
  try {
    res = await fetch(url, options);
  } catch (err) {
    if (err.name === 'AbortError') throw err;
    throw new Error('Cannot reach the server. Is the backend running?');
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.error || `Server responded ${res.status}`);
  }
  return res;
}

export async function parseCsv(file) {
  const form = new FormData();
  form.append('file', file);
  const res = await request('/api/parse', { method: 'POST', body: form });
  return (await res.json()).tables;
}

export function renderDiagram(body, signal) {
  return request('/api/render', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  });
}
