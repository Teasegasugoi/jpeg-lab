from __future__ import annotations

import base64
import io
from dataclasses import dataclass

from flask import Flask, redirect, render_template_string, request, send_file, url_for
from PIL import Image


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

HTML = """
<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>JPEG Lab</title>
  <style>
    :root {
      --bg: #f4f1ea;
      --panel: #fffdf8;
      --line: #d8cfbf;
      --text: #1f1b16;
      --accent: #aa4a14;
      --accent-strong: #7f3208;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Hiragino Sans", "Yu Gothic", sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at top left, #f8d9b8, transparent 22rem),
        linear-gradient(180deg, #f7f3ec 0%, var(--bg) 100%);
    }
    .wrap {
      max-width: 1100px;
      margin: 0 auto;
      padding: 32px 20px 48px;
    }
    h1 {
      margin: 0 0 8px;
      font-size: clamp(2rem, 4vw, 3rem);
    }
    p {
      margin: 0 0 24px;
      line-height: 1.6;
    }
    .grid {
      display: grid;
      grid-template-columns: 360px 1fr;
      gap: 24px;
      align-items: start;
    }
    .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 20px;
      padding: 20px;
      box-shadow: 0 14px 40px rgba(88, 58, 28, 0.08);
    }
    .row {
      display: grid;
      gap: 8px;
      margin-bottom: 14px;
    }
    .inline {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }
    label {
      font-size: 0.95rem;
      font-weight: 700;
    }
    input[type="number"],
    input[type="file"] {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 12px 14px;
      background: white;
      font: inherit;
    }
    input[type="range"] {
      width: 100%;
    }
    .checkbox {
      display: flex;
      gap: 10px;
      align-items: center;
      font-weight: 500;
    }
    button, .download {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 48px;
      border-radius: 999px;
      border: none;
      padding: 0 18px;
      background: var(--accent);
      color: white;
      font: inherit;
      font-weight: 700;
      text-decoration: none;
      cursor: pointer;
    }
    button:hover, .download:hover {
      background: var(--accent-strong);
    }
    .meta {
      display: grid;
      gap: 10px;
      margin-top: 18px;
      font-size: 0.95rem;
    }
    .meta strong {
      display: inline-block;
      min-width: 8em;
    }
    .preview {
      display: grid;
      gap: 16px;
      justify-items: center;
    }
    .preview img {
      max-width: 100%;
      max-height: 70vh;
      border-radius: 18px;
      border: 1px solid var(--line);
      background: white;
    }
    .error {
      margin-bottom: 16px;
      color: #9f1f1f;
      font-weight: 700;
    }
    @media (max-width: 860px) {
      .grid {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>JPEG Lab</h1>
    <p>JPEG の幅・高さ・画質・目標容量をブラウザで調整できます。ファイルはローカルで処理し、保存用の JPEG を生成します。</p>
    {% if error %}
      <div class="error">{{ error }}</div>
    {% endif %}
    <div class="grid">
      <form class="panel" method="post" action="/process" enctype="multipart/form-data">
        <div class="row">
          <label for="image">JPEG ファイル</label>
          <input id="image" name="image" type="file" accept=".jpg,.jpeg,image/jpeg" required>
        </div>
        <div class="inline">
          <div class="row">
            <label for="width">幅</label>
            <input id="width" name="width" type="number" min="1" value="{{ form.width }}">
          </div>
          <div class="row">
            <label for="height">高さ</label>
            <input id="height" name="height" type="number" min="1" value="{{ form.height }}">
          </div>
        </div>
        <div class="row">
          <label class="checkbox">
            <input name="keep_aspect" type="checkbox" value="1" {% if form.keep_aspect %}checked{% endif %}>
            縦横比を維持する
          </label>
        </div>
        <div class="row">
          <label for="quality">JPEG画質: <span id="quality-value">{{ form.quality }}</span></label>
          <input id="quality" name="quality" type="range" min="1" max="95" value="{{ form.quality }}" oninput="document.getElementById('quality-value').textContent = this.value">
        </div>
        <div class="row">
          <label for="target_kb">目標容量 (KB, 任意)</label>
          <input id="target_kb" name="target_kb" type="number" min="1" value="{{ form.target_kb }}">
        </div>
        <button type="submit">プレビュー更新</button>
      </form>

      <div class="panel preview">
        {% if result %}
          <img src="data:image/jpeg;base64,{{ result.preview_b64 }}" alt="Preview">
          <div class="meta">
            <div><strong>元サイズ</strong>{{ result.original_width }} x {{ result.original_height }}</div>
            <div><strong>出力サイズ</strong>{{ result.output_width }} x {{ result.output_height }}</div>
            <div><strong>元容量</strong>{{ result.original_size_label }}</div>
            <div><strong>出力容量</strong>{{ result.output_size_label }}</div>
            <div><strong>画質</strong>{{ result.quality }}</div>
          </div>
          <a class="download" href="{{ url_for('download') }}">JPEG を保存</a>
        {% else %}
          <p>JPEG を選んでプレビュー更新すると、ここに結果が表示されます。</p>
        {% endif %}
      </div>
    </div>
  </div>
</body>
</html>
"""


