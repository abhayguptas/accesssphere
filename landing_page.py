"""Landing page template for unified accessibility modes."""

try:
    from .mode import MODE_ENDPOINTS
except ImportError:
    from mode import MODE_ENDPOINTS


def render_report_view_page(session_id: str, app_title: str = "AccessSphere") -> str:
    """Render an HTML page that fetches and displays a single report's fields in a UI."""
    html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>[[APP_TITLE]] – Session Report</title>
  <style>
    :root { --bg: linear-gradient(135deg, #f8f9ff 0%, #f0f4ff 100%); --card: #fff; --text: #2d3748; --muted: #718096; --border: #e2e8f0; --calm-bg: #ecfdf5; }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); min-height: 100vh; color: var(--text); padding: 2rem; line-height: 1.6; }
    .container { max-width: 720px; margin: 0 auto; }
    a { color: #667eea; text-decoration: none; }
    a:hover { text-decoration: underline; }
    .back { display: inline-block; margin-bottom: 1.5rem; font-weight: 600; }
    h1 { font-size: 1.75rem; margin-bottom: 0.5rem; }
    .subtitle { color: var(--muted); font-size: 0.95rem; margin-bottom: 1.5rem; }
    .section { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 1.25rem 1.5rem; margin-bottom: 1rem; }
    .section-title { font-size: 0.85rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); margin-bottom: 0.75rem; }
    .row { display: flex; flex-wrap: wrap; gap: 1rem; margin-bottom: 0.5rem; }
    .field { flex: 1 1 140px; }
    .field-label { font-size: 0.8rem; color: var(--muted); margin-bottom: 0.2rem; }
    .field-value { font-weight: 600; }
    .tag { display: inline-block; background: var(--calm-bg); color: #047857; padding: 0.25rem 0.6rem; border-radius: 8px; font-size: 0.85rem; margin-right: 0.4rem; margin-bottom: 0.4rem; }
    ul.report-list { list-style: none; }
    ul.report-list li { padding: 0.5rem 0; border-bottom: 1px solid var(--border); }
    ul.report-list li:last-child { border-bottom: none; }
    .mood-row { display: grid; grid-template-columns: auto 1fr 1fr; gap: 1rem; align-items: start; padding: 0.5rem 0; border-bottom: 1px solid var(--border); font-size: 0.9rem; }
    .mood-row:last-child { border-bottom: none; }
    .loading { text-align: center; padding: 3rem; color: var(--muted); }
    .error { background: #fef2f2; color: #b91c1c; padding: 1rem; border-radius: 12px; margin-bottom: 1rem; }
  </style>
</head>
<body>
  <div class="container">
    <a href="/" class="back">← Back to AccessSphere</a>
    <h1>Session Report</h1>
    <p class="subtitle" id="report_subtitle">Loading…</p>
    <div id="report_error" class="error" style="display:none;"></div>
    <div id="report_content"></div>
  </div>
  <script>
    const SESSION_ID = [[SESSION_ID_JSON]];
    const container = document.getElementById('report_content');
    const subtitle = document.getElementById('report_subtitle');
    const errEl = document.getElementById('report_error');
    function fmtTime(ts) {
      if (ts == null) return '—';
      var d = new Date(ts * 1000);
      return isNaN(d.getTime()) ? '—' : d.toLocaleString();
    }
    function fmtDur(sec) {
      if (sec == null || sec < 0) return '—';
      var m = Math.floor(sec / 60);
      var s = Math.round(sec % 60);
      return m + ' min ' + s + ' s';
    }
    function render(r) {
      subtitle.textContent = (r.user_name || '—') + ' · ' + fmtDur(r.duration_seconds);
      var html = '';
      html += '<div class="section"><div class="section-title">Overview</div><div class="row">';
      html += '<div class="field"><div class="field-label">Duration</div><div class="field-value">' + fmtDur(r.duration_seconds) + '</div></div>';
      html += '<div class="field"><div class="field-label">Initial stress (1–10)</div><div class="field-value">' + (r.initial_stress != null ? r.initial_stress : '—') + '</div></div>';
      html += '<div class="field"><div class="field-label">Final stress (1–10)</div><div class="field-value">' + (r.final_stress != null ? r.final_stress : '—') + '</div></div>';
      html += '<div class="field"><div class="field-label">Stress change</div><div class="field-value">' + (r.stress_reduction != null ? (r.stress_reduction > 0 ? '−' + r.stress_reduction : r.stress_reduction < 0 ? '+' + Math.abs(r.stress_reduction) : '0') : '—') + '</div></div>';
      html += '<div class="field"><div class="field-label">Peak / Lowest</div><div class="field-value">' + (r.peak_stress != null ? r.peak_stress : '—') + ' / ' + (r.lowest_stress != null ? r.lowest_stress : '—') + '</div></div>';
      html += '<div class="field"><div class="field-label">Started</div><div class="field-value">' + fmtTime(r.start_time) + '</div></div></div></div>';
      if (r.mood_samples && r.mood_samples.length) {
        html += '<div class="section"><div class="section-title">Mood samples</div>';
        r.mood_samples.forEach(function(m) {
          html += '<div class="mood-row"><span>' + fmtTime(m.timestamp) + '</span><span><strong>' + (m.stress_level != null ? m.stress_level : '—') + '/10</strong>' + (m.notes ? ' · ' + m.notes : '') + '</span><span>' + (m.context || '') + '</span></div>';
        });
        html += '</div>';
      }
      if (r.exercises && r.exercises.length) {
        html += '<div class="section"><div class="section-title">Exercises completed</div><ul class="report-list">';
        r.exercises.forEach(function(e) {
          html += '<li><strong>' + (e.exercise_type || 'Exercise').replace(/_/g, ' ') + '</strong> · ' + fmtDur(e.duration_seconds) + (e.effectiveness_rating != null ? ' · ' + e.effectiveness_rating + '/5' : '') + (e.notes ? ' · ' + e.notes : '') + '</li>';
        });
        html += '</ul></div>';
      }
      if (r.key_topics && r.key_topics.length) {
        html += '<div class="section"><div class="section-title">Key topics</div><div class="section-content">';
        r.key_topics.forEach(function(t) { html += '<span class="tag">' + t + '</span>'; });
        html += '</div></div>';
      }
      if (r.insights) html += '<div class="section"><div class="section-title">Insights</div><div class="section-content">' + r.insights + '</div></div>';
      if (r.recommendations && r.recommendations.length) {
        html += '<div class="section"><div class="section-title">Recommendations</div><ul class="report-list">';
        r.recommendations.forEach(function(rec) { html += '<li>' + rec + '</li>'; });
        html += '</ul></div>';
      }
      if (r.lifestyle_plan) html += '<div class="section"><div class="section-title">Lifestyle plan</div><div class="section-content">' + r.lifestyle_plan + '</div></div>';
      if (r.improvement_plan) html += '<div class="section"><div class="section-title">Improvement plan</div><div class="section-content">' + r.improvement_plan + '</div></div>';
      container.innerHTML = html;
    }
    fetch('/reports/' + encodeURIComponent(SESSION_ID) + '.json').then(function(res) {
      if (!res.ok) throw new Error('Report not found');
      return res.json();
    }).then(render).catch(function(e) {
      errEl.style.display = 'block';
      errEl.textContent = e.message || 'Failed to load report.';
      container.innerHTML = '<p class="loading">Could not load this report.</p>';
    });
  </script>
</body>
</html>"""
    return html.replace("[[APP_TITLE]]", app_title).replace("[[SESSION_ID_JSON]]", repr(session_id))


def render_landing_page(api_key: str, app_title: str = "AccessSphere") -> str:
    endpoint_map = (
        "{\n"
        f"          guide: '{MODE_ENDPOINTS['guide']}',\n"
        f"          calm: '{MODE_ENDPOINTS['calm']}'\n"
        "        }"
    )

    html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>[[APP_TITLE]] - Accessibility for All</title>
  <style>
    :root {
      --bg-gradient: linear-gradient(135deg, #f8f9ff 0%, #f0f4ff 100%);
      --card-bg: #ffffff;
      --text-primary: #2d3748;
      --text-secondary: #718096;
      --border-color: #e2e8f0;
      --shadow-soft: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
      --shadow-medium: 0 10px 15px -3px rgba(0, 0, 0, 0.08);
      --shadow-strong: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
      
      /* Premium Pastel Colors */
      --guide-primary: #667eea;
      --guide-secondary: #764ba2;
      --guide-bg: #f0f4ff;
      --guide-border: #c7d2fe;
      
      --calm-primary: #34d399;
      --calm-secondary: #10b981;
      --calm-bg: #ecfdf5;
      --calm-border: #a7f3d0;
      
      --accent-gradient: linear-gradient(135deg, #667eea 0%, #34d399 100%);
    }

    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      background: var(--bg-gradient);
      min-height: 100vh;
      color: var(--text-primary);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 2rem;
      line-height: 1.6;
    }
    .container {
      max-width: 900px;
      width: 100%;
      text-align: center;
      animation: fadeIn 0.6s ease-out;
    }
    @keyframes fadeIn {
      from { opacity: 0; transform: translateY(20px); }
      to { opacity: 1; transform: translateY(0); }
    }
    @keyframes spin {
      from { transform: rotate(0deg); }
      to { transform: rotate(360deg); }
    }
    @keyframes float {
      0%, 100% { transform: translateY(0px); }
      50% { transform: translateY(-5px); }
    }
    
    .logo {
      margin-bottom: 1.5rem;
      display: flex;
      justify-content: center;
      animation: float 3s ease-in-out infinite;
    }
    .logo svg {
      width: 4.5rem;
      height: 4.5rem;
    }
    
    h1 {
      font-size: 3rem;
      font-weight: 800;
      letter-spacing: -0.02em;
      margin-bottom: 1rem;
      background: var(--accent-gradient);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      background-clip: text;
    }
    
    .subtitle {
      color: var(--text-secondary);
      font-size: 1.2rem;
      margin-bottom: 3.5rem;
      font-weight: 500;
    }
    
    .mode-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 2rem;
      margin-bottom: 3rem;
    }
    
    @media (max-width: 1024px) {
      .mode-grid { grid-template-columns: 1fr; }
    }
    @media (max-width: 768px) {
      .mode-grid { grid-template-columns: 1fr; }
      h1 { font-size: 2.5rem; }
    }
    
    .mode-card {
      background: var(--card-bg);
      border: 1px solid var(--border-color);
      border-radius: 24px;
      padding: 2.5rem 2rem;
      cursor: pointer;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      text-decoration: none;
      display: block;
      box-shadow: var(--shadow-soft);
      position: relative;
      overflow: hidden;
    }
    
    .mode-card::before {
      content: '';
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 4px;
      background: transparent;
      transition: background 0.3s ease;
    }
    
    .mode-card:hover {
      transform: translateY(-6px);
      box-shadow: var(--shadow-medium);
    }
    
    .mode-card.guide:hover { border-color: var(--guide-border); }
    .mode-card.calm:hover { border-color: var(--calm-border); }
    
    .mode-card.selected {
      transform: translateY(-2px) scale(1.02);
      box-shadow: var(--shadow-strong);
    }
    
    .mode-card.guide.selected {
      border-color: var(--guide-border);
      background: linear-gradient(180deg, var(--guide-bg), #ffffff);
    }
    .mode-card.guide.selected::before { background: var(--guide-primary); }
    
    .mode-card.calm.selected {
      border-color: var(--calm-border);
      background: linear-gradient(180deg, var(--calm-bg), #ffffff);
    }
    .mode-card.calm.selected::before { background: var(--calm-primary); }
    
    .mode-icon {
      display: flex;
      justify-content: center;
      margin-bottom: 1.5rem;
      transition: transform 0.3s ease;
    }
    
    .mode-card:hover .mode-icon {
      transform: scale(1.1);
    }
    
    .mode-icon svg {
      width: 3.5rem;
      height: 3.5rem;
      stroke-width: 1.5;
      transition: all 0.3s ease;
    }
    
    .mode-card.guide .mode-icon svg { color: var(--guide-primary); }
    .mode-card.calm .mode-icon svg { color: var(--calm-primary); }
    
    .mode-title {
      font-size: 1.3rem;
      font-weight: 700;
      margin-bottom: 0.75rem;
      color: var(--text-primary);
      transition: color 0.3s ease;
    }
    
    .mode-card.guide .mode-title { color: var(--guide-primary); }
    .mode-card.calm .mode-title { color: var(--calm-primary); }
    
    .mode-desc {
      font-size: 0.95rem;
      color: var(--text-secondary);
      line-height: 1.6;
    }
    
    .input-group {
      background: var(--card-bg);
      padding: 2.5rem;
      border-radius: 24px;
      border: 1px solid var(--border-color);
      margin-top: 2rem;
      box-shadow: var(--shadow-soft);
      backdrop-filter: blur(10px);
    }
    
    .reports-panel {
      background: var(--card-bg);
      padding: 2rem;
      border-radius: 24px;
      border: 1px solid var(--border-color);
      margin-top: 2rem;
      text-align: left;
      box-shadow: var(--shadow-soft);
      backdrop-filter: blur(10px);
    }
    
    .reports-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 1.5rem;
      border-bottom: 1px solid var(--border-color);
      padding-bottom: 1rem;
    }
    
    .reports-title {
      font-size: 1.1rem;
      font-weight: 700;
      color: var(--text-primary);
    }
    
    .btn-secondary {
      background: #f7fafc;
      color: var(--text-secondary);
      padding: 0.6rem 1rem;
      border-radius: 12px;
      border: 1px solid var(--border-color);
      font-size: 0.85rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.2s ease;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }
    
    .btn-secondary:hover {
      background: #edf2f7;
      color: var(--text-primary);
      border-color: #cbd5e0;
      transform: translateY(-1px);
    }
    
    .report-list {
      display: flex;
      flex-direction: column;
      gap: 1rem;
      max-height: 300px;
      overflow-y: auto;
      padding-right: 0.5rem;
    }
    
    .report-list::-webkit-scrollbar {
      width: 8px;
    }
    
    .report-list::-webkit-scrollbar-thumb {
      background: #e2e8f0;
      border-radius: 10px;
    }
    
    .report-list::-webkit-scrollbar-track {
      background: #f7fafc;
    }
    
    .report-item {
      border: 1px solid var(--border-color);
      border-radius: 16px;
      padding: 1.25rem;
      background: #f8fafc;
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 0.75rem;
      align-items: center;
      transition: all 0.2s ease;
      border-left: 4px solid transparent;
    }
    
    .report-item:hover {
      border-color: #cbd5e0;
      transform: translateX(2px);
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
    }
    
    .report-name {
      color: var(--text-primary);
      font-size: 0.95rem;
      font-weight: 700;
    }
    
    .report-meta {
      color: var(--text-secondary);
      font-size: 0.8rem;
      margin-top: 0.25rem;
    }
    
    .report-actions {
      display: flex;
      gap: 0.5rem;
    }
    
    .report-actions button {
      background: #ffffff;
      border: 1px solid #cbd5e0;
      color: var(--text-secondary);
      border-radius: 10px;
      padding: 0.5rem 0.75rem;
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.2s ease;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }
    
    .report-actions button:hover {
      background: #f7fafc;
      border-color: #94a3b8;
      color: var(--text-primary);
      transform: translateY(-1px);
    }
    
    .report-empty {
      color: var(--text-secondary);
      font-size: 0.95rem;
      padding: 1.5rem;
      text-align: center;
      background: #f8fafc;
      border-radius: 16px;
      border: 1px dashed var(--border-color);
    }
    
    input {
      width: 100%;
      background: #f8fafc;
      border: 1px solid var(--border-color);
      padding: 1.25rem 1.5rem;
      border-radius: 16px;
      color: var(--text-primary);
      font-size: 1.1rem;
      text-align: center;
      margin-bottom: 1.25rem;
      outline: none;
      transition: all 0.2s ease;
      box-shadow: inset 0 1px 0 rgba(0, 0, 0, 0.02);
    }
    
    input:focus {
      border-color: var(--guide-primary);
      box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.15);
      background: #ffffff;
    }
    
    .btn {
      width: 100%;
      padding: 1.25rem;
      border-radius: 16px;
      font-weight: 700;
      font-size: 1.1rem;
      cursor: pointer;
      transition: all 0.2s ease;
      border: none;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 0.75rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      position: relative;
      overflow: hidden;
    }
    
    .btn::before {
      content: '';
      position: absolute;
      top: 0;
      left: -100%;
      width: 100%;
      height: 100%;
      background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
      transition: left 0.5s;
    }
    
    .btn:hover::before {
      left: 100%;
    }
    
    .btn-primary {
      background: var(--accent-gradient);
      color: white;
      box-shadow: 0 8px 15px -3px rgba(102, 126, 234, 0.35);
      border: 1px solid rgba(255, 255, 255, 0.2);
    }
    
    .btn-primary:hover {
      transform: translateY(-3px);
      box-shadow: 0 12px 20px -4px rgba(102, 126, 234, 0.45);
    }
    
    .btn-primary:disabled { 
      opacity: 0.6; 
      cursor: not-allowed; 
      transform: none; 
      box-shadow: none;
    }
    
    .btn-primary svg {
      width: 1.5rem;
      height: 1.5rem;
      filter: drop-shadow(0 1px 0 rgba(0, 0, 0, 0.2));
    }
    
    .status {
      margin-top: 3rem;
      font-size: 0.95rem;
      color: var(--text-secondary);
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 0.75rem;
    }
    
    .pulse {
      display: inline-block;
      width: 12px;
      height: 12px;
      background: var(--calm-primary);
      border-radius: 50%;
      margin-right: 0.6rem;
      animation: pulse 2s infinite;
      box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.4);
    }
    
    @keyframes pulse {
      0% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.4); }
      70% { box-shadow: 0 0 0 10px rgba(52, 211, 153, 0); }
      100% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0); }
    }
    
    #toast {
      position: fixed;
      bottom: 2.5rem;
      right: 2.5rem;
      background: var(--card-bg);
      color: var(--text-primary);
      padding: 1rem 1.5rem;
      border-radius: 14px;
      font-size: 0.95rem;
      transform: translateX(120%);
      transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      box-shadow: 0 10px 25px -5px rgba(0,0,0,0.1);
      border: 1px solid var(--border-color);
      backdrop-filter: blur(10px);
    }
    
    #toast.show { transform: translateX(0); }
    
    .stats-bar {
      display: flex;
      justify-content: center;
      gap: 3rem;
      margin-top: 4rem;
      padding-top: 2.5rem;
      border-top: 1px solid var(--border-color);
      width: 100%;
    }
    
    .stat {
      color: var(--text-secondary);
      font-size: 0.95rem;
      text-align: center;
    }
    
    .stat strong {
      color: var(--text-primary);
      font-weight: 800;
      display: block;
      font-size: 1.1rem;
      margin-bottom: 0.25rem;
    }
    
    /* Enhanced accessibility focus styles */
    .mode-card:focus, .mode-card:active {
      outline: 3px solid var(--guide-primary);
      outline-offset: 2px;
    }
    
    input:focus, button:focus {
      outline: 2px solid var(--guide-primary);
      outline-offset: 2px;
    }
    
    /* Subtle gradient overlays for depth */
    .mode-card::after {
      content: '';
      position: absolute;
      bottom: 0;
      left: 0;
      right: 0;
      height: 50%;
      background: linear-gradient(to top, rgba(0,0,0,0.02), transparent);
      pointer-events: none;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="logo">
      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="url(#logo-gradient)">
        <defs>
          <linearGradient id="logo-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#667eea" />
            <stop offset="100%" stop-color="#34d399" />
          </linearGradient>
        </defs>
        <path stroke-linecap="round" stroke-linejoin="round" d="M2.036 12.322a1.012 1.012 0 0 1 0-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178Z" />
        <path stroke-linecap="round" stroke-linejoin="round" d="M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" />
      </svg>
    </div>
    <h1>[[APP_TITLE]]</h1>
    <p class="subtitle">Real-time AI assistants powered by Vision Agents.<br>Choose your accessibility mode to begin.</p>
    
    <div class="mode-grid">
      <a href="#" class="mode-card guide selected" onclick="selectMode(event, 'guide')">
        <div class="mode-icon">
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 21v-3m0-4V3m0 4V6a4 4 0 0 1 4-4h2a4 4 0 0 1 4 4v7a4 4 0 0 1-4 4h-2a4 4 0 0 1-4-4Z" />
            <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-3-3v6" />
          </svg>
        </div>
        <div class="mode-title">Navigation Assistant</div>
        <div class="mode-desc">AI-powered navigation assistant for blind users. Describes surroundings and provides real-time guidance for safe mobility.</div>
      </a>
      
      <a href="#" class="mode-card calm" onclick="selectMode(event, 'calm')">
        <div class="mode-icon">
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z" />
            <path stroke-linecap="round" stroke-linejoin="round" d="M8 12h8m-4-4v8" />
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 8a2 2 0 1 0 0-4 2 2 0 0 0 0 4Z" />
          </svg>
        </div>
        <div class="mode-title">Wellness Coach</div>
        <div class="mode-desc">Personalized stress-relief coach with guided breathing exercises and emotional support for mental well-being.</div>
      </a>
    </div>
    
    <div class="input-group">
      <input type="text" id="user_name" placeholder="Your Name" value="Demo User">
      <input type="text" id="call_id" placeholder="Enter Call ID" value="vision-access-demo">
      <button onclick="startSession()" id="startBtn" class="btn btn-primary">
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" d="M5.25 5.653c0-.856.917-1.398 1.667-.986l11.54 6.347a1.125 1.125 0 0 1 0 1.972l-11.54 6.347a1.125 1.125 0 0 1-1.667-.986V5.653Z" />
        </svg>
        <span>Start Session</span>
      </button>
    </div>
    
    <div class="reports-panel">
      <div class="reports-header">
        <div class="reports-title">Session Reports</div>
        <button class="btn-secondary" onclick="loadReports()">Refresh</button>
      </div>
      <div id="report_list" class="report-list">
        <div class="report-empty">Loading reports...</div>
      </div>
    </div>
    
    <div class="status">
      <span class="pulse"></span> System ready
    </div>
    
    <div class="stats-bar">
      <div class="stat"><strong>285M</strong> Blind people</div>
      <div class="stat"><strong>970M</strong> Mental health cases</div>
      <div class="stat"><strong>2</strong> AI Modes</div>
      <div class="stat"><strong>24/7</strong> AI Assistance</div>
    </div>
  </div>
  
  <div id="toast">Connecting...</div>

  <script>
    const STREAM_API_KEY = "[[API_KEY]]";
    let selectedMode = 'guide';

    function selectMode(event, mode) {
      selectedMode = mode;
      event.preventDefault();
      document.querySelectorAll('.mode-card').forEach(card => card.classList.remove('selected'));
      document.querySelector('.mode-card.' + mode).classList.add('selected');

      let callIdInput = document.getElementById('call_id');
      let currentCallId = callIdInput.value.trim();
      if (currentCallId.startsWith('guide-') || currentCallId.startsWith('calm-')) {
        callIdInput.value = currentCallId.substring(currentCallId.indexOf('-') + 1);
      }

      const modeName = mode === 'guide' ? 'Navigation Assistant' : 'Wellness Coach';
      showToast('Selected ' + modeName + ' mode');
    }

    async function startSession() {
      let callId = document.getElementById('call_id').value.trim();
      if (!callId) {
        callId = selectedMode + '-session-' + Date.now();
      } else {
        callId = selectedMode + '-' + callId;
      }

      const userName = document.getElementById('user_name').value.trim();
      if (!callId) return showToast('Please enter a Call ID');
      if (!userName) return showToast('Please enter your Name');

      const btn = document.getElementById('startBtn');
      btn.disabled = true;
      btn.innerHTML = `
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor" style="animation: spin 1s linear infinite;">
          <path stroke-linecap="round" stroke-linejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0 3.181 3.183a8.25 8.25 0 0 0 13.803-3.7M4.031 9.865a8.25 8.25 0 0 1 13.803-3.7l3.181 3.182m0-4.991v4.99" />
        </svg>
        <span>Connecting...</span>
      `;

      try {
        const tokenRes = await fetch('/token', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: 'user-' + Math.floor(Math.random() * 10000), name: userName })
        });
        if (!tokenRes.ok) throw new Error('Failed to get auth token');
        const tokenData = await tokenRes.json();

        const modeName = selectedMode === 'guide' ? 'Navigation Assistant' : 'Wellness Coach';
        const endpointByMode = [[ENDPOINT_MAP]];
        showToast('Starting ' + modeName + '...');
        const sessionEndpoint = endpointByMode[selectedMode];

        const sessionRes = await fetch(sessionEndpoint, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-User-Id': tokenData.user_id,
            'X-User-Name': tokenData.name
          },
          body: JSON.stringify({
            call_id: callId,
            call_type: 'default'
          })
        });
        if (!sessionRes.ok) throw new Error('Failed to start session');

        const params = new URLSearchParams({
          api_key: STREAM_API_KEY,
          token: tokenData.token,
          user_id: tokenData.user_id,
          user_name: tokenData.name,
          skip_lobby: 'true'
        });
        const demoUrl = `https://getstream.io/video/demos/join/${callId}?${params.toString()}`;
        showToast('Session ready! Opening call...');
        setTimeout(loadReports, 1500);
        setTimeout(() => window.open(demoUrl, '_blank'), 1000);
      } catch (e) {
        showToast('Error: ' + e.message);
      } finally {
        btn.disabled = false;
        btn.innerHTML = `
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" d="M5.25 5.653c0-.856.917-1.398 1.667-.986l11.54 6.347a1.125 1.125 0 0 1 0 1.972l-11.54 6.347a1.125 1.125 0 0 1-1.667-.986V5.653Z" />
          </svg>
          <span>Start Session</span>
        `;
      }
    }

    async function loadReports() {
      const listNode = document.getElementById('report_list');
      if (!listNode) return;
      listNode.innerHTML = '<div class="report-empty">Loading reports...</div>';
      try {
        const res = await fetch('/reports');
        if (!res.ok) throw new Error('Failed to fetch reports');
        const data = await res.json();
        const reports = data.reports || [];
        if (!reports.length) {
          listNode.innerHTML = '<div class="report-empty">No reports yet.</div>';
          return;
        }
        listNode.innerHTML = reports.map((report) => {
          const sessionId = report.session_id;
          const assistant = report.assistant_type || 'Unknown';
          const updated = report.updated_at ? new Date(report.updated_at * 1000).toLocaleString() : 'Unknown time';
          return `
            <div class="report-item">
              <div>
                <div class="report-name">${sessionId}</div>
                <div class="report-meta">${assistant} • ${updated}</div>
              </div>
              <div class="report-actions">
                <button onclick="window.location.href='/report-view?session_id=${encodeURIComponent(sessionId)}'">View</button>
              </div>
            </div>
          `;
        }).join('');
      } catch (e) {
        listNode.innerHTML = '<div class="report-empty">Failed to load reports.</div>';
      }
    }

    function showToast(msg) {
      const toast = document.getElementById('toast');
      toast.innerText = msg;
      toast.classList.add('show');
      setTimeout(() => toast.classList.remove('show'), 4000);
    }

    loadReports();
  </script>
</body>
</html>"""

    return (
        html.replace("[[API_KEY]]", api_key)
        .replace("[[APP_TITLE]]", app_title)
        .replace("[[ENDPOINT_MAP]]", endpoint_map)
    )
