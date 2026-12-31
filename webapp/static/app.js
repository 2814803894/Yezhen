const byId = id => document.getElementById(id);
const form = byId('ask-form');
const prompts = Array.from(document.querySelectorAll('[data-question]'));
const percent = new Intl.NumberFormat('zh-CN', { style: 'percent', maximumFractionDigits: 1 });
const maxFileSize = 10 * 1024 * 1024;
let imageFile;
let previewUrl;
let selectionVersion = 0;
let requestVersion = 0;
let diagnosisId;
let catalog;

function node(tag, content, className) {
  const element = document.createElement(tag);
  if (content) element.textContent = content;
  if (className) element.className = className;
  return element;
}

function sourceList(sources) {
  const list = node('ul', '', 'sources');
  for (const source of sources) {
    const row = node('li');
    const link = node('a', source.title);
    link.href = source.url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    row.append(link);
    list.append(row);
  }
  return list;
}

function knowledgeFields(entry) {
  const content = node('div');
  const fields = node('dl', '', 'knowledge-fields');
  for (const [title, value] of [
    ['典型表现', entry.symptoms],
    ['常见成因与条件', entry.cause + entry.conditions],
    ['下一步观察', entry.next_step],
  ]) {
    fields.append(node('dt', title), node('dd', value));
  }
  content.append(fields, sourceList(entry.sources));
  return content;
}

async function request(url, options) {
  const response = await fetch(url, options);
  if (response.ok) return response.json();
  const payload = await response.json().catch(() => ({}));
  const message = typeof payload.detail === 'string' ? payload.detail : '请求未完成，请稍后重试。';
  throw new Error(message);
}

function showUploadError(message) {
  byId('upload-error').textContent = message;
  byId('upload-error').hidden = !message;
}

function setResultStatus(label, status = '') {
  byId('result-status').textContent = label;
  byId('result-status').dataset.status = status;
}

function resetResult(message) {
  diagnosisId = undefined;
  byId('result').hidden = true;
  byId('result-empty').hidden = false;
  byId('result-empty').textContent = message;
  byId('result-knowledge').replaceChildren();
  byId('chat-log').replaceChildren();
  byId('question').value = '';
  document.querySelector('.alternatives').open = false;
  setAsking(false);
}

