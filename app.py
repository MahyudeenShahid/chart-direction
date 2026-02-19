# app.py
from flask import Flask, request, send_from_directory, render_template_string
import os, subprocess, uuid

app = Flask(__name__)

HTML = """
<!doctype html>
<title>Graph Direction Upload</title>
<style>
  body { font-family: Arial, sans-serif; margin: 18px; }
  .row { display: flex; gap: 16px; align-items: flex-start; flex-wrap: wrap; }
  .card { border: 1px solid #ddd; padding: 10px; border-radius: 10px; }
  img { max-width: 520px; height: auto; display: block; }
  .note { color: #444; margin-top: 8px; line-height: 1.35; }
</style>

<h2>Upload screenshot → ignore dotted line + bridge across it (v14)</h2>

<form method=post enctype=multipart/form-data>
  <input type=file name=file accept="image/*" required>
  <button type=submit>Analyze</button>
</form>

{% if result %}
  <h3>Direction: {{ result }}</h3>
  <div class="note">
    Fix: The component picker no longer rejects big chart bounding boxes unless they are dense (filled UI blocks).
  </div>

  <div class="row" style="margin-top: 14px;">
    <div class="card">
      <h4>Full edges (raw)</h4>
      <img src="/out/{{ token }}/full_edges_raw.png">
    </div>
    <div class="card">
      <h4>Full edges (dotted removed)</h4>
      <img src="/out/{{ token }}/full_edges_clean.png">
    </div>
    <div class="card">
      <h4>Full edges (bridged)</h4>
      <img src="/out/{{ token }}/full_edges_bridged.png">
    </div>
  </div>

  <div class="row" style="margin-top: 14px;">
    <div class="card">
      <h4>Full component</h4>
      <img src="/out/{{ token }}/full_component.png">
    </div>
    <div class="card">
      <h4>Full component (dilated)</h4>
      <img src="/out/{{ token }}/full_component_dilated.png">
    </div>
    <div class="card">
      <h4>Full traced + END</h4>
      <img src="/out/{{ token }}/full_traced.png">
    </div>
  </div>

  <div class="row" style="margin-top: 14px;">
    <div class="card">
      <h4>Uploaded screenshot (ROI box)</h4>
      <img src="/out/{{ token }}/original_with_roi.png">
    </div>
    <div class="card">
      <h4>Zoom 300% + trace</h4>
      <img src="/out/{{ token }}/traced.png">
    </div>
  </div>

  <div class="row" style="margin-top: 14px;">
    <div class="card">
      <h4>Edges (zoom, dotted removed)</h4>
      <img src="/out/{{ token }}/edges.png">
    </div>
    <div class="card">
      <h4>Edges + trace (zoom)</h4>
      <img src="/out/{{ token }}/edges_traced.png">
    </div>
    <div class="card">
      <h4>Zoom raw</h4>
      <img src="/out/{{ token }}/zoom.png">
    </div>
  </div>
{% endif %}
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
