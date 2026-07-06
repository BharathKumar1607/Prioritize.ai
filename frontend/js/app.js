/**
 * Prioritize.ai — Frontend Application
 *
 * Fetches ranked priorities from /api/dashboard,
 * renders interactive priority cards with Impact Score gauges,
 * handles text + audio submission, and auto-refreshes the list.
 */

const API_BASE = window.location.origin;

// ── DOM References ──────────────────────────────────────────────────────────

const priorityList     = document.getElementById('priority-list');
const totalRequestsEl  = document.getElementById('total-requests');
const totalGroupsEl    = document.getElementById('total-groups');
const modeLabelEl      = document.getElementById('mode-label');
const btnTextMode      = document.getElementById('btn-text-mode');
const btnAudioMode     = document.getElementById('btn-audio-mode');
const textInputGroup   = document.getElementById('text-input-group');
const audioInputGroup  = document.getElementById('audio-input-group');
const requestText      = document.getElementById('request-text');
const charCount        = document.getElementById('char-count');
const dropzone         = document.getElementById('dropzone');
const audioFileInput   = document.getElementById('audio-file-input');
const filePreview      = document.getElementById('file-preview');
const fileName         = document.getElementById('file-name');
const fileSize         = document.getElementById('file-size');
const removeFileBtn    = document.getElementById('remove-file');
const btnSubmit        = document.getElementById('btn-submit');
const resultContainer  = document.getElementById('result-container');
const toastContainer   = document.getElementById('toast-container');

let currentMode = 'text';    // 'text' or 'audio'
let selectedFile = null;     // Audio file reference
let isSubmitting = false;


// ── Initialize ──────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
  fetchDashboard();
  setupEventListeners();
  // Auto-refresh every 30 seconds
  setInterval(fetchDashboard, 30000);
});


// ── Dashboard Fetch & Render ────────────────────────────────────────────────

async function fetchDashboard() {
  try {
    const res = await fetch(`${API_BASE}/api/dashboard?top_n=5`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    totalRequestsEl.textContent = data.total_requests;
    totalGroupsEl.textContent   = data.total_groups;

    renderPriorityCards(data.top_priorities);
  } catch (err) {
    console.error('Dashboard fetch failed:', err);
    // Don't overwrite cards on error — keep stale data visible
  }
}


function renderPriorityCards(priorities) {
  if (!priorities || priorities.length === 0) {
    priorityList.innerHTML = `
      <div class="empty-state">
        <div class="icon">&#x1F4ED;</div>
        <h3>No requests yet</h3>
        <p>Submit a citizen request using the form to get started.</p>
      </div>
    `;
    return;
  }

  priorityList.innerHTML = priorities.map((p, i) => {
    const maxUrg = p.max_urgency || Math.ceil(p.avg_urgency);
    const scoreClass = p.impact_score >= 70 ? 'high' : p.impact_score >= 40 ? 'medium' : 'low';

    // SVG ring gauge — circumference of r=20 circle = 2*PI*20 ≈ 125.66
    const circumference = 125.66;
    const offset = circumference - (p.impact_score / 100) * circumference;

    return `
      <div class="priority-card" data-urgency="${maxUrg}" style="animation-delay: ${i * 80}ms">
        <div class="card-header">
          <div>
            <div class="card-rank">Priority #${p.rank}</div>
            <div class="card-summary">${escapeHtml(p.representative_summary)}</div>
          </div>
          <div class="impact-score">
            <div class="score-ring">
              <svg viewBox="0 0 48 48">
                <circle class="ring-bg" cx="24" cy="24" r="20"></circle>
                <circle class="ring-fill ${scoreClass}" cx="24" cy="24" r="20"
                  stroke-dasharray="${circumference}"
                  stroke-dashoffset="${offset}">
                </circle>
              </svg>
              <div class="score-value">${p.impact_score}</div>
            </div>
            <div class="score-label">Impact<br>Score</div>
          </div>
        </div>
        <div class="card-meta">
          <span class="badge badge-category" data-cat="${escapeHtml(p.category)}">
            ${getCategoryIcon(p.category)} ${escapeHtml(p.category)}
          </span>
          <span class="badge badge-location">
            <span class="icon">&#x1F4CD;</span> ${escapeHtml(p.location_area)}
          </span>
          <span class="badge badge-volume">
            &#x1F4E3; ${p.volume} request${p.volume !== 1 ? 's' : ''}
          </span>
          <span class="badge badge-urgency" data-urgency="${maxUrg}">
            Urgency: ${p.avg_urgency.toFixed(1)}/5
          </span>
        </div>
      </div>
    `;
  }).join('');
}


// ── Input Mode Toggle ───────────────────────────────────────────────────────

function setupEventListeners() {
  // Mode toggle
  btnTextMode.addEventListener('click', () => switchMode('text'));
  btnAudioMode.addEventListener('click', () => switchMode('audio'));

  // Character counter
  requestText.addEventListener('input', () => {
    charCount.textContent = requestText.value.length;
  });

  // Dropzone interactions
  dropzone.addEventListener('click', () => audioFileInput.click());
  dropzone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropzone.classList.add('dragover');
  });
  dropzone.addEventListener('dragleave', () => {
    dropzone.classList.remove('dragover');
  });
  dropzone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropzone.classList.remove('dragover');
    if (e.dataTransfer.files.length > 0) {
      handleAudioFile(e.dataTransfer.files[0]);
    }
  });
  audioFileInput.addEventListener('change', () => {
    if (audioFileInput.files.length > 0) {
      handleAudioFile(audioFileInput.files[0]);
    }
  });
  removeFileBtn.addEventListener('click', clearAudioFile);

  // Submit
  btnSubmit.addEventListener('click', handleSubmit);

  // Enter key in textarea (Ctrl+Enter to submit)
  requestText.addEventListener('keydown', (e) => {
    if (e.ctrlKey && e.key === 'Enter') {
      handleSubmit();
    }
  });
}


