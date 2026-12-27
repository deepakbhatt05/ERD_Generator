// Lets users drag tables in a Graphviz-generated SVG. Edges follow the tables.
// Only the on-screen copy changes; the original layout is kept so it can be restored.

const NUMBER = /-?\d+(?:\.\d+)?(?:e[-+]?\d+)?/gi;

const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
const scale = (a, k) => [a[0] * k, a[1] * k];
const length = (a) => Math.hypot(a[0], a[1]);
const unit = (a) => (length(a) ? scale(a, 1 / length(a)) : [1, 0]);
const move = (p, node) => [p[0] + node.dx, p[1] + node.dy];
const translate = (dx, dy) => `translate(${dx},${dy})`;

function pathPoints(d) {
  const n = d.match(NUMBER).map(Number);
  const points = [];
  for (let i = 0; i + 1 < n.length; i += 2) points.push([n[i], n[i + 1]]);
  return points;
}

function center(el) {
  const b = el.getBBox();
  return [b.x + b.width / 2, b.y + b.height / 2];
}

// Returns { reset, destroy }. onChange(true/false) reports whether any table was moved.
export function enableDragging(svg, onChange) {
  const graph = svg.querySelector('g.graph');
  if (!graph) return { reset() {}, destroy() {} };

  const nodes = new Map();
  svg.querySelectorAll('g.node').forEach((el) => {
    nodes.set(el.querySelector('title').textContent, { el, dx: 0, dy: 0 });
  });

  const edges = [];
  svg.querySelectorAll('g.edge').forEach((el) => {
    const [tailId, headId] = el.querySelector('title').textContent.split('->').map((s) => s.split(':')[0]);
    const path = el.querySelector('path');
    if (!path || !nodes.has(tailId) || !nodes.has(headId)) return;

    const d = path.getAttribute('d');
    const points = pathPoints(d);
    if (points.length < 4) return;
    const start = points[0];
    const end = points[points.length - 1];
    const arrows = [...el.querySelectorAll('polygon, polyline, ellipse')].map((shape) => {
      const c = center(shape);
      return { shape, atTail: length(sub(c, start)) <= length(sub(c, end)) };
    });
    edges.push({
      el, path, d, start, end,
      tail: nodes.get(tailId),
      head: nodes.get(headId),
      // keep the original direction the line leaves and enters, so arrowheads stay correct
      leave: unit(sub(points[1], start)),
      enter: unit(sub(end, points[points.length - 2])),
      arrows,
      labels: [...el.querySelectorAll('text')],
    });
  });

  function updateEdge(edge) {
    const { tail, head } = edge;
    if (tail === head) {
      // self-reference: the whole loop moves with its table
      edge.el.setAttribute('transform', translate(tail.dx, tail.dy));
      return;
    }
    const s = move(edge.start, tail);
    const e = move(edge.end, head);
    if (!tail.dx && !tail.dy && !head.dx && !head.dy) {
      edge.path.setAttribute('d', edge.d);
    } else {
      const k = Math.max(30, length(sub(e, s)) / 3);
      const c1 = add(s, scale(edge.leave, k));
      const c2 = sub(e, scale(edge.enter, k));
      edge.path.setAttribute('d', `M${s} C${c1} ${c2} ${e}`);
    }
    edge.arrows.forEach(({ shape, atTail }) => {
      const n = atTail ? tail : head;
      shape.setAttribute('transform', translate(n.dx, n.dy));
    });
    edge.labels.forEach((text) => {
      text.setAttribute('transform', translate((tail.dx + head.dx) / 2, (tail.dy + head.dy) / 2));
    });
  }

  const moved = () => [...nodes.values()].some((n) => n.dx || n.dy);

  function place(node) {
    node.el.setAttribute('transform', translate(node.dx, node.dy));
    edges.filter((e) => e.tail === node || e.head === node).forEach(updateEdge);
    onChange(moved());
  }

  // pointer position in the diagram's own coordinates, which accounts for pan and zoom
  function toDiagram(event) {
    const point = svg.createSVGPoint();
    point.x = event.clientX;
    point.y = event.clientY;
    return point.matrixTransform(graph.getScreenCTM().inverse());
  }

  const cleanups = [];
  nodes.forEach((node) => {
    const { el } = node;
    el.classList.add('draggable');
    let grab = null;

    // keep svg-pan-zoom from panning while a table is dragged
    const stop = (e) => e.stopPropagation();
    el.addEventListener('mousedown', stop);
    el.addEventListener('touchstart', stop, { passive: true });

    const down = (e) => {
      if (e.button !== 0) return;
      e.stopPropagation();
      e.preventDefault();
      // Bring to front first: re-inserting an element releases any pointer capture it holds.
      el.parentNode.appendChild(el);
      el.setPointerCapture(e.pointerId);
      const p = toDiagram(e);
      grab = { x: p.x - node.dx, y: p.y - node.dy };
      el.classList.add('dragging');
    };
    const moveTo = (e) => {
      if (!grab) return;
      const p = toDiagram(e);
      node.dx = p.x - grab.x;
      node.dy = p.y - grab.y;
      place(node);
    };
    const up = () => {
      grab = null;
      el.classList.remove('dragging');
    };
    el.addEventListener('pointerdown', down);
    el.addEventListener('pointermove', moveTo);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('lostpointercapture', up);
    cleanups.push(() => {
      el.removeEventListener('mousedown', stop);
      el.removeEventListener('touchstart', stop);
      el.removeEventListener('pointerdown', down);
      el.removeEventListener('pointermove', moveTo);
      el.removeEventListener('pointerup', up);
      el.removeEventListener('pointercancel', up);
      el.removeEventListener('lostpointercapture', up);
    });
  });

  return {
    reset() {
      nodes.forEach((node) => {
        node.dx = 0;
        node.dy = 0;
        node.el.removeAttribute('transform');
      });
      edges.forEach((edge) => {
        edge.el.removeAttribute('transform');
        edge.arrows.forEach(({ shape }) => shape.removeAttribute('transform'));
        edge.labels.forEach((text) => text.removeAttribute('transform'));
        edge.path.setAttribute('d', edge.d);
      });
      onChange(false);
    },
    destroy() {
      cleanups.forEach((fn) => fn());
    },
  };
}
