// ── PASSAGES (fallback) ───────────────────────────────────────────────────────

const PASSAGES = {
  easy: [
    "The cat sat on the mat. The dog ran fast. The sun is big and bright. I like to play outside. My friend is very kind. We ate some good food today.",
    "Cats are fun pets. Dogs love to run and play. Fish live in the sea. Birds can fly high up in the sky. Cows live on the farm. Horses are big and strong.",
    "I go to school each day. We read books and write words. Math is fun to learn. I eat lunch with my friends. We play games after school is done. Home is a nice place to be.",
    "The sky is blue and wide. Clouds are soft and white. The rain falls down fast. Snow is cold and fun. Wind blows the leaves around. The sun makes things warm and bright.",
    "We went to the park today. I played on the swings. My dad pushed me high. We ate ice cream after that. It was cold and sweet. A great day for us all.",
  ],
  medium: [
    "The quick brown fox jumps over the lazy dog. Typing tests measure how fast and accurately you can type. Regular practice can significantly improve your typing speed and accuracy. Challenge yourself to beat your previous records and become a typing master.",
    "Technology has transformed the way we communicate and work. Smartphones keep us connected to information and people around the world at all times. Learning to type efficiently is an essential skill in today's digital workplace and everyday life.",
    "Mountains are some of the most breathtaking natural formations on Earth. They are home to diverse ecosystems and unique wildlife adapted to harsh conditions. Climbers from around the world attempt to reach their summits each year for adventure.",
    "Reading books regularly improves vocabulary and critical thinking skills. Fiction allows readers to explore different perspectives and worlds beyond their own experience. Non-fiction teaches real knowledge and expands understanding of complex topics we encounter.",
    "Cooking is both a science and an art form that brings people together. Understanding flavors and techniques allows you to create delicious meals from simple ingredients. Experimenting with recipes helps develop confidence and creativity in the kitchen every day.",
  ],
  hard: [
    "Photosynthesis is a biological process by which plants, algae, and certain bacteria convert light energy—primarily from the sun—into chemical energy stored as glucose. This complex biochemical reaction requires chlorophyll pigments, carbon dioxide, and water to produce oxygen as a byproduct.",
    "Quantum mechanics fundamentally challenges classical notions of determinism and locality. The Heisenberg uncertainty principle posits that the simultaneous precise measurement of conjugate variables—such as position and momentum—is inherently impossible at subatomic scales regardless of instrumentation quality.",
    "The Byzantine Empire, the eastern continuation of the Roman Empire, persisted for nearly a thousand years after the fall of Rome in 476 CE. Constantinople served as its magnificent capital, blending Greco-Roman traditions with Christian theology and Eastern Mediterranean cultural influences throughout its remarkable history.",
    "Cryptocurrency relies on distributed ledger technology—blockchain—wherein cryptographic hashing algorithms ensure immutability of transaction records across decentralized nodes. Proof-of-work consensus mechanisms require computational effort to validate blocks, while proof-of-stake alternatives use economic collateral to achieve Byzantine fault tolerance efficiently.",
    "Neuroplasticity refers to the brain's extraordinary ability to reorganize itself by forming new synaptic connections throughout life. This phenomenon underlies learning, memory consolidation, and recovery from neurological injuries. Hebbian theory succinctly captures this mechanism: neurons that fire together, wire together, strengthening associative pathways.",
  ],
};

// ── STATE ─────────────────────────────────────────────────────────────────────
let currentText       = '';
let startTime         = null;
let timerInterval     = null;
let countdownInterval = null;
let timeLeft          = 60;
let testActive        = false;
let testDone          = false;
let currentDifficulty = 'medium';
let currentTimeMode   = 60;
let weakKeys          = {};   // { char: errorCount }
let aiGenerating      = false;