function switchMode(mode) {
  currentMode = mode;
  btnTextMode.classList.toggle('active', mode === 'text');
  btnAudioMode.classList.toggle('active', mode === 'audio');
  textInputGroup.classList.toggle('hidden', mode !== 'text');
  audioInputGroup.classList.toggle('hidden', mode !== 'audio');
  resultContainer.classList.add('hidden');
  resultContainer.innerHTML = '';
}


function handleAudioFile(file) {
  const maxSize = 10 * 1024 * 1024; // 10 MB
  const allowedTypes = ['audio/wav', 'audio/wave', 'audio/x-wav', 'audio/mp3', 'audio/mpeg', 'audio/ogg', 'audio/webm', 'audio/mp4', 'audio/x-m4a'];

  if (!allowedTypes.includes(file.type) && !file.name.match(/\.(wav|mp3|ogg|webm|m4a)$/i)) {
    showToast('Unsupported audio format. Use WAV, MP3, OGG, or WebM.', 'error');
    return;
  }
  if (file.size > maxSize) {
    showToast(`File too large (${(file.size / (1024*1024)).toFixed(1)} MB). Max 10 MB.`, 'error');
    return;
  }

  selectedFile = file;
  fileName.textContent = file.name;
  fileSize.textContent = `(${(file.size / (1024*1024)).toFixed(1)} MB)`;
  filePreview.classList.remove('hidden');
  dropzone.classList.add('hidden');
}


function clearAudioFile() {
  selectedFile = null;
  audioFileInput.value = '';
  filePreview.classList.add('hidden');
  dropzone.classList.remove('hidden');
}


// ── Submission Handler ──────────────────────────────────────────────────────

