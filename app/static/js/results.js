function switchTab(tabName) {
  const tabs = ['histogram', 'ks', 'chi', 'numbers'];
  tabs.forEach((name) => {
    const btn = document.getElementById(`tab-${name}`);
    const panel = document.getElementById(`panel-${name}`);
    if (!btn || !panel) return;

    const isSelected = name === tabName;
    btn.setAttribute('aria-selected', isSelected ? 'true' : 'false');
    if (isSelected) {
      btn.classList.add(
        'bg-light-surface-container-lowest',
        'text-brand-purple',
        'border-light-outline-variant',
      );
      btn.classList.remove(
        'text-light-on-surface-variant',
        'border-transparent',
      );
      panel.removeAttribute('hidden');
    } else {
      btn.classList.remove(
        'bg-light-surface-container-lowest',
        'text-brand-purple',
        'border-light-outline-variant',
      );
      btn.classList.add('text-light-on-surface-variant', 'border-transparent');
      panel.setAttribute('hidden', '');
    }
  });
}

function renderHistogram(intervalsData, foData, feData) {
  const svg = document.getElementById('histogram-svg');
  if (!svg || !Array.isArray(intervalsData) || intervalsData.length === 0)
    return;

  const count = intervalsData.length;
  const foVals = foData.map((v) => Number(v) || 0);
  const feVals = feData.map((v) => Number(v) || 0);

  const leftPad = 60;
  const rightPad = 30;
  const topY = 50;
  const baseY = 320;
  const plotH = baseY - topY;
  const stepX =
    count > 18
      ? 54
      : Math.max(54, Math.floor((1080 - leftPad - rightPad) / count));
  const width = Math.max(1080, leftPad + rightPad + count * stepX);
  const barW = Math.min(42, Math.max(18, Math.round(stepX * 0.7)));
  const rightX = width - rightPad;

  const rawMax = Math.max(1, ...foVals, ...feVals);
  const niceStep = Math.max(
    1,
    Math.ceil(rawMax / 6 / 5) * 5 || Math.ceil(rawMax / 6),
  );
  const yMax = niceStep * 6;
  const pxPerUnit = plotH / yMax;

  svg.setAttribute('viewBox', `0 0 ${width} 390`);

  let gridHtml = `<line x1="${leftPad}" y1="${baseY}" x2="${rightX}" y2="${baseY}" stroke-dasharray="none" stroke="#C8C4D9"/>`;
  let yLabelsHtml = `<text x="${leftPad - 10}" y="${baseY + 4}">0</text>`;
  for (let i = 1; i <= 6; i++) {
    const val = niceStep * i;
    const y = (baseY - (val / yMax) * plotH).toFixed(1);
    gridHtml += `<line x1="${leftPad}" y1="${y}" x2="${rightX}" y2="${y}"/>`;
    yLabelsHtml += `<text x="${leftPad - 10}" y="${(Number(y) + 4).toFixed(1)}">${val}</text>`;
  }

  let barsHtml = '';
  let barLabelsHtml = '';
  let dotsHtml = '';
  let xLabelsHtml = '';
  const linePoints = [];

  for (let i = 0; i < count; i++) {
    const cx = leftPad + (stepX - barW) / 2 + i * stepX + barW / 2;
    const barX = (cx - barW / 2).toFixed(1);
    const foVal = foVals[i] ?? 0;
    const feVal = feVals[i] ?? 0;

    const barH = Math.max(0, foVal * pxPerUnit);
    const barY = (baseY - barH).toFixed(1);
    barsHtml += `<rect x="${barX}" y="${barY}" width="${barW}" height="${barH.toFixed(1)}" rx="3"/>`;

    if (barH >= 20) {
      const labelY = (baseY - barH / 2 + 4).toFixed(1);
      barLabelsHtml += `<text x="${cx.toFixed(1)}" y="${labelY}">${Number.isInteger(foVal) ? foVal : foVal.toFixed(1)}</text>`;
    } else {
      const labelY = (baseY - barH - 6).toFixed(1);
      barLabelsHtml += `<text x="${cx.toFixed(1)}" y="${labelY}" fill="#3F1CDD">${Number.isInteger(foVal) ? foVal : foVal.toFixed(1)}</text>`;
    }

    const feY = (baseY - feVal * pxPerUnit).toFixed(1);
    linePoints.push(`${cx.toFixed(1)},${feY}`);
    dotsHtml += `<circle cx="${cx.toFixed(1)}" cy="${feY}" r="4"/>`;

    const lx = (cx + 3).toFixed(1);
    const ly = baseY + 16;
    xLabelsHtml += `<text x="${lx}" y="${ly}" transform="rotate(-32 ${lx} ${ly})">${String(intervalsData[i]).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</text>`;
  }

  svg.innerHTML = `
    <g stroke="#E5E0EF" stroke-width="1" stroke-dasharray="3,3">${gridHtml}</g>
    <g font-family="Roboto Mono, monospace" font-size="11" fill="#474556" text-anchor="end">${yLabelsHtml}</g>
    <g fill="#5842F4" fill-opacity="0.78" stroke="#3F1CDD" stroke-width="1">${barsHtml}</g>
    <g font-family="Roboto Mono, monospace" font-size="11" font-weight="600" fill="#FFFFFF" text-anchor="middle">${barLabelsHtml}</g>
    <polyline fill="none" stroke="#E76D30" stroke-width="2.5" stroke-linejoin="round" points="${linePoints.join(' ')}"/>
    <g fill="#FFFFFF" stroke="#E76D30" stroke-width="2.5">${dotsHtml}</g>
    <g font-family="Roboto Mono, monospace" font-size="9.5" fill="#474556" text-anchor="end">${xLabelsHtml}</g>
  `;
}

document.addEventListener('DOMContentLoaded', () => {
  setTimeout(() => {
    const dataContainer = document.getElementById('data-flask');

    if (dataContainer) {
      const table = JSON.parse(dataContainer.dataset.table || '[]');
      const intervalLabels = table.map((row) => row.INTERVAL);
      const observedFrequencies = table.map((row) => row.FO);
      const expectedFrequencies = table.map((row) => row.FE);

      renderHistogram(intervalLabels, observedFrequencies, expectedFrequencies);
    }
  }, 50);
});
