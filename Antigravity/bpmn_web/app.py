import os
import sys
import uuid
import json
from flask import Flask, render_template, request, send_file, jsonify

# Add parent directory to path to import bpmn_tool
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bpmn_tool.checker import BPMNChecker
from bpmn_tool.fixer import BPMNFixer

app = Flask(__name__)
UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and (file.filename.endswith('.bpmn') or file.filename.endswith('.xml') or file.filename.endswith('.bpmn2')):
        filename = f"{uuid.uuid4().hex}_{file.filename}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        return jsonify({'filepath': filepath, 'filename': file.filename})
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/process', methods=['POST'])
def process_file():
    data = request.json
    filepath = data.get('filepath')
    
    if not filepath or not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404

    # Initial Check
    checker = BPMNChecker(filepath)
    score, issues = checker.check()
    
    initial_report = checker.get_report(score, issues)
    initial_score = score
    initial_issues_count = len(issues)
    
    # Fix Loop
    iteration = 0
    max_iterations = 100
    fixes_log = []
    
    while score < 100.0 and iteration < max_iterations:
        fixer = BPMNFixer(checker)
        fixes_applied = fixer.fix(issues)
        fixes_log.append(f"Iteration {iteration+1}: Applied {fixes_applied} fixes.")
        
        # Re-check
        score, issues = checker.check()
        iteration += 1

    final_score = score
    final_issues_count = len(issues)
    
    # Save fixed file
    fixed_filename = f"fixed_{os.path.basename(filepath)}"
    fixed_filepath = os.path.join(UPLOAD_FOLDER, fixed_filename)
    checker.tree.write(fixed_filepath)
    
    return jsonify({
        'initial_score': initial_score,
        'initial_issues': initial_issues_count,
        'final_score': final_score,
        'final_issues': final_issues_count,
        'fixes_log': fixes_log,
        'download_url': f"/download/{fixed_filename}"
    })

@app.route('/download/<filename>')
def download_file(filename):
    return send_file(os.path.join(UPLOAD_FOLDER, filename), as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000, host='0.0.0.0')