async function handleSubmit() {
  if (isSubmitting) return;

  // Validate
  if (currentMode === 'text') {
    const text = requestText.value.trim();
    if (text.length < 10) {
      showToast('Please enter at least 10 characters describing the issue.', 'error');
      requestText.focus();
      return;
    }
  } else {
    if (!selectedFile) {
      showToast('Please select an audio file to upload.', 'error');
      return;
    }
  }

  // Start loading
  isSubmitting = true;
  const btnLabel = btnSubmit.querySelector('.btn-label');
  const originalText = btnLabel.textContent;
  btnLabel.innerHTML = '<span class="spinner"></span> Processing...';
  btnSubmit.disabled = true;
  resultContainer.classList.add('hidden');
  resultContainer.innerHTML = '';

  try {
    let response;

    if (currentMode === 'text') {
      response = await fetch(`${API_BASE}/api/submit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: requestText.value.trim() }),
      });
    } else {
      const formData = new FormData();
      formData.append('file', selectedFile);
      response = await fetch(`${API_BASE}/api/submit/audio`, {
        method: 'POST',
        body: formData,
      });
    }

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${response.status}`);
    }

    const result = await response.json();

    // Show result card
    renderResult(result);
    showToast('Request submitted and analyzed successfully!', 'success');

    // Clear form
    if (currentMode === 'text') {
      requestText.value = '';
      charCount.textContent = '0';
    } else {
      clearAudioFile();
    }

    // Refresh priority list after a short delay (let the server process)
    setTimeout(fetchDashboard, 500);

  } catch (err) {
    console.error('Submission failed:', err);
    showToast(`Submission failed: ${err.message}`, 'error');
  } finally {
    isSubmitting = false;
    btnLabel.textContent = originalText;
    btnSubmit.disabled = false;
  }
}


function renderResult(result) {
  const urgencyLabels = { 1: 'Low', 2: 'Minor', 3: 'Moderate', 4: 'Serious', 5: 'Critical' };

  resultContainer.innerHTML = `
    <div class="result-card">
      <h4>&#x2705; AI Analysis Complete</h4>
      <div class="result-field">
        <span class="label">Summary</span>
        <span class="value">${escapeHtml(result.summary)}</span>
      </div>
      <div class="result-field">
        <span class="label">Location</span>
        <span class="value">${escapeHtml(result.location_area)}</span>
      </div>
      <div class="result-field">
        <span class="label">Category</span>
        <span class="value">${escapeHtml(result.category)}</span>
      </div>
      <div class="result-field">
        <span class="label">Urgency</span>
        <span class="value" style="color: var(--urgency-${result.urgency_score});">
          ${result.urgency_score}/5 (${urgencyLabels[result.urgency_score] || 'Unknown'})
        </span>
      </div>
      <div class="result-field">
        <span class="label">Request ID</span>
        <span class="value" style="font-family: monospace; font-size: 0.8rem;">${escapeHtml(result.id)}</span>
      </div>
    </div>
  `;
  resultContainer.classList.remove('hidden');
}


// ── Toast Notifications ─────────────────────────────────────────────────────

function showToast(message, type = 'info') {
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;

  const icon = type === 'success' ? '&#x2705;' : type === 'error' ? '&#x26A0;&#xFE0F;' : '&#x2139;&#xFE0F;';
  toast.innerHTML = `<span>${icon}</span><span>${escapeHtml(message)}</span>`;

  toastContainer.appendChild(toast);

  // Auto-dismiss after 4 seconds
  setTimeout(() => {
    toast.classList.add('toast-exit');
    setTimeout(() => toast.remove(), 250);
  }, 4000);
}


// ── Utility Functions ───────────────────────────────────────────────────────

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text || '';
  return div.innerHTML;
}


function getCategoryIcon(category) {
  const icons = {
    'Water & Sanitation':     '&#x1F4A7;',
    'Roads & Transport':      '&#x1F6E3;&#xFE0F;',
    'Electricity':            '&#x26A1;',
    'Healthcare':             '&#x1F3E5;',
    'Education':              '&#x1F393;',
    'Housing':                '&#x1F3E0;',
    'Agriculture':            '&#x1F33E;',
    'Public Safety':          '&#x1F6A8;',
    'Environment':            '&#x1F333;',
    'Digital Infrastructure': '&#x1F4F6;',
    'Welfare Schemes':        '&#x1F91D;',
  };
  return icons[category] || '&#x1F4CB;';
}
