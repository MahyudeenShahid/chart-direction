# app.py
from flask import Flask, request, send_from_directory, render_template_string
import os, subprocess, uuid

app = Flask(__name__)

HTML = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Chart Direction Analyzer</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --bg:        #06080f;
      --glass:     rgba(255,255,255,0.04);
      --glass-b:   rgba(255,255,255,0.08);
      --border:    rgba(255,255,255,0.08);
      --accent:    #7c6fff;
      --accent2:   #a78bfa;
      --up:        #10b981;
      --up-glow:   rgba(16,185,129,.4);
      --down:      #f43f5e;
      --down-glow: rgba(244,63,94,.4);
      --text:      #f1f5f9;
      --muted:     rgba(241,245,249,.45);
      --r:         16px;
    }

    /* ── Scrollbar ── */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: var(--bg); }
    ::-webkit-scrollbar-thumb { background: #2a2d3e; border-radius: 99px; }

    body {
      background: var(--bg);
      color: var(--text);
      font-family: 'Inter', system-ui, sans-serif;
      min-height: 100vh;
      overflow-x: hidden;
    }

    /* ── Aurora background ── */
    .aurora {
      position: fixed; inset: 0; z-index: 0; pointer-events: none;
      overflow: hidden;
    }
    .aurora::before, .aurora::after {
      content: '';
      position: absolute;
      border-radius: 50%;
      filter: blur(80px);
      opacity: .18;
      animation: drift 14s ease-in-out infinite alternate;
    }
    .aurora::before {
      width: 700px; height: 700px;
      background: radial-gradient(circle, #7c6fff, #06080f 70%);
      top: -200px; left: -150px;
    }
    .aurora::after {
      width: 600px; height: 600px;
      background: radial-gradient(circle, #f43f5e, #06080f 70%);
      bottom: -200px; right: -100px;
      animation-delay: -7s;
      animation-duration: 18s;
    }
    @keyframes drift {
      from { transform: translate(0,0) scale(1); }
      to   { transform: translate(60px, 40px) scale(1.15); }
    }

    /* ── Main layout ── */
    .page { position: relative; z-index: 1; max-width: 1100px; margin: 0 auto; padding: 48px 24px 80px; }

    /* ── Header ── */
    header { text-align: center; margin-bottom: 56px; }

    .logo {
      display: inline-flex; align-items: center; gap: 10px;
      background: var(--glass); border: 1px solid var(--border);
      border-radius: 99px; padding: 6px 18px;
      font-size: .75rem; font-weight: 600; letter-spacing: .1em;
      text-transform: uppercase; color: var(--muted);
      margin-bottom: 24px;
    }
    .logo-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 8px var(--accent); animation: pulse-dot 2s ease infinite; }
    @keyframes pulse-dot { 0%,100%{opacity:1} 50%{opacity:.3} }

    header h1 {
      font-size: clamp(2rem, 5vw, 3.2rem);
      font-weight: 900;
      letter-spacing: -1.5px;
      line-height: 1.1;
      background: linear-gradient(135deg, #fff 30%, var(--accent2));
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    header p { margin-top: 12px; color: var(--muted); font-size: 1rem; font-weight: 400; }

    /* ── Mini ticker bar ── */
    .ticker {
      display: flex; justify-content: center; gap: 24px; flex-wrap: wrap;
      margin-top: 24px;
    }
    .tick {
      display: flex; align-items: center; gap: 6px;
      background: var(--glass); border: 1px solid var(--border);
      border-radius: 99px; padding: 5px 14px;
      font-size: .78rem; font-weight: 600; color: var(--muted);
    }
    .tick.g { color: var(--up); }
    .tick.r { color: var(--down); }
    .tick-arrow { font-size: .85rem; }

    /* ── Upload area ── */
    .upload-wrap { max-width: 640px; margin: 0 auto 48px; }

    .drop-zone {
      background: var(--glass);
      border: 2px dashed var(--border);
      border-radius: var(--r);
      padding: 52px 32px;
      text-align: center;
      cursor: pointer;
      transition: border-color .25s, background .25s, transform .2s;
      backdrop-filter: blur(12px);
    }
    .drop-zone:hover  { border-color: var(--accent); background: rgba(124,111,255,.07); }
    .drop-zone.drag-over { border-color: var(--accent); background: rgba(124,111,255,.12); transform: scale(1.01); }
    .drop-zone.has-file  { border-color: rgba(16,185,129,.5); }

    .upload-icon {
      width: 64px; height: 64px; margin: 0 auto 20px;
      border-radius: 50%;
      background: linear-gradient(135deg, rgba(124,111,255,.2), rgba(167,139,250,.1));
      border: 1px solid rgba(124,111,255,.3);
      display: flex; align-items: center; justify-content: center;
      font-size: 1.8rem;
      transition: transform .3s;
    }
    .drop-zone:hover .upload-icon { transform: translateY(-4px) scale(1.05); }

    .drop-zone h3 { font-size: 1.1rem; font-weight: 700; margin-bottom: 6px; }
    .drop-zone p  { color: var(--muted); font-size: .88rem; margin-bottom: 24px; }

    #file-input { display: none; }

    .btn-pick {
      display: inline-block;
      background: linear-gradient(135deg, var(--accent), var(--accent2));
      color: #fff; padding: 11px 32px; border-radius: 10px;
      font-weight: 700; font-size: .9rem; cursor: pointer;
      box-shadow: 0 4px 24px rgba(124,111,255,.35);
      transition: transform .2s, box-shadow .2s;
    }
    .btn-pick:hover { transform: translateY(-2px); box-shadow: 0 8px 32px rgba(124,111,255,.5); }

    /* ── Preview strip ── */
    .preview-strip {
      display: none; margin-top: 16px;
      background: var(--glass); border: 1px solid var(--border); border-radius: 12px;
      padding: 12px 16px; align-items: center; gap: 14px;
    }
    .preview-strip.show { display: flex; }
    .preview-strip img { width: 56px; height: 56px; object-fit: cover; border-radius: 8px; border: 1px solid var(--border); }
    .preview-strip .fname { font-size: .88rem; font-weight: 600; flex: 1; }
    .preview-strip .fsize { font-size: .78rem; color: var(--muted); }
    .btn-remove { background: none; border: none; color: var(--muted); cursor: pointer; font-size: 1.1rem; padding: 4px; line-height: 1; transition: color .2s; }
    .btn-remove:hover { color: var(--down); }

    /* ── Analyze button ── */
    #analyze-btn {
      display: none; width: 100%; margin-top: 14px;
      padding: 14px; border: none; border-radius: var(--r);
      background: linear-gradient(135deg, var(--accent), var(--accent2));
      color: #fff; font-size: 1rem; font-weight: 800;
      letter-spacing: .03em; cursor: pointer;
      box-shadow: 0 4px 32px rgba(124,111,255,.35);
      transition: transform .2s, box-shadow .2s, opacity .2s;
      position: relative; overflow: hidden;
    }
    #analyze-btn::after {
      content: '';
      position: absolute; inset: 0;
      background: linear-gradient(90deg, transparent, rgba(255,255,255,.12), transparent);
      transform: translateX(-100%);
    }
    #analyze-btn:hover { transform: translateY(-2px); box-shadow: 0 8px 40px rgba(124,111,255,.5); }
    #analyze-btn:hover::after { animation: shimmer .8s ease; }
    #analyze-btn.loading { opacity: .7; pointer-events: none; }
    #analyze-btn.loading::after { animation: shimmer 1s linear infinite; }
    @keyframes shimmer { to { transform: translateX(100%); } }

    /* ── Scanning animation ── */
    .scanning-overlay {
      display: none; max-width: 640px; margin: 0 auto 48px;
      background: var(--glass); border: 1px solid var(--border); border-radius: var(--r);
      padding: 52px 32px; text-align: center; backdrop-filter: blur(12px);
    }
    .scanning-overlay.show { display: block; }

    .scan-ring {
      width: 80px; height: 80px; margin: 0 auto 24px;
      border-radius: 50%;
      border: 3px solid transparent;
      border-top-color: var(--accent);
      border-right-color: var(--accent2);
      animation: spin 1s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    .scanning-overlay p { color: var(--muted); font-size: .9rem; animation: fade-pulse 1.5s ease infinite; }
    @keyframes fade-pulse { 0%,100%{opacity:.5} 50%{opacity:1} }

    /* ── Result banner ── */
    .result-wrap { max-width: 640px; margin: 0 auto 56px; }

    .result-card {
      border-radius: var(--r); padding: 40px 32px;
      text-align: center; backdrop-filter: blur(20px);
      animation: rise .5s cubic-bezier(.22,1,.36,1);
      position: relative; overflow: hidden;
    }
    .result-card::before {
      content: '';
      position: absolute; inset: 0; border-radius: var(--r);
      opacity: .06;
    }
    .result-card.up {
      background: rgba(16,185,129,.08);
      border: 1px solid rgba(16,185,129,.3);
      box-shadow: 0 0 60px -10px var(--up-glow), inset 0 1px 0 rgba(16,185,129,.2);
    }
    .result-card.up::before { background: radial-gradient(ellipse at top, var(--up), transparent); }
    .result-card.down {
      background: rgba(244,63,94,.08);
      border: 1px solid rgba(244,63,94,.3);
      box-shadow: 0 0 60px -10px var(--down-glow), inset 0 1px 0 rgba(244,63,94,.2);
    }
    .result-card.down::before { background: radial-gradient(ellipse at top, var(--down), transparent); }
    .result-card.err  { background: rgba(251,146,60,.06); border: 1px solid rgba(251,146,60,.3); }

    .result-emoji { font-size: 4rem; line-height: 1; margin-bottom: 12px; display: block; animation: bounce-in .6s cubic-bezier(.34,1.56,.64,1); }
    @keyframes bounce-in { from{transform:scale(.3);opacity:0} to{transform:scale(1);opacity:1} }

    .result-dir {
      font-size: clamp(2.8rem, 8vw, 4.5rem);
      font-weight: 900; letter-spacing: -2px; line-height: 1;
    }
    .result-card.up   .result-dir { color: var(--up);   text-shadow: 0 0 40px var(--up-glow); }
    .result-card.down .result-dir { color: var(--down);  text-shadow: 0 0 40px var(--down-glow); }
    .result-card.err  .result-dir { color: #fb923c; font-size: 1.3rem; letter-spacing: 0; }

    .result-sub  { margin-top: 8px; color: var(--muted); font-size: .88rem; letter-spacing: .08em; text-transform: uppercase; }
    .result-meta { margin-top: 20px; display: flex; justify-content: center; gap: 12px; flex-wrap: wrap; }
    .badge {
      padding: 5px 14px; border-radius: 99px; font-size: .75rem; font-weight: 600;
      background: var(--glass); border: 1px solid var(--border); color: var(--muted);
    }

    @keyframes rise {
      from { transform: translateY(30px); opacity: 0; }
      to   { transform: translateY(0);    opacity: 1; }
    }

    /* ── New analysis button ── */
    .btn-again {
      display: block; width: 100%; margin-top: 16px;
      padding: 13px; border-radius: var(--r);
      background: var(--glass); border: 1px solid var(--border);
      color: var(--text); font-size: .9rem; font-weight: 600;
      cursor: pointer; transition: background .2s, border-color .2s;
    }
    .btn-again:hover { background: rgba(124,111,255,.1); border-color: var(--accent); }

    /* ── Debug accordion ── */
    .debug-section { margin-top: 16px; }
    .accordion-header {
      display: flex; align-items: center; justify-content: space-between;
      padding: 14px 20px; border-radius: var(--r);
      background: var(--glass); border: 1px solid var(--border);
      cursor: pointer; user-select: none;
      font-size: .88rem; font-weight: 600;
      transition: background .2s;
    }
    .accordion-header:hover { background: rgba(124,111,255,.07); }
    .accordion-header .acc-title { display: flex; align-items: center; gap: 10px; color: var(--muted); }
    .acc-chevron { color: var(--muted); transition: transform .3s; font-size: .85rem; }
    .accordion-body { display: none; padding-top: 20px; }
    .accordion-body.open { display: block; }
    .acc-chevron.open { transform: rotate(180deg); }

    .section-label {
      font-size: .72rem; font-weight: 700; letter-spacing: .12em;
      text-transform: uppercase; color: var(--muted);
      margin: 28px 0 12px; display: flex; align-items: center; gap: 10px;
    }
    .section-label::after { content: ''; flex: 1; height: 1px; background: var(--border); }

    .img-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
      gap: 12px;
    }

    .img-card {
      background: var(--glass); border: 1px solid var(--border); border-radius: 12px;
      overflow: hidden; cursor: zoom-in;
      transition: transform .2s, border-color .2s, box-shadow .2s;
    }
    .img-card:hover {
      transform: translateY(-4px);
      border-color: rgba(124,111,255,.4);
      box-shadow: 0 12px 40px rgba(0,0,0,.4);
    }
    .img-card-label {
      padding: 9px 14px; font-size: .72rem; font-weight: 600;
      letter-spacing: .05em; text-transform: uppercase; color: var(--muted);
      border-bottom: 1px solid var(--border);
    }
    .img-card img { width: 100%; height: auto; display: block; background: #010204; }

    /* ── Lightbox ── */
    #lightbox {
      display: none; position: fixed; inset: 0; z-index: 1000;
      backdrop-filter: blur(16px); background: rgba(6,8,15,.8);
      align-items: center; justify-content: center; cursor: zoom-out;
    }
    #lightbox.open { display: flex; animation: fade-in .2s ease; }
    #lightbox img {
      max-width: 90vw; max-height: 88vh; border-radius: 12px;
      box-shadow: 0 32px 80px rgba(0,0,0,.8);
      animation: zoom-in .2s cubic-bezier(.22,1,.36,1);
    }
    #lb-close {
      position: fixed; top: 20px; right: 24px;
      background: var(--glass); border: 1px solid var(--border); border-radius: 99px;
      width: 38px; height: 38px; display: flex; align-items: center; justify-content: center;
      color: var(--text); font-size: 1.1rem; cursor: pointer;
      transition: background .2s;
    }
    #lb-close:hover { background: rgba(244,63,94,.2); border-color: var(--down); }
    @keyframes fade-in { from{opacity:0} to{opacity:1} }
    @keyframes zoom-in { from{transform:scale(.85);opacity:0} to{transform:scale(1);opacity:1} }

    /* ── Footer ── */
    footer {
      text-align: center; padding-top: 48px; padding-bottom: 12px;
      color: var(--muted); font-size: .8rem;
      border-top: 1px solid var(--border);
    }
    footer a { color: var(--accent); text-decoration: none; }
    footer a:hover { text-decoration: underline; }
  </style>
</head>
<body>
<div class="aurora"></div>

<div class="page">

  <!-- Header -->
  <header>
    <div class="logo"><span class="logo-dot"></span> AI-Powered &bull; Computer Vision</div>
    <h1>Chart Direction<br>Analyzer</h1>
    <p>Upload any financial chart screenshot and get an instant trend signal.</p>
    <div class="ticker">
      <span class="tick g"><span class="tick-arrow">▲</span> Bullish Signal</span>
      <span class="tick r"><span class="tick-arrow">▼</span> Bearish Signal</span>
      <span class="tick">OpenCV · Canny · Hough</span>
    </div>
  </header>

  <!-- Upload -->
  {% if not result %}
  <div class="upload-wrap">
    <form method="post" enctype="multipart/form-data" id="upload-form">
      <div class="drop-zone" id="drop-zone">
        <div class="upload-icon">📊</div>
        <h3>Drop your chart image here</h3>
        <p>PNG, JPG, WEBP supported &mdash; any size</p>
        <label class="btn-pick" for="file-input">Browse Files</label>
        <input type="file" id="file-input" name="file" accept="image/*" required>
      </div>
      <div class="preview-strip" id="preview-strip">
        <img id="preview-thumb" src="" alt="">
        <div style="flex:1; min-width:0;">
          <div class="fname" id="fname">—</div>
          <div class="fsize" id="fsize">—</div>
        </div>
        <button type="button" class="btn-remove" id="btn-remove" title="Remove">✕</button>
      </div>
      <button type="submit" id="analyze-btn">⚡ Analyze Chart</button>
    </form>
  </div>
  {% endif %}

  <!-- Result -->
  {% if result %}
    <div class="result-wrap">
      {% if result.startswith("ERROR") %}
        <div class="result-card err">
          <span class="result-emoji">⚠️</span>
          <div class="result-dir">Analysis Failed</div>
          <div class="result-sub">{{ result }}</div>
        </div>
      {% else %}
        <div class="result-card {{ result | lower }}">
          {% if result == "UP" %}
            <span class="result-emoji">📈</span>
            <div class="result-dir">UPTREND</div>
          {% else %}
            <span class="result-emoji">📉</span>
            <div class="result-dir">DOWNTREND</div>
          {% endif %}
          <div class="result-sub">Detected trend direction</div>
          <div class="result-meta">
            <span class="badge">✓ Analysis complete</span>
            <span class="badge">CV Pipeline v14</span>
            <span class="badge">{% if result == "UP" %}Bullish{% else %}Bearish{% endif %} signal</span>
          </div>
        </div>
      {% endif %}
      <a href="/" class="btn-again">← Analyze another chart</a>
    </div>

    <!-- Debug accordion -->
    <div class="debug-section">
      <div class="accordion-header" id="acc-toggle">
        <span class="acc-title">🔬 Debug — CV Pipeline Internals</span>
        <span class="acc-chevron open" id="acc-chevron">▼</span>
      </div>
      <div class="accordion-body open" id="acc-body">

        <div class="section-label">Edge Detection Pipeline</div>
        <div class="img-grid">
          <div class="img-card">
            <div class="img-card-label">Raw Canny edges</div>
            <img src="/out/{{ token }}/full_edges_raw.png" loading="lazy">
          </div>
          <div class="img-card">
            <div class="img-card-label">Horizontals removed</div>
            <img src="/out/{{ token }}/full_edges_clean.png" loading="lazy">
          </div>
          <div class="img-card">
            <div class="img-card-label">Gaps bridged</div>
            <img src="/out/{{ token }}/full_edges_bridged.png" loading="lazy">
          </div>
        </div>

        <div class="section-label">Component Selection &amp; Path Tracing</div>
        <div class="img-grid">
          <div class="img-card">
            <div class="img-card-label">Selected component</div>
            <img src="/out/{{ token }}/full_component.png" loading="lazy">
          </div>
          <div class="img-card">
            <div class="img-card-label">Dilated component</div>
            <img src="/out/{{ token }}/full_component_dilated.png" loading="lazy">
          </div>
          <div class="img-card">
            <div class="img-card-label">Full trace + END marker</div>
            <img src="/out/{{ token }}/full_traced.png" loading="lazy">
          </div>
        </div>

        <div class="section-label">ROI &amp; Zoomed Analysis</div>
        <div class="img-grid">
          <div class="img-card">
            <div class="img-card-label">Original with ROI box</div>
            <img src="/out/{{ token }}/original_with_roi.png" loading="lazy">
          </div>
          <div class="img-card">
            <div class="img-card-label">Zoom 300% + trace</div>
            <img src="/out/{{ token }}/traced.png" loading="lazy">
          </div>
          <div class="img-card">
            <div class="img-card-label">Zoom raw crop</div>
            <img src="/out/{{ token }}/zoom.png" loading="lazy">
          </div>
          <div class="img-card">
            <div class="img-card-label">Edges — dotted removed (zoom)</div>
            <img src="/out/{{ token }}/edges.png" loading="lazy">
          </div>
          <div class="img-card">
            <div class="img-card-label">Edges + trace (zoom)</div>
            <img src="/out/{{ token }}/edges_traced.png" loading="lazy">
          </div>
        </div>

      </div><!-- /.accordion-body -->
    </div><!-- /.debug-section -->
  {% endif %}

  <footer>
    <p>
      Built by <a href="https://github.com/MahyudeenShahid" target="_blank">Mahyudeen Shahid</a> &nbsp;&bull;&nbsp;
      <a href="https://github.com/MahyudeenShahid/chart-direction" target="_blank">chart-direction</a> &nbsp;&bull;&nbsp;
      MIT License
    </p>
  </footer>

</div><!-- /.page -->

<!-- Lightbox -->
<div id="lightbox">
  <div id="lb-close" title="Close">✕</div>
  <img id="lightbox-img" src="" alt="">
</div>

<script>
  /* ── Upload logic ── */
  const input     = document.getElementById('file-input');
  const dropZone  = document.getElementById('drop-zone');
  const strip     = document.getElementById('preview-strip');
  const thumb     = document.getElementById('preview-thumb');
  const fname     = document.getElementById('fname');
  const fsize     = document.getElementById('fsize');
  const btnRemove = document.getElementById('btn-remove');
  const analyzeBtn= document.getElementById('analyze-btn');
  const form      = document.getElementById('upload-form');

  function fmt(bytes) {
    if (!bytes) return '';
    if (bytes < 1024)    return bytes + ' B';
    if (bytes < 1048576) return (bytes/1024).toFixed(1) + ' KB';
    return (bytes/1048576).toFixed(1) + ' MB';
  }

  function applyFile(file) {
    if (!file) return;
    const dt = new DataTransfer(); dt.items.add(file); input.files = dt.files;
    const url = URL.createObjectURL(file);
    thumb.src = url; fname.textContent = file.name; fsize.textContent = fmt(file.size);
    strip.classList.add('show');
    dropZone.classList.add('has-file');
    analyzeBtn.style.display = 'block';
    analyzeBtn.textContent = '⚡ Analyze Chart';
  }

  input.addEventListener('change', () => { if (input.files[0]) applyFile(input.files[0]); });

  btnRemove && btnRemove.addEventListener('click', () => {
    input.value = ''; strip.classList.remove('show');
    dropZone.classList.remove('has-file');
    analyzeBtn.style.display = 'none';
  });

  ['dragover','dragenter'].forEach(ev => dropZone.addEventListener(ev, e => { e.preventDefault(); dropZone.classList.add('drag-over'); }));
  ['dragleave','dragend'].forEach(ev => dropZone.addEventListener(ev, ()=> dropZone.classList.remove('drag-over')));
  dropZone.addEventListener('drop', e => {
    e.preventDefault(); dropZone.classList.remove('drag-over');
    if (e.dataTransfer.files[0]) applyFile(e.dataTransfer.files[0]);
  });

  /* loading shimmer */
  form && form.addEventListener('submit', () => {
    analyzeBtn.classList.add('loading');
    analyzeBtn.textContent = '⏳ Analyzing…';
  });

  /* ── Accordion ── */
  const toggle  = document.getElementById('acc-toggle');
  const body    = document.getElementById('acc-body');
  const chevron = document.getElementById('acc-chevron');
  if (toggle) {
    toggle.addEventListener('click', () => {
      body.classList.toggle('open');
      chevron.classList.toggle('open');
    });
  }

  /* ── Lightbox ── */
  const lb     = document.getElementById('lightbox');
  const lbImg  = document.getElementById('lightbox-img');
  const lbClose= document.getElementById('lb-close');

  document.querySelectorAll('.img-card img').forEach(img => {
    img.addEventListener('click', () => { lbImg.src = img.src; lb.classList.add('open'); });
  });
  lb.addEventListener('click', e => { if (e.target === lb || e.target === lbClose) lb.classList.remove('open'); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') lb.classList.remove('open'); });
</script>
</body>
</html>
"""

UPLOAD_DIR = "uploads"
OUT_DIR = "runs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    token = None
    if request.method == "POST":
        f = request.files.get("file")
        if not f:
            return render_template_string(HTML, result="No file received", token=None)

        token = str(uuid.uuid4())
        in_path = os.path.join(UPLOAD_DIR, f"{token}.png")
        run_dir = os.path.join(OUT_DIR, token)
        os.makedirs(run_dir, exist_ok=True)

        f.save(in_path)

        cmd = ["python", "graph_direction.py", "--image", in_path, "--outdir", run_dir]
        p = subprocess.run(cmd, capture_output=True, text=True)

        if p.returncode == 0 and p.stdout.strip():
            result = p.stdout.strip().splitlines()[0]
        else:
            result = ("ERROR: " + (p.stderr.strip()[:420] if p.stderr else "Unknown error"))

    return render_template_string(HTML, result=result, token=token)

@app.route("/out/<token>/<path:filename>")
def out_file(token, filename):
    return send_from_directory(os.path.join(OUT_DIR, token), filename)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
