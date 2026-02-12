const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const statusArea = document.getElementById('status-area');
const resultsArea = document.getElementById('results-area');
const statusText = document.getElementById('status-text');

// Drag and Drop
dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('dragover');
});

dropZone.addEventListener('dragleave', () => {
    dropZone.classList.remove('dragover');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    if (e.dataTransfer.files.length) {
        handleFile(e.dataTransfer.files[0]);
    }
});

fileInput.addEventListener('change', (e) => {
    if (fileInput.files.length) {
        handleFile(fileInput.files[0]);
    }
});

async function handleFile(file) {
    // Reset UI
    resultsArea.style.display = 'none';
    statusArea.style.display = 'block';
    statusText.innerText = "Uploading...";
    
    // Upload
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const uploadRes = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        if (!uploadRes.ok) throw new Error("Upload failed");
        
        const uploadData = await uploadRes.json();
        const filepath = uploadData.filepath;
        
        // Process
        statusText.innerText = "Analyzing and Fixing BPMN...";
        
        const processRes = await fetch('/process', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filepath })
        });
        
        if (!processRes.ok) throw new Error("Processing failed");
        
        const result = await processRes.json();
        
        // Show Results
        statusArea.style.display = 'none';
        resultsArea.style.display = 'block';
        
        document.getElementById('initial-score').innerText = result.initial_score.toFixed(1) + "%";
        document.getElementById('initial-issues').innerText = result.initial_issues;
        
        document.getElementById('final-score').innerText = result.final_score.toFixed(1) + "%";
        document.getElementById('final-issues').innerText = result.final_issues;
        
        const logContainer = document.getElementById('fix-log');
        logContainer.innerHTML = result.fixes_log.join('<br>') || "No fixes needed.";
        
        const dlBtn = document.getElementById('download-btn');
        dlBtn.href = result.download_url;
        dlBtn.style.display = 'inline-block';
        
    } catch (err) {
        statusText.innerText = "Error: " + err.message;
        statusText.style.color = "#ef4444";
    }
}
