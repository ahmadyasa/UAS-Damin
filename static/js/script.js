document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const uploadArea = document.getElementById('upload-area');
    const fileInput = document.getElementById('file-input');
    const browseBtn = document.getElementById('browse-btn');
    const uploadContent = document.getElementById('upload-content');
    const previewContainer = document.getElementById('preview-container');
    const imagePreview = document.getElementById('image-preview');
    const removeBtn = document.getElementById('remove-btn');
    const predictBtn = document.getElementById('predict-btn');
    const loadingState = document.getElementById('loading-state');
    const resultState = document.getElementById('result-state');
    const resultBadge = document.getElementById('result-badge');
    const resultIcon = document.getElementById('result-icon');
    const resultText = document.getElementById('result-text');
    const confidenceFill = document.getElementById('confidence-fill');
    const confidenceValue = document.getElementById('confidence-value');

    let currentFile = null;

    // --- Event Listeners for Drag & Drop ---

    // Prevent default behaviors for drag events
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    // Highlight drop area when dragging over
    ['dragenter', 'dragover'].forEach(eventName => {
        uploadArea.addEventListener(eventName, () => {
            if(!currentFile) uploadArea.classList.add('dragover');
        }, false);
    });

    // Remove highlight when dragging leaves
    ['dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, () => {
            uploadArea.classList.remove('dragover');
        }, false);
    });

    // Handle dropped files
    uploadArea.addEventListener('drop', (e) => {
        if(currentFile) return; // Don't allow drop if file already selected
        let dt = e.dataTransfer;
        let files = dt.files;
        handleFiles(files);
    }, false);

    // --- Event Listeners for Click to Upload ---
    
    // Trigger file input click when clicking the browse button or the upload area (if no file)
    browseBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        fileInput.click();
    });

    uploadArea.addEventListener('click', () => {
        if(!currentFile) fileInput.click();
    });

    fileInput.addEventListener('change', function() {
        handleFiles(this.files);
    });

    // --- File Handling Functions ---

    function handleFiles(files) {
        if (files.length === 0) return;
        
        const file = files[0];
        
        // Validate file type
        const validTypes = ['image/jpeg', 'image/png', 'image/jpg'];
        if (!validTypes.includes(file.type)) {
            alert('Silakan unggah file gambar (JPG, JPEG, PNG).');
            return;
        }

        currentFile = file;
        showPreview(file);
    }

    function showPreview(file) {
        // Hide upload text, show preview
        uploadContent.classList.add('hidden');
        previewContainer.classList.remove('hidden');
        predictBtn.classList.remove('hidden');
        
        // Hide previous results
        resultState.classList.add('hidden');

        // Create object URL for preview
        const objectUrl = URL.createObjectURL(file);
        imagePreview.src = objectUrl;
    }

    // Remove file
    removeBtn.addEventListener('click', (e) => {
        e.stopPropagation(); // Prevent triggering upload area click
        
        // Reset state
        currentFile = null;
        fileInput.value = '';
        
        // UI Updates
        previewContainer.classList.add('hidden');
        predictBtn.classList.add('hidden');
        resultState.classList.add('hidden');
        uploadContent.classList.remove('hidden');
        
        // Clean up object URL
        URL.revokeObjectURL(imagePreview.src);
        imagePreview.src = '';
    });

    // --- Prediction Logic ---

    predictBtn.addEventListener('click', async () => {
        if (!currentFile) return;

        // UI Setup for loading
        predictBtn.classList.add('hidden');
        resultState.classList.add('hidden');
        loadingState.classList.remove('hidden');
        
        // Reset confidence bar animation
        confidenceFill.style.width = '0%';

        const formData = new FormData();
        formData.append('file', currentFile);

        try {
            const response = await fetch('/predict', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            // Hide loading
            loadingState.classList.add('hidden');

            if (response.ok && data.success) {
                showResult(data.prediction, data.probability);
            } else {
                alert('Error: ' + (data.error || 'Terjadi kesalahan saat memprediksi.'));
                predictBtn.classList.remove('hidden');
            }
        } catch (error) {
            console.error('Error:', error);
            loadingState.classList.add('hidden');
            predictBtn.classList.remove('hidden');
            alert('Gagal terhubung ke server. Pastikan server Flask sedang berjalan.');
        }
    });

    function showResult(prediction, probability) {
        resultState.classList.remove('hidden');
        predictBtn.classList.remove('hidden'); // Show predict button again to allow re-predict or show it's done
        predictBtn.innerHTML = '<i class="ph ph-arrow-counter-clockwise"></i> Coba Gambar Lain';
        
        // Change button action to reset
        predictBtn.onclick = () => {
            removeBtn.click();
            predictBtn.innerHTML = '<i class="ph ph-magic-wand"></i> Prediksi Gambar';
            predictBtn.onclick = null; // Remove this handler so the original event listener fires next time
        };

        // Update UI based on prediction
        resultBadge.className = 'result-badge'; // Reset classes
        
        if (prediction.toLowerCase() === 'cat') {
            resultText.textContent = 'Kucing';
            resultBadge.classList.add('cat');
            resultIcon.className = 'ph ph-cat';
        } else {
            resultText.textContent = 'Anjing';
            resultBadge.classList.add('dog');
            resultIcon.className = 'ph ph-dog';
        }

        confidenceValue.textContent = probability;
        
        // Animate confidence bar (setTimeout to ensure transition triggers)
        setTimeout(() => {
            confidenceFill.style.width = probability;
        }, 100);
    }
});
