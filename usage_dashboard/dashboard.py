from __future__ import annotations

import json
from collections import defaultdict

from .models import UsageRecord


def _record_metric(record: UsageRecord, metric: str) -> int:
    if metric == "total":
        return record.requests
    return int(record.model_breakdown.get(metric, 0))


def _preferred_model_keys(records: list[UsageRecord]) -> list[str]:
    seen = {key for record in records for key in record.model_breakdown}
    preferred = [key for key in ("composer", "chat", "agent") if key in seen]
    if preferred:
        return preferred
    return sorted(seen)


def build_dashboard_payload(records: list[UsageRecord]) -> dict:
    providers = sorted({record.provider for record in records})
    provider_records: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        provider_records[record.provider].append(
            {
                "provider": record.provider,
                "day": record.day.isoformat(),
                "requests": record.requests,
                "accepted": record.accepted,
                "rejected": record.rejected,
                "active": record.active,
                "lines_added": record.lines_added,
                "lines_deleted": record.lines_deleted,
                "spend_usd": record.spend_usd,
                "model_breakdown": record.model_breakdown,
            }
        )

    models = _preferred_model_keys(records)
    latest_day = max((record.day for record in records), default=None)
    latest_record = max(records, key=lambda record: (record.day, record.provider), default=None)
    latest_provider = latest_record.provider if latest_record else ""

    return {
        "providers": providers,
        "models": models,
        "latest_day": latest_day.isoformat() if latest_day else "",
        "latest_provider": latest_provider,
        "records_by_provider": dict(provider_records),
    }


