import cv2
import os
import subprocess
import numpy as np
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

OUTPUT_DIR = "lightning_clips"
CONCAT_FILE = "clips_list.txt"
FINAL_MONTAGE = "final_lightning_montage.mp4"

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>StormCut Studio</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f172a; color: #f8fafc; max-width: 600px; margin: 50px auto; padding: 20px; }
        .card { background: #1e293b; padding: 30px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); }
        h1 { margin-top: 0; color: #38bdf8; font-size: 24px; }
        .form-group { margin-bottom: 20px; }
        label { display: block; margin-bottom: 8px; font-weight: 500; font-size: 14px; color: #94a3b8; }
        input[type="text"], input[type="number"] { width: 100%; padding: 10px; background: #0f172a; border: 1px solid #334155; border-radius: 6px; color: white; box-sizing: border-box; }
        .slider-val { font-weight: bold; color: #38bdf8; }
        button { background: #0284c7; color: white; border: none; padding: 12px 20px; border-radius: 6px; cursor: pointer; font-weight: 600; width: 100%; font-size: 16px; transition: background 0.2s; }
        button:hover { background: #0369a1; }
        #status { margin-top: 20px; padding: 15px; border-radius: 6px; display: none; background: #334155; font-size: 14px; white-space: pre-wrap; }
    </style>
</head>
<body>
    <div class="card">
        <h1>StormCut Studio</h1>
        <p style="color: #94a3b8; font-size: 14px; margin-bottom: 25px;">Process long storm footage and compile lightning highlights automatically.</p>
        
        <div class="form-group">
            <label>Source Video Filename</label>
            <input type="text" id="sourceVideo" value="storm.mp4">
        </div>
        <div class="form-group">
            <label>Analysis Proxy Filename</label>
            <input type="text" id="analysisVideo" value="storm_analysis.mp4">
        </div>
        <div class="form-group">
            <label>Brightness Delta Threshold (Recommended: 20)</label>
            <input type="number" id="threshold" value="20">
        </div>
        <div class="form-group">
            <label>Max Montage Clips</label>
            <input type="number" id="maxClips" value="50">
        </div>
        
        <button onclick="runStormCut()">Generate Lightning Montage</button>
        <div id="status"></div>
    </div>

    <script>
        async function runStormCut() {
            const statusDiv = document.getElementById('status');
            statusDiv.style.display = 'block';
            statusDiv.innerHTML = "Processing video layers... analyzing frame luminosity... Please wait.";
            
            const response = await fetch('/process', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    source: document.getElementById('sourceVideo').value,
                    analysis: document.getElementById('analysisVideo').value,
                    threshold: parseInt(document.getElementById('threshold').value),
                    max_clips: parseInt(document.getElementById('maxClips').value)
                })
            });
            
            const data = await response.json();
            if(data.success) {
                statusDiv.innerHTML = `Success! Found ${data.count} strikes.\\n Saved montage as: ${data.montage_path}`;
                statusDiv.style.background = "#065f46";
            } else {
                statusDiv.innerHTML = `Error: \${data.error}`;
                statusDiv.style.background = "#991b1b";
            }
        }
    </script>
</body>
</html>
"""

# --- CORE ENGINE LOGIC ---
def find_lightning_timestamps(video_path, threshold, clip_duration, padding_before):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return None
    
    strike_data = []
    prev_brightness = None
    frame_number = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        current_brightness = np.mean(gray)
        
        if prev_brightness is not None:
            diff = current_brightness - prev_brightness
            if diff > threshold:
                strike_time = frame_number 
                start_time = max(0, strike_time - padding_before)
                # Save both the intensity delta and the timestamp to allow intelligent sorting
                strike_data.append((diff, start_time))
                
                # Jump forward past this strike duration
                for _ in range(clip_duration - 1):
                    cap.read()
                    frame_number += 1
                prev_brightness = None
                frame_number += 1
                continue
                
        prev_brightness = current_brightness
        frame_number += 1
        
    cap.release()
    return strike_data

def compile_montage(source_video, strike_data, max_clips, clip_duration):
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    # Clean up previous workspace artifacts if they exist
    for f in [CONCAT_FILE, FINAL_MONTAGE]:
        if os.path.exists(f): os.remove(f)

    # Sort strikes by intensity (highest delta first) and extract up to max_clips
    strike_data.sort(reverse=True, key=lambda x: x[0])
    selected_strikes = strike_data[:max_clips]
    
    # Sort chronologically to preserve real-time continuity in the montage
    selected_strikes.sort(key=lambda x: x[1])
    
    clip_paths = []
    
    # Extract isolated fragments
    for i, (_, start_time) in enumerate(selected_strikes):
        output_file = os.path.join(OUTPUT_DIR, f"lightning_{i+1:03d}.mp4")
        if os.path.exists(output_file): os.remove(output_file)
        
        cmd = [
            'ffmpeg', '-y', '-ss', str(start_time), '-i', source_video,
            '-t', str(clip_duration), '-c:v', 'copy', '-c:a', 'copy', output_file
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        clip_paths.append(output_file)

    if not clip_paths:
        return 0

    # Build intermediate index mapping document for FFmpeg's concat engine
    with open(CONCAT_FILE, "w") as f:
        for p in clip_paths:
            # Format requires forward slashes or safe path resolution
            f.write(f"file '{p.replace(os.sep, '/')}'\n")

    # Seamlessly bind all selected files back-to-back safely
    concat_cmd = [
        'ffmpeg', '-y', '-f', 'concat', '-safe', '0',
        '-i', CONCAT_FILE, '-c', 'copy', FINAL_MONTAGE
    ]
    subprocess.run(concat_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    # Clear index mapping document
    if os.path.exists(CONCAT_FILE): os.remove(CONCAT_FILE)
        
    return len(clip_paths)

# --- WEB ENDPOINTS ---
@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/process', methods=['POST'])
def process():
    data = request.json
    source = data.get('source', 'storm.mp4')
    analysis = data.get('analysis', 'storm_analysis.mp4')
    threshold = data.get('threshold', 20)
    max_clips = data.get('max_clips', 50)
    
    if not os.path.exists(analysis) or not os.path.exists(source):
        return jsonify({'success': False, 'error': 'Source files missing from script folder.'})
        
    try:
        strikes = find_lightning_timestamps(analysis, threshold, clip_duration=4, padding_before=1)
        if not strikes:
            return jsonify({'success': False, 'error': 'No strikes caught. Try lowering threshold.'})
            
        count = compile_montage(source, strikes, max_clips, clip_duration=4)
        return jsonify({'success': True, 'count': count, 'montage_path': FINAL_MONTAGE})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == "__main__":
    print("StormCut Studio Server booting up...")
    print("Open your browser and go to: http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
