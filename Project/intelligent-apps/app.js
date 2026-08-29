const modeData = {
  chatbots: { title: 'Give your bot a voice', copy: 'Ask a question and see how memory, persona, and grounding shape the answer.', type: 'CHATBOT', confidence: '95%', prompt: 'Explain photosynthesis like I am twelve.', response: 'Photosynthesis is how plants make their own food: they use sunlight, water, and carbon dioxide to create sugar, then release oxygen for us to breathe.' },
  recommenders: { title: 'Give your app a taste', copy: 'Describe a preference in plain language. The app will rank options and explain its picks.', type: 'RECOMMENDER', confidence: '92%', prompt: 'I need a short, funny book for a long flight.', response: 'A light, funny read for a long flight? Try The Hitchhiker\'s Guide to the Galaxy for its quick chapters and wonderfully absurd humor.' },
  dashboards: { title: 'Ask your data a question', copy: 'Turn a plain-English question into an insight a decision-maker can act on.', type: 'DASHBOARD', confidence: '89%', prompt: 'Show me the key trend in this week\'s sales.', response: 'Sales are up 8% this week, led by footwear at +15%. Electronics dipped 5%; a weekend promotion could help recover demand.' },
  automation: { title: 'Set a workflow in motion', copy: 'Describe the event and the desired outcome. We will sketch the steps in between.', type: 'AUTOMATION', confidence: '94%', prompt: 'A customer says their order is late.', response: 'Classify as support → check the order status → draft a clear update → request approval → send and log the reply.' }
};
const title = document.getElementById('labTitle');
const copy = document.getElementById('labCopy');
const input = document.getElementById('promptInput');
const response = document.getElementById('responseText');
const responseType = document.getElementById('responseType');
const confidence = document.getElementById('confidence');
const updateLab = mode => { const data = modeData[mode]; if (!data) return; title.textContent = data.title; copy.textContent = data.copy; input.value = data.prompt; responseType.textContent = data.type; confidence.textContent = data.confidence; response.innerHTML = data.response.replace(/(The Hitchhiker's Guide to the Galaxy|support|8%|footwear|electronics)/gi, '<strong>$1</strong>'); };
document.querySelectorAll('[data-mode]').forEach(button => button.addEventListener('click', () => updateLab(button.dataset.mode)));
document.querySelectorAll('[data-prompt]').forEach(button => button.addEventListener('click', () => { input.value = button.dataset.prompt; input.focus(); }));
document.getElementById('runPrompt').addEventListener('click', () => { const value = input.value.trim(); if (!value) { input.focus(); return; } response.innerHTML = '<strong>Thinking through the request...</strong>'; setTimeout(() => { const mode = value.toLowerCase().includes('sales') ? 'dashboards' : value.toLowerCase().includes('customer') || value.toLowerCase().includes('order') ? 'automation' : value.toLowerCase().includes('explain') ? 'chatbots' : 'recommenders'; updateLab(mode); }, 450); });
document.getElementById('copyResponse').addEventListener('click', async event => { await navigator.clipboard?.writeText(response.innerText); event.currentTarget.textContent = '✓'; setTimeout(() => { event.currentTarget.textContent = '▣'; }, 1200); });
document.querySelectorAll('.nav-item[data-view]').forEach(item => item.addEventListener('click', () => { document.querySelectorAll('.nav-item').forEach(nav => nav.classList.remove('active')); item.classList.add('active'); const mode = item.dataset.view; if (modeData[mode]) updateLab(mode); if (window.innerWidth < 700) document.querySelector('.sidebar').classList.remove('open'); }));
document.querySelector('.mobile-menu').addEventListener('click', () => document.querySelector('.sidebar').classList.toggle('open'));
document.getElementById('resetView').addEventListener('click', () => { updateLab('recommenders'); window.scrollTo({ top: 0, behavior: 'smooth' }); });