// ── INIT ──────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  currentDifficulty = document.getElementById('difficulty-select')?.value || 'medium';
  currentTimeMode   = parseInt(document.getElementById('time-select')?.value || '60');
  loadNewPassage();

  document.getElementById('difficulty-select')?.addEventListener('change', e => {
    currentDifficulty = e.target.value;
    resetTest();
  });

  document.getElementById('time-select')?.addEventListener('change', e => {
    currentTimeMode = parseInt(e.target.value);
    resetTest();
  });

  document.getElementById('new-text-btn')?.addEventListener('click', () => {
    resetTest();
  });

  document.getElementById('ai-generate-btn')?.addEventListener('click', () => {
    generateAIPassage();
  });
});

// ── AI PASSAGE GENERATOR ─────────────────────────────────────────────────────
async function generateAIPassage() {
  if (aiGenerating) return;
  aiGenerating = true;

  const btn = document.getElementById('ai-generate-btn');
  const origText = btn ? btn.innerHTML : '';
  if (btn) {
    btn.innerHTML = '⏳ Generating...';
    btn.disabled = true;
  }

  const topic = document.getElementById('ai-topic')?.value?.trim() || '';
  const diffLabel = currentDifficulty;
  const prompt = topic
    ? `Write a single typing test passage about "${topic}" for ${diffLabel} difficulty. 
       Easy: simple words, short sentences (~150 chars). 
       Medium: varied vocabulary, natural prose (~250 chars). 
       Hard: complex vocabulary, technical terms (~350 chars).
       Return ONLY the passage text, no quotes, no explanation, no title.`
    : `Write a single typing test passage for ${diffLabel} difficulty on any interesting topic.
       Easy: simple words, short sentences (~150 chars).
       Medium: varied vocabulary, natural prose (~250 chars).
       Hard: complex vocabulary, technical terms (~350 chars).
       Return ONLY the passage text, no quotes, no explanation, no title.`;

  try {
    const response = await fetch("/generate_passage", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic: topic, difficulty: diffLabel })
    });
    const data = await response.json();
    const text = data.passage?.trim();
    if (text) {
      currentText = text;
      renderTextDisplay(text, -1);
      resetTestKeepText();
      showToast('✨ AI passage generated!');
    } else {
      showToast('AI generation failed: ' + (data.error || 'unknown error'));
      loadLocalPassage();
    }
  } catch (e) {
    showToast('Request failed, using local passage.');
    loadLocalPassage();
  }

  if (btn) {
    btn.innerHTML = origText;
    btn.disabled = false;
  }
  aiGenerating = false;
}

// ── TOAST ─────────────────────────────────────────────────────────────────────
function showToast(msg) {
  let t = document.getElementById('toast');
  if (!t) {
    t = document.createElement('div');
    t.id = 'toast';
    t.style.cssText = `
      position:fixed;bottom:28px;right:28px;z-index:9999;
      background:var(--bg-card);border:1px solid var(--border);
      color:var(--text-primary);padding:12px 20px;border-radius:12px;
      font-size:0.9rem;font-weight:600;box-shadow:var(--shadow-md);
      transition:opacity 0.4s;pointer-events:none;
    `;
    document.body.appendChild(t);
  }
  t.textContent = msg;
  t.style.opacity = '1';
  clearTimeout(t._timer);
  t._timer = setTimeout(() => { t.style.opacity = '0'; }, 2500);
}

// ── PASSAGE LOADER ────────────────────────────────────────────────────────────
function loadNewPassage() {
  loadLocalPassage();
}

function loadLocalPassage() {
  const pool = PASSAGES[currentDifficulty];
  const pick = pool[Math.floor(Math.random() * pool.length)];
  currentText = pick;
  renderTextDisplay(pick, -1);
}