function chooseFile(file) {
  if (!file) return false;
  selectionVersion++;
  if (file.size === 0 || file.size > maxFileSize) {
    showUploadError('请选择一张 10 MB 以内的有效图片。');
    return false;
  }
  if (file.type && !['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    showUploadError('请选择 JPG、PNG 或 WebP 图片。');
    return false;
  }
  requestVersion++;
  imageFile = file;
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = URL.createObjectURL(file);
  byId('preview').src = previewUrl;
  byId('filename').textContent = file.name;
  byId('preview-frame').hidden = false;
  byId('dropzone').hidden = true;
  byId('predict').disabled = false;
  byId('predict').firstChild.textContent = '开始识别 ';
  document.querySelector('.result-panel').setAttribute('aria-busy', 'false');
  resetResult('照片已就绪。点击「开始识别」查看结果。');
  setResultStatus('等待识别');
  showUploadError('');
  return true;
}

function showPrediction(result) {
  diagnosisId = result.diagnosis_id;
  const item = result.prediction;
  const uncertain = result.status === 'uncertain';
  byId('result-empty').hidden = true;
  byId('result').hidden = false;
  byId('result-crop').textContent = uncertain ? '' : item.crop;
  byId('result-name').textContent = uncertain ? '暂无法判断' : item.healthy ? '更接近健康叶片' : `疑似${item.name}`;
  byId('score-block').hidden = uncertain;
  byId('result-score').textContent = item.score >= 0.9995 ? '≥99.9%' : percent.format(item.score);
  byId('result-message').textContent = result.message;
  byId('candidate-list').replaceChildren(...result.top_predictions.map(candidate => node(
    'li', `${candidate.healthy ? candidate.crop + candidate.name : candidate.name} · ${percent.format(candidate.score)}`
  )));
  setResultStatus(uncertain ? '建议补拍' : '识别完成', result.status);
}

async function identify() {
  if (!imageFile || byId('predict').disabled) return;
  const version = ++requestVersion;
  resetResult('正在使用训练好的模型识别叶片…');
  setResultStatus('识别中');
  showUploadError('');
  byId('predict').disabled = true;
  byId('predict').firstChild.textContent = '正在识别 ';
  document.querySelector('.result-panel').setAttribute('aria-busy', 'true');
  const body = new FormData();
  body.append('image', imageFile);
  try {
    const result = await request('/api/v1/predict', { method: 'POST', body });
    if (version !== requestVersion) return;
    showPrediction(result);
    if (result.status !== 'uncertain') {
      try {
        const entry = await request(`/api/v1/knowledge/${result.knowledge_class_id}`);
        if (version === requestVersion) byId('result-knowledge').replaceChildren(knowledgeFields(entry), action('查看图鉴与真实样本 →', () => route('entry/'+entry.class_id)));
      } catch (error) {
        if (version === requestVersion) byId('result-knowledge').replaceChildren(node('p', error.message, 'error'));
      }
    }
  } catch (error) {
    if (version !== requestVersion) return;
    resetResult('本次未能完成识别。可以更换图片或重试。');
    setResultStatus('识别失败');
    showUploadError(error.message);
  } finally {
    if (version === requestVersion) {
      byId('predict').disabled = false;
      byId('predict').firstChild.textContent = '开始识别 ';
      document.querySelector('.result-panel').setAttribute('aria-busy', 'false');
    }
  }
}

function setAsking(busy) {
  byId('send').disabled = busy;
  byId('send').textContent = busy ? '回答中' : '发送';
  for (const prompt of prompts) prompt.disabled = busy;
}

async function ask(question) {
  const current = diagnosisId;
  if (!current || !question || byId('send').disabled) return;
  const log = byId('chat-log');
  log.append(node('p', question, 'chat-entry user'));
  log.scrollTop = log.scrollHeight;
  setAsking(true);
  try {
    const answer = await request('/api/v1/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ diagnosis_id: current, question }),
    });
    if (diagnosisId !== current) return;
    const response = node('div', '', 'chat-entry');
    response.append(node('p', answer.answer));
    response.title = answer.mode === 'ai' ? 'AI · ' + answer.model : '本地知识库';
    log.append(response);
  } catch (error) {
    if (diagnosisId === current) log.append(node('p', error.message, 'chat-entry error'));
  } finally {
    if (diagnosisId === current) {
      setAsking(false);
      log.scrollTop = log.scrollHeight;
    }
  }
}

byId('dropzone').addEventListener('click', () => byId('file').click());
byId('replace-image').addEventListener('click', () => byId('file').click());
byId('file').addEventListener('change', event => {
  chooseFile(event.target.files[0]);
  event.target.value = '';
});
byId('dropzone').addEventListener('dragover', event => {
  event.preventDefault();
  byId('dropzone').classList.add('dragging');
});
byId('dropzone').addEventListener('dragleave', () => byId('dropzone').classList.remove('dragging'));
byId('dropzone').addEventListener('drop', event => {
  event.preventDefault();
  byId('dropzone').classList.remove('dragging');
  chooseFile(event.dataTransfer.files[0]);
});
byId('sample-button').addEventListener('click', async () => {
  const version = ++selectionVersion;
  byId('sample-button').disabled = true;
  try {
    const response = await fetch('/sample.jpg');
    if (!response.ok) throw new Error('样图暂时无法加载，请上传自己的叶片照片。');
    const blob = await response.blob();
    if (version !== selectionVersion) return;
    if (chooseFile(new File([blob], '苹果黑星病 · PlantVillage 样图.jpg', { type: 'image/jpeg' }))) {
      await identify();
    }
  } catch (error) {
    if (version === selectionVersion) showUploadError(error.message);
  } finally {
    byId('sample-button').disabled = false;
  }
});
byId('predict').addEventListener('click', identify);
for (const prompt of prompts) prompt.addEventListener('click', () => ask(prompt.dataset.question));
form.addEventListener('submit', event => {
  event.preventDefault();
  const question = byId('question').value.trim();
  if (!question || byId('send').disabled) return;
  byId('question').value = '';
  ask(question);
});