@dataclass
class FormState:
    width: str = ""
    height: str = ""
    quality: int = 85
    target_kb: str = ""
    keep_aspect: bool = True


@dataclass
class PreviewResult:
    preview_b64: str
    original_width: int
    original_height: int
    output_width: int
    output_height: int
    original_size_label: str
    output_size_label: str
    quality: int


LAST_OUTPUT: io.BytesIO | None = None


def format_bytes(size: int) -> str:
    units = ["B", "KB", "MB", "GB"]
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


def parse_positive_int(raw: str, field_name: str, optional: bool = False) -> int | None:
    value = raw.strip()
    if not value:
        if optional:
            return None
        raise ValueError(f"{field_name} を入力してください。")

    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} は整数で入力してください。") from exc

    if parsed < 1:
        raise ValueError(f"{field_name} は 1 以上で入力してください。")
    return parsed


def encode_jpeg_bytes(image: Image.Image, quality: int) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=quality, optimize=True)
    return buffer.getvalue()


def find_quality_for_target(image: Image.Image, target_bytes: int) -> tuple[int, bytes]:
    low = 1
    high = 95
    best_quality = 1
    best_data = encode_jpeg_bytes(image, best_quality)

    while low <= high:
        mid = (low + high) // 2
        data = encode_jpeg_bytes(image, mid)
        if len(data) <= target_bytes:
            best_quality = mid
            best_data = data
            low = mid + 1
        else:
            high = mid - 1

    return best_quality, best_data


def resize_to_dimensions(
    image: Image.Image,
    width: int | None,
    height: int | None,
    keep_aspect: bool,
) -> Image.Image:
    if width is None and height is None:
        return image.copy()

    source_width, source_height = image.size

    if keep_aspect:
        if width and height:
            ratio = min(width / source_width, height / source_height)
            width = max(1, round(source_width * ratio))
            height = max(1, round(source_height * ratio))
        elif width:
            ratio = width / source_width
            height = max(1, round(source_height * ratio))
        elif height:
            ratio = height / source_height
            width = max(1, round(source_width * ratio))
    else:
        width = width or source_width
        height = height or source_height

    return image.resize((width or source_width, height or source_height), Image.Resampling.LANCZOS)


@app.get("/")
def index():
    return render_template_string(HTML, form=FormState(), result=None, error=None)


@app.post("/process")
def process():
    global LAST_OUTPUT

    uploaded = request.files.get("image")
    form = FormState(
        width=request.form.get("width", ""),
        height=request.form.get("height", ""),
        quality=int(request.form.get("quality", 85)),
        target_kb=request.form.get("target_kb", ""),
        keep_aspect=request.form.get("keep_aspect") == "1",
    )

    try:
        if not uploaded or not uploaded.filename:
            raise ValueError("JPEG ファイルを選択してください。")

        source_bytes = uploaded.read()
        with Image.open(io.BytesIO(source_bytes)) as opened:
            if opened.format != "JPEG":
                raise ValueError("JPEG ファイルのみ対応しています。")
            image = opened.convert("RGB")

        width = parse_positive_int(form.width, "幅", optional=True)
        height = parse_positive_int(form.height, "高さ", optional=True)
        target_kb = parse_positive_int(form.target_kb, "目標容量", optional=True)

        resized = resize_to_dimensions(image, width, height, form.keep_aspect)
        if target_kb is not None:
            quality, output_bytes = find_quality_for_target(resized, target_kb * 1024)
            form.quality = quality
        else:
            quality = max(1, min(95, form.quality))
            output_bytes = encode_jpeg_bytes(resized, quality)

        LAST_OUTPUT = io.BytesIO(output_bytes)
        LAST_OUTPUT.seek(0)

        result = PreviewResult(
            preview_b64=base64.b64encode(output_bytes).decode("ascii"),
            original_width=image.width,
            original_height=image.height,
            output_width=resized.width,
            output_height=resized.height,
            original_size_label=format_bytes(len(source_bytes)),
            output_size_label=format_bytes(len(output_bytes)),
            quality=quality,
        )
        return render_template_string(HTML, form=form, result=result, error=None)
    except ValueError as exc:
        return render_template_string(HTML, form=form, result=None, error=str(exc)), 400


@app.get("/download")
def download():
    if LAST_OUTPUT is None:
        return redirect(url_for("index"))

    LAST_OUTPUT.seek(0)
    return send_file(
        LAST_OUTPUT,
        mimetype="image/jpeg",
        as_attachment=True,
        download_name="jpeg-lab-output.jpg",
    )


def main() -> None:
    app.run(debug=True, port=8000)


if __name__ == "__main__":
    main()