function renderTextDisplay(text, typedLen) {
  const container = document.getElementById('text-display');
  if (!container) return;

  let html = '';
  for (let i = 0; i < text.length; i++) {
    // Use actual space so browser wraps naturally; escape < > for safety
    const raw = text[i];
    const ch  = raw === '<' ? '&lt;' : raw === '>' ? '&gt;' : raw === '&' ? '&amp;' : raw;
    if (i < typedLen) {
      const inp = document.getElementById('input')?.value || '';
      const cls = inp[i] === text[i] ? 'char-correct' : 'char-wrong';
      html += `<span class="${cls}">${ch}</span>`;
    } else if (i === typedLen) {
      html += `<span class="char-current">${ch}</span>`;
    } else {
      html += `<span class="char-pending">${ch}</span>`;
    }
  }
  container.innerHTML = html;
}

// ── TYPING HANDLER ────────────────────────────────────────────────────────────
function checkTyping() {
  if (testDone) return;

  const inputEl = document.getElementById('input');
  const inp = inputEl.value;

  if (!testActive && inp.length > 0) startTest();

  renderTextDisplay(currentText, inp.length);

  // Track weak keys (wrong characters typed)
  const lastIdx = inp.length - 1;
  if (lastIdx >= 0 && inp[lastIdx] !== currentText[lastIdx]) {
    const wrongChar = currentText[lastIdx];
    if (wrongChar && wrongChar.trim()) {
      weakKeys[wrongChar] = (weakKeys[wrongChar] || 0) + 1;
    }
  }

  const elapsed = startTime ? (Date.now() - startTime) / 1000 : 0;
  let wpm = 0, accuracy = 0;

  if (elapsed >= 1 && inp.length > 0) {
    const wordCount = inp.trim().split(/\s+/).length;
    wpm = Math.round((wordCount / elapsed) * 60);
    let correct = 0;
    for (let i = 0; i < inp.length; i++) {
      if (inp[i] === currentText[i]) correct++;
    }
    accuracy = Math.max(0, Math.min(100, Math.round((correct / inp.length) * 100)));
  }

  updateStatDisplay(wpm, accuracy, elapsed);

  document.getElementById('wpm').value = wpm;
  document.getElementById('accuracy').value = accuracy;
  document.getElementById('difficulty-input').value = currentDifficulty;
  document.getElementById('time-mode-input').value = currentTimeMode;
  document.getElementById('weak-keys-input').value = JSON.stringify(weakKeys);

  const btn = document.getElementById('submit-btn');
  if (btn) btn.disabled = inp.length === 0;

  if (inp.length >= currentText.length) finishTest(wpm, accuracy);
}

// ── START / STOP ──────────────────────────────────────────────────────────────
function startTest() {
  testActive = true;
  startTime  = Date.now();

  timerInterval = setInterval(() => {
    if (!startTime) return;
    const s = Math.floor((Date.now() - startTime) / 1000);
    if (currentTimeMode === 0)
      document.getElementById('time-display').textContent = s + 's';
  }, 100);

  if (currentTimeMode > 0) {
    timeLeft = currentTimeMode;
    document.getElementById('time-display').textContent = timeLeft + 's';

    countdownInterval = setInterval(() => {
      timeLeft--;
      document.getElementById('time-display').textContent = timeLeft + 's';
      if (timeLeft <= 5) document.getElementById('time-display').classList.add('warn');
      if (timeLeft <= 0) {
        clearInterval(countdownInterval);
        const inp = document.getElementById('input').value;
        const wordCount = inp.trim().split(/\s+/).length;
        const wpm = Math.round((wordCount / currentTimeMode) * 60);
        let correct = 0;
        for (let i = 0; i < inp.length; i++) {
          if (inp[i] === currentText[i]) correct++;
        }
        const accuracy = inp.length > 0
          ? Math.max(0, Math.min(100, Math.round((correct / inp.length) * 100))) : 0;
        finishTest(wpm, accuracy, true);
      }
    }, 1000);
  }
}