def build_dashboard_body(records: list[UsageRecord]) -> str:
    payload = build_dashboard_payload(records)
    payload_json = json.dumps(payload, ensure_ascii=False)
    payload_json = payload_json.replace("</", "<\\/")
    return f"""
      <h1>Usage Dashboard</h1>
      <div class="sub">選擇 provider、model 與視圖。資料由 SQLite 提供，頁面本身是靜態 HTML。</div>
      <div class="toolbar card">
        <label class="control">
          <span>Provider</span>
          <select id="provider-select"></select>
        </label>
        <label class="control">
          <span>Model</span>
          <select id="model-select"></select>
        </label>
        <div class="toggle" role="tablist" aria-label="View mode">
          <button type="button" data-view="remaining" class="toggle-btn is-active">剩餘用量</button>
          <button type="button" data-view="trend" class="toggle-btn">趨勢圖</button>
        </div>
      </div>
      <div class="grid" id="summary-cards">
        <div class="card"><div class="label">Latest day</div><div class="value" data-field="latest-day">-</div></div>
        <div class="card"><div class="label">Selected metric</div><div class="value" data-field="latest-metric">-</div></div>
        <div class="card"><div class="label">21-day total</div><div class="value" data-field="period-total">-</div></div>
        <div class="card"><div class="label">Spend USD</div><div class="value" data-field="spend-usd">-</div></div>
      </div>
      <div class="section card" id="remaining-panel">
        <h2>剩餘用量 / 最新摘要</h2>
        <div class="note">目前 Cursor API 提供的是用量數字，不一定有明確 quota；這裡會先顯示最新抓到的值，未來若供應商提供剩餘額度欄位，可以直接接上。</div>
        <div class="metric-line">
          <div class="metric-pill">Selected model: <span data-field="selected-model">-</span></div>
          <div class="metric-pill">Selected provider: <span data-field="selected-provider">-</span></div>
        </div>
        <table class="table compact">
          <thead><tr><th>Day</th><th>Value</th><th>Requests</th><th>Accepted</th><th>Spend USD</th></tr></thead>
          <tbody id="remaining-table-body"></tbody>
        </table>
      </div>
      <div class="section card" id="trend-panel" hidden>
        <h2>Trend</h2>
        <div id="trend-chart"></div>
      </div>
      <div class="section card">
        <h2>How it works</h2>
        <div class="note">workflow 會定時更新 SQLite，頁面則把同一份歷史資料切成不同視圖。你可以直接切 provider / model，不需要重新抓 API。</div>
      </div>
      <script id="usage-data" type="application/json">{payload_json}</script>
      <script>
      (() => {{
        const raw = document.getElementById('usage-data').textContent;
        const data = JSON.parse(raw);
        const state = {{
          provider: new URLSearchParams(location.search).get('provider') || data.latest_provider || data.providers[0] || '',
          model: new URLSearchParams(location.search).get('model') || 'total',
          view: new URLSearchParams(location.search).get('view') || 'remaining',
        }};
        if (!['remaining', 'trend'].includes(state.view)) {{
          state.view = 'remaining';
        }}

        const providerSelect = document.getElementById('provider-select');
        const modelSelect = document.getElementById('model-select');
        const trendPanel = document.getElementById('trend-panel');
        const remainingPanel = document.getElementById('remaining-panel');
        const toggleButtons = Array.from(document.querySelectorAll('.toggle-btn'));
        const fieldNodes = Object.fromEntries(Array.from(document.querySelectorAll('[data-field]')).map((node) => [node.dataset.field, node]));
        const remainingTableBody = document.getElementById('remaining-table-body');
        const trendChart = document.getElementById('trend-chart');

        function formatNumber(value) {{
          if (value === null || value === undefined || Number.isNaN(value)) return '-';
          return new Intl.NumberFormat('en-US', {{ maximumFractionDigits: 0 }}).format(value);
        }}

        function formatCurrency(value) {{
          if (value === null || value === undefined || Number.isNaN(value)) return '-';
          return Number(value).toFixed(2);
        }}

        function escapeHtml(value) {{
          return String(value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
        }}

        function currentRecords() {{
          return data.records_by_provider[state.provider] || [];
        }}

        function metricFor(record) {{
          if (state.model === 'total') return record.requests || 0;
          return (record.model_breakdown && record.model_breakdown[state.model]) || 0;
        }}

        function updateOptions() {{
          if (!data.providers.includes(state.provider)) {{
            state.provider = data.providers[0] || '';
          }}
          providerSelect.innerHTML = data.providers.map((provider) => `<option value="${{escapeHtml(provider)}}">${{escapeHtml(provider)}}</option>`).join('');
          providerSelect.value = state.provider || data.providers[0] || '';

          const models = ['total', ...(data.models.length ? data.models : [])];
          if (!models.includes(state.model)) {{
            state.model = 'total';
          }}
          modelSelect.innerHTML = models.map((model) => `<option value="${{escapeHtml(model)}}">${{model === 'total' ? 'total' : escapeHtml(model)}}</option>`).join('');
          modelSelect.value = state.model;
        }}

        function aggregateDaily(records) {{
          const daily = new Map();
          for (const record of records) {{
            const day = record.day;
            if (!daily.has(day)) {{
              daily.set(day, {{ value: 0, requests: 0, accepted: 0, spend: 0 }});
            }}
            const bucket = daily.get(day);
            bucket.value += metricFor(record);
            bucket.requests += record.requests || 0;
            bucket.accepted += record.accepted || 0;
            bucket.spend += Number(record.spend_usd || 0);
          }}
          return Array.from(daily.entries()).sort((a, b) => a[0].localeCompare(b[0]));
        }}

        function renderChart(series) {{
          if (!series.length) {{
            trendChart.innerHTML = "<div class='empty'>No data yet.</div>";
            return;
          }}
          const width = 760;
          const height = 240;
          const maxValue = Math.max(...series.map(([, value]) => value), 1);
          const barWidth = Math.max(24, Math.floor((width - 80) / Math.max(series.length, 1)));
          const gap = 10;
          const svgWidth = Math.max(width, series.length * (barWidth + gap) + 80);
          const bars = series.map(([label, value], index) => {{
            const x = 40 + index * (barWidth + gap);
            const barHeight = Math.round((height - 50) * (value / maxValue));
            const y = height - 35 - barHeight;
            return `
              <rect x="${{x}}" y="${{y}}" width="${{barWidth}}" height="${{barHeight}}" rx="8" fill="#0ea5e9" opacity="0.9"></rect>
              <text x="${{x + barWidth / 2}}" y="${{height - 12}}" text-anchor="middle" font-size="11" fill="#cbd5e1">${{escapeHtml(label)}}</text>
              <text x="${{x + barWidth / 2}}" y="${{y - 6}}" text-anchor="middle" font-size="11" fill="#e2e8f0">${{Math.round(value)}}</text>
            `;
          }}).join('');
          trendChart.innerHTML = `
            <svg viewBox="0 0 ${{svgWidth}} ${{height}}" width="100%" height="${{height}}" role="img" aria-label="Trend chart">
              <rect x="0" y="0" width="${{svgWidth}}" height="${{height}}" rx="18" fill="#0f172a"></rect>
              <line x1="32" y1="${{height - 35}}" x2="${{svgWidth - 20}}" y2="${{height - 35}}" stroke="#334155"></line>
              ${{bars}}
            </svg>
          `;
        }}

        function renderRemaining(records) {{
          const daily = aggregateDaily(records);
          const last21 = daily.slice(-21);
          const sorted = records.slice().sort((a, b) => a.day.localeCompare(b.day));
          const latest = sorted[sorted.length - 1];
          const latestValue = latest ? metricFor(latest) : 0;
          fieldNodes['latest-day'].textContent = latest ? latest.day : '-';
          fieldNodes['latest-metric'].textContent = formatNumber(latestValue);
          fieldNodes['period-total'].textContent = formatNumber(last21.reduce((sum, [, bucket]) => sum + bucket.value, 0));
          fieldNodes['spend-usd'].textContent = formatCurrency(last21.reduce((sum, [, bucket]) => sum + bucket.spend, 0));
          fieldNodes['selected-model'].textContent = state.model;
          fieldNodes['selected-provider'].textContent = state.provider;

          const rows = daily.slice(-7).reverse().map(([day, bucket]) => `
            <tr>
              <td>${{escapeHtml(day)}}</td>
              <td>${{formatNumber(bucket.value)}}</td>
              <td>${{formatNumber(bucket.requests)}}</td>
              <td>${{formatNumber(bucket.accepted)}}</td>
              <td>${{formatCurrency(bucket.spend)}}</td>
            </tr>
          `).join('');
          remainingTableBody.innerHTML = rows || "<tr><td colspan='5'>No data yet.</td></tr>";

          renderChart(last21.map(([day, bucket]) => [day, bucket.value]));
        }}

        function renderTrend(records) {{
          const daily = aggregateDaily(records);
          const last30 = daily.slice(-30);
          renderChart(last30.map(([day, bucket]) => [day, bucket.value]));
        }}

        function syncView() {{
          remainingPanel.hidden = state.view !== 'remaining';
          trendPanel.hidden = state.view !== 'trend';
          toggleButtons.forEach((button) => {{
            button.classList.toggle('is-active', button.dataset.view === state.view);
          }});
        }}

        function syncUrl() {{
          const params = new URLSearchParams();
          if (state.provider) params.set('provider', state.provider);
          if (state.model) params.set('model', state.model);
          if (state.view) params.set('view', state.view);
          const next = `${{location.pathname}}?${{params.toString()}}`;
          history.replaceState(null, '', next);
        }}

        function render() {{
          const records = currentRecords();
          updateOptions();
          syncView();
          if (state.view === 'trend') {{
            renderTrend(records);
          }} else {{
            renderRemaining(records);
          }}
          syncUrl();
        }}

        providerSelect.addEventListener('change', () => {{
          state.provider = providerSelect.value;
          state.model = 'total';
          render();
        }});

        modelSelect.addEventListener('change', () => {{
          state.model = modelSelect.value;
          render();
        }});

        toggleButtons.forEach((button) => {{
          button.addEventListener('click', () => {{
            state.view = button.dataset.view;
            render();
          }});
        }});

        providerSelect.value = state.provider || data.providers[0] || '';
        render();
      }})();
      </script>
    """
