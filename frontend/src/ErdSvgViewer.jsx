import React, { useEffect, useRef, useState } from 'react';
import svgPanZoom from 'svg-pan-zoom';
import { renderDiagram } from './api';
import { enableDragging } from './dragLayout';

export default function ErdSvgViewer({ query, onError }) {
  const containerRef = useRef(null);
  const [svg, setSvg] = useState('');
  const [loading, setLoading] = useState(false);
  const [moved, setMoved] = useState(false);
  const layoutRef = useRef(null);

  useEffect(() => {
    const controller = new AbortController();
    const fetchSvg = async (mode) => {
      const res = await renderDiagram({ ...query, mode, format: 'svg' }, controller.signal);
      return res.text();
    };

    // debounce so ticking several checkboxes renders once
    const timer = setTimeout(async () => {
      setLoading(true);
      onError('');
      try {
        if (query.mode === 'full') {
          // names-only preview while the full diagram renders
          const full = fetchSvg('full');
          let done = false;
          full.then(() => { done = true; }, () => { done = true; });
          const preview = await fetchSvg('compact');
          if (!done) setSvg(preview);
          setSvg(await full);
        } else {
          setSvg(await fetchSvg('compact'));
        }
        setLoading(false);
      } catch (err) {
        if (err.name === 'AbortError') return;
        setSvg('');
        setLoading(false);
        onError(err.message);
      }
    }, 200);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, onError]);

  useEffect(() => {
    const container = containerRef.current;
    // The backend escapes all user text before Graphviz writes the SVG.
    container.innerHTML = svg;
    setMoved(false);
    const element = container.querySelector('svg');
    if (!element) return undefined;

    element.setAttribute('width', '100%');
    element.setAttribute('height', '100%');
    const panZoom = svgPanZoom(element, {
      controlIconsEnabled: true,
      fit: true,
      center: true,
      minZoom: 0.2,
      maxZoom: 40,
      dblClickZoomEnabled: false,
    });
    const layout = enableDragging(element, setMoved);
    layoutRef.current = layout;
    const onResize = () => {
      panZoom.resize();
      panZoom.fit();
      panZoom.center();
    };
    window.addEventListener('resize', onResize);
    return () => {
      window.removeEventListener('resize', onResize);
      layout.destroy();
      layoutRef.current = null;
      panZoom.destroy();
    };
  }, [svg]);

  return (
    <div className="canvas">
      {loading && <div className="status">Rendering…</div>}
      {moved && (
        <div className="layout-bar">
          <span>Layout edited. Exports use the automatic layout.</span>
          <button className="btn" onClick={() => layoutRef.current?.reset()}>Reset layout</button>
        </div>
      )}
      {svg && <div className="hint">Drag a table to move it · drag the background to pan · scroll to zoom</div>}
      <div ref={containerRef} className="svg-host" />
    </div>
  );
}