function finishTest(wpm, accuracy, timeUp = false) {
  testDone   = true;
  testActive = false;
  clearInterval(timerInterval);
  clearInterval(countdownInterval);

  document.getElementById('wpm').value = wpm;
  document.getElementById('accuracy').value = accuracy;
  document.getElementById('weak-keys-input').value = JSON.stringify(weakKeys);

  const msg = timeUp
    ? `⏰ Time's up! WPM: ${wpm} | Accuracy: ${accuracy}%`
    : `✅ Test Complete! WPM: ${wpm} | Accuracy: ${accuracy}%`;

  const resultEl = document.getElementById('result');
  resultEl.innerHTML = `<strong>${msg}</strong>`;
  resultEl.classList.add('show');

  const btn = document.getElementById('submit-btn');
  if (btn) btn.disabled = false;

  document.getElementById('input').disabled = true;
}

// ── RESET ─────────────────────────────────────────────────────────────────────
function resetTest() {
  clearInterval(timerInterval);
  clearInterval(countdownInterval);
  startTime  = null;
  testActive = false;
  testDone   = false;
  timeLeft   = currentTimeMode;
  weakKeys   = {};

  const inputEl = document.getElementById('input');
  if (inputEl) { inputEl.value = ''; inputEl.disabled = false; }

  document.getElementById('result')?.classList.remove('show');
  document.getElementById('wpm-display').textContent      = '0';
  document.getElementById('accuracy-display').textContent = '—';
  document.getElementById('time-display').textContent     =
    currentTimeMode > 0 ? currentTimeMode + 's' : '0s';
  document.getElementById('time-display').classList.remove('warn');

  const btn = document.getElementById('submit-btn');
  if (btn) btn.disabled = true;

  // Auto-load fresh passage on each reset
  loadLocalPassage();
  inputEl?.focus();
}

function resetTestKeepText() {
  clearInterval(timerInterval);
  clearInterval(countdownInterval);
  startTime  = null;
  testActive = false;
  testDone   = false;
  timeLeft   = currentTimeMode;
  weakKeys   = {};

  const inputEl = document.getElementById('input');
  if (inputEl) { inputEl.value = ''; inputEl.disabled = false; }

  document.getElementById('result')?.classList.remove('show');
  document.getElementById('wpm-display').textContent      = '0';
  document.getElementById('accuracy-display').textContent = '—';
  document.getElementById('time-display').textContent     =
    currentTimeMode > 0 ? currentTimeMode + 's' : '0s';
  document.getElementById('time-display').classList.remove('warn');

  const btn = document.getElementById('submit-btn');
  if (btn) btn.disabled = true;
  inputEl?.focus();
}

// ── STAT DISPLAY ──────────────────────────────────────────────────────────────
function updateStatDisplay(wpm, accuracy, elapsed) {
  const wpmEl = document.getElementById('wpm-display');
  const accEl = document.getElementById('accuracy-display');

  wpmEl.textContent = wpm;
  wpmEl.className   = 'live-stat-value' + (wpm >= 60 ? ' good' : wpm > 0 ? ' active' : '');

  if (elapsed >= 1) {
    accEl.textContent = accuracy + '%';
    accEl.className   = 'live-stat-value' +
      (accuracy >= 95 ? ' good' : accuracy >= 80 ? ' active' : ' warn');
  } else {
    accEl.textContent = '—';
    accEl.className   = 'live-stat-value';
  }
}

// ── THEME ─────────────────────────────────────────────────────────────────────
function toggleTheme() {
  const html   = document.documentElement;
  const isDark = html.dataset.theme === 'dark';
  html.dataset.theme = isDark ? 'light' : 'dark';
  document.querySelector('.theme-toggle').textContent = isDark ? '☀️' : '🌙';
  localStorage.setItem('theme', html.dataset.theme);
}

(function applyTheme() {
  const saved = localStorage.getItem('theme');
  if (saved) {
    document.documentElement.dataset.theme = saved;
    const btn = document.querySelector('.theme-toggle');
    if (btn) btn.textContent = saved === 'dark' ? '☀️' : '🌙';
  }
})();