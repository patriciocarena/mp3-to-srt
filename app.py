import os
import re
import subprocess
import tempfile
from pathlib import Path
from flask import Flask, request, jsonify, send_file, render_template

app = Flask(__name__)
UPLOAD_FOLDER = Path(__file__).parent / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {'.mp3', '.m4a', '.aac', '.wav', '.mp4', '.mov', '.mkv'}


def fmt(s):
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = int(s % 60)
    ms = int((s % 1) * 1000)
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"


def group_words(all_words, max_words=6):
    """Group word-level timestamps into natural subtitle segments."""
    if not all_words:
        return []

    segments = []
    current = []

    for i, (start, end, word) in enumerate(all_words):
        current.append((start, end, word))

        ends_sentence = word.endswith(('.', '!', '?'))
        ends_clause = word.endswith(',') and len(current) >= 3
        long_pause = (i + 1 < len(all_words) and
                      all_words[i + 1][0] - end > 0.5)
        at_max = len(current) >= max_words

        if ends_sentence or ends_clause or long_pause or at_max:
            seg_start = current[0][0]
            seg_end = current[-1][1]
            text = ' '.join(w for _, _, w in current)
            segments.append((seg_start, seg_end, text))
            current = []

    if current:
        seg_start = current[0][0]
        seg_end = current[-1][1]
        text = ' '.join(w for _, _, w in current)
        segments.append((seg_start, seg_end, text))

    return segments


def transcribe(audio_path, custom_name=None, max_words=6):
    from faster_whisper import WhisperModel

    suffix = Path(audio_path).suffix.lower()
    tmp_wav = tempfile.mktemp(suffix='.wav')

    # Extract audio if video
    if suffix in ('.mp4', '.mov', '.mkv'):
        tmp_m4a = tempfile.mktemp(suffix='.m4a')
        subprocess.run([
            'avconvert', '--source', audio_path,
            '--preset', 'PresetAppleM4A',
            '--output', tmp_m4a, '--replace'
        ], check=True, capture_output=True)
        audio_path = tmp_m4a

    # Convert to WAV
    subprocess.run([
        'afconvert', audio_path, tmp_wav,
        '-d', 'LEI16@16000', '-f', 'WAVE', '-c', '1'
    ], check=True, capture_output=True)

    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        tmp_wav,
        beam_size=5,
        language=None,
        vad_filter=False,
        word_timestamps=True,
        condition_on_previous_text=True,
        no_speech_threshold=0.3,
        log_prob_threshold=-0.5,
    )

    all_words = []
    for seg in segments:
        if seg.words:
            for w in seg.words:
                all_words.append((w.start, w.end, w.word.strip()))

    grouped = group_words(all_words, max_words=max_words)

    lines = []
    for i, (start, end, text) in enumerate(grouped, 1):
        lines.append(f"{i}\n{fmt(start)} --> {fmt(end)}\n{text}")

    srt_content = "\n\n".join(lines) + "\n"

    # Clean up temp files
    for f in [tmp_wav]:
        try:
            os.remove(f)
        except Exception:
            pass

    return srt_content, info.language, len(lines)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/transcribe', methods=['POST'])
def handle_transcribe():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    custom_name = request.form.get('custom_name', '').strip()
    density = request.form.get('density', 'normal')  # normal / many

    if not file.filename:
        return jsonify({'error': 'Empty filename'}), 400

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({'error': f'Unsupported file type: {ext}'}), 400

    # Save upload
    safe_input = UPLOAD_FOLDER / f"input{ext}"
    file.save(safe_input)

    max_words = 3 if density == 'many' else 6

    try:
        srt_content, lang, count = transcribe(str(safe_input), custom_name, max_words)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

    # Determine output filename
    if custom_name:
        out_name = custom_name if custom_name.endswith('.srt') else custom_name + '.srt'
    else:
        out_name = Path(file.filename).stem + '.srt'

    out_path = UPLOAD_FOLDER / out_name
    out_path.write_text(srt_content, encoding='utf-8')

    return jsonify({
        'filename': out_name,
        'language': lang,
        'count': count,
        'preview': srt_content[:800]
    })


@app.route('/download/<filename>')
def download(filename):
    # Sanitize filename
    filename = Path(filename).name
    path = UPLOAD_FOLDER / filename
    if not path.exists():
        return 'File not found', 404
    return send_file(path, as_attachment=True)


if __name__ == '__main__':
    app.run(debug=False, port=5123)
