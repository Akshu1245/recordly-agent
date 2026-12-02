"""Smooth Bezier cursor pathing and Recordly-style DOM cursor/ripple overlay."""
from __future__ import annotations

import math


def bezier_path(x0: float, y0: float, x1: float, y1: float, steps: int = 24) -> list[tuple[float, float]]:
    """Generate a smooth cubic Bezier cursor trajectory between two points."""
    steps = max(2, steps)
    dx, dy = x1 - x0, y1 - y0
    cx1, cy1 = x0 + dx * 0.25 - dy * 0.1, y0 + dy * 0.25 + dx * 0.1
    cx2, cy2 = x0 + dx * 0.75 + dy * 0.08, y0 + dy * 0.75 - dx * 0.08
    pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        t = i / steps
        # ease-in-out cubic
        u = 3 * t * t - 2 * t * t * t
        inv = 1.0 - u
        x = inv**3 * x0 + 3 * inv**2 * u * cx1 + 3 * inv * u**2 * cx2 + u**3 * x1
        y = inv**3 * y0 + 3 * inv**2 * u * cy1 + 3 * inv * u**2 * cy2 + u**3 * y1
        pts.append((round(x, 2), round(y, 2)))
    return pts


CURSOR_INIT_JS = r"""
(() => {
  if (window.__recordlyCursorInstalled) return;
  window.__recordlyCursorInstalled = true;
  const style = document.createElement('style');
  style.textContent = `
    #recordly-cursor {
      position: fixed; top: 0; left: 0; width: 22px; height: 22px;
      border-radius: 50%; background: rgba(96,165,250,0.92);
      border: 2.5px solid #ffffff; box-shadow: 0 4px 14px rgba(0,0,0,0.45);
      pointer-events: none; z-index: 2147483647;
      transform: translate(-50%, -50%); transition: transform 80ms ease-out;
    }
    .recordly-ripple {
      position: fixed; width: 14px; height: 14px; border-radius: 50%;
      border: 2.5px solid #60a5fa; pointer-events: none; z-index: 2147483646;
      transform: translate(-50%, -50%) scale(1); opacity: 0.9;
      animation: recordly-pop 480ms ease-out forwards;
    }
    @keyframes recordly-pop {
      to { transform: translate(-50%, -50%) scale(3.4); opacity: 0; }
    }
  `;
  const mount = () => {
    if (!document.head || !document.body) return;
    document.head.appendChild(style);
    const dot = document.createElement('div');
    dot.id = 'recordly-cursor';
    dot.style.left = '-40px'; dot.style.top = '-40px';
    document.body.appendChild(dot);
    window.addEventListener('mousemove', e => {
      dot.style.left = e.clientX + 'px';
      dot.style.top = e.clientY + 'px';
    }, { passive: true });
    window.addEventListener('mousedown', e => {
      dot.style.transform = 'translate(-50%, -50%) scale(0.78)';
      const r = document.createElement('div');
      r.className = 'recordly-ripple';
      r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px';
      document.body.appendChild(r);
      setTimeout(() => r.remove(), 500);
    }, { passive: true });
    window.addEventListener('mouseup', () => {
      dot.style.transform = 'translate(-50%, -50%) scale(1)';
    }, { passive: true });
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount);
  else mount();
})();
"""
