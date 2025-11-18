const apiBase = ''
const $ = (id) => document.getElementById(id)

const subjectEl = $('subject')
const confEl = $('confidence')
const confValEl = $('confidenceValue')
const noteTextEl = $('noteText')
const noteFileEl = $('noteFile')
const importBtn = $('importBtn')
const noteIdEl = $('noteId')
const importMsgEl = $('importMsg')
const taxonomyTextEl = $('taxonomyText')
const taxonomyMsgEl = $('taxonomyMsg')
const loadTaxonomyBtn = $('loadTaxonomy')
const saveTaxonomyBtn = $('saveTaxonomy')
const useNoteIdEl = $('useNoteId')
const organizeBtn = $('organizeBtn')
const organizeMsgEl = $('organizeMsg')
const resultArea = $('resultArea')
const docTitleEl = $('docTitle')
const exportResultBtn = $('exportResult')
const exportNoteIdBtn = $('exportNoteId')
const exportMsgEl = $('exportMsg')
const okMsgEl = $('okMsg')

let currentNoteId = ''
let currentResult = null

confEl.addEventListener('input', () => {
  confValEl.textContent = confEl.value
})

async function fetchJson(path, opts) {
  const res = await fetch(apiBase + path, opts)
  const text = await res.text()
  try {
    const data = JSON.parse(text)
    if (!res.ok) throw new Error(data.detail || text)
    return data
  } catch (e) {
    if (!res.ok) throw new Error(text)
    throw e
  }
}

async function fetchBlob(path, body) {
  const res = await fetch(apiBase + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body })
  if (!res.ok) {
    const t = await res.text()
    throw new Error(t || '导出失败')
  }
  return await res.blob()
}

function renderTaxonomy(tax) {
  taxonomyTextEl.value = JSON.stringify(tax, null, 2)
  taxonomyMsgEl.textContent = ''
}

function safeText(v) { return (v === undefined || v === null) ? '' : String(v) }

function renderResult(r) {
  resultArea.innerHTML = ''
  const cats = r.categories || []
  cats.forEach(cat => {
    const card = document.createElement('div')
    card.className = 'card'
    const h = document.createElement('h3')
    const title = document.createElement('span')
    title.textContent = safeText(cat.name || '分类')
    const pill = document.createElement('span')
    pill.className = 'pill' + (cat.highlight ? ' red' : '')
    pill.textContent = cat.highlight ? '高亮' : '普通'
    const fold = document.createElement('span')
    fold.textContent = '展开/折叠'
    fold.className = 'pill fold'
    h.appendChild(title)
    h.appendChild(pill)
    h.appendChild(fold)
    const content = document.createElement('div')
    content.className = 'cols'
    ;(cat.items || []).forEach(it => {
      const div = document.createElement('div')
      div.className = 'item'
      const isKey = !!it.is_key || !!cat.highlight
      function addLine(t) {
        const p = document.createElement('div')
        p.textContent = t
        if (isKey) p.className = 'key'
        div.appendChild(p)
      }
      if (it.title) {
        addLine(it.title)
        ;(it.bullets || []).forEach(b => addLine(b))
      } else if (it.problem) {
        addLine(it.problem)
        ;(it.steps || []).forEach(s => addLine(s))
        if (it.result) addLine(it.result)
      } else if (it.expression) {
        addLine(it.expression)
        if (it.conditions) addLine(it.conditions)
      } else if (it.technique) {
        addLine(it.technique)
        ;(it.steps || []).forEach(s => addLine(s))
      } else if (it.point) {
        addLine(it.point)
        if (it.reason) addLine(it.reason)
      } else if (it.concept_a && it.concept_b) {
        addLine(it.concept_a + ' vs ' + it.concept_b)
        if (it.diff) addLine(it.diff)
      } else if (it.term) {
        addLine(it.term)
        if (it.definition) addLine(it.definition)
      } else {
        Object.values(it).forEach(v => addLine(safeText(v)))
      }
      content.appendChild(div)
    })
    fold.addEventListener('click', () => {
      content.classList.toggle('hidden')
    })
    card.appendChild(h)
    card.appendChild(content)
    resultArea.appendChild(card)
  })
  currentResult = r
}

loadTaxonomyBtn.addEventListener('click', async () => {
  try {
    const tax = await fetchJson('/taxonomy', { method: 'GET' })
    renderTaxonomy(tax)
  } catch (e) {
    taxonomyMsgEl.textContent = e.message
  }
})

saveTaxonomyBtn.addEventListener('click', async () => {
  try {
    const tax = JSON.parse(taxonomyTextEl.value)
    const saved = await fetchJson('/taxonomy', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(tax) })
    renderTaxonomy(saved)
    okMsgEl.textContent = '分类已保存'
    setTimeout(() => okMsgEl.textContent = '', 1500)
  } catch (e) {
    taxonomyMsgEl.textContent = '分类保存失败：' + e.message
  }
})

importBtn.addEventListener('click', async () => {
  importMsgEl.textContent = ''
  const f = noteFileEl.files && noteFileEl.files[0]
  if (f) {
    const fd = new FormData()
    fd.append('file', f)
    try {
      const data = await fetchJson('/import', { method: 'POST', body: fd })
      currentNoteId = data.note_id
      noteIdEl.textContent = currentNoteId
      useNoteIdEl.value = currentNoteId
    } catch (e) {
      importMsgEl.textContent = e.message
    }
    return
  }
  const text = noteTextEl.value.trim()
  if (!text) { importMsgEl.textContent = '请输入文本或上传文件'; return }
  const params = new URLSearchParams()
  params.append('text', text)
  try {
    const data = await fetchJson('/import', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: params.toString() })
    currentNoteId = data.note_id
    noteIdEl.textContent = currentNoteId
    useNoteIdEl.value = currentNoteId
  } catch (e) {
    importMsgEl.textContent = e.message
  }
})

organizeBtn.addEventListener('click', async () => {
  organizeMsgEl.textContent = ''
  const useId = useNoteIdEl.value.trim()
  const text = noteTextEl.value.trim()
  let payload = { subject: subjectEl.value, confidence_threshold: parseFloat(confEl.value) }
  try {
    if (useId) payload.note_id = useId
    else if (text) payload.text = text
    else throw new Error('请填写 note_id 或粘贴文本')
    const taxText = taxonomyTextEl.value.trim()
    if (taxText) {
      try { payload.taxonomy = JSON.parse(taxText) } catch {}
    }
    const res = await fetchJson('/organize', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
    renderResult(res)
  } catch (e) {
    organizeMsgEl.textContent = e.message
  }
})

exportResultBtn.addEventListener('click', async () => {
  exportMsgEl.textContent = ''
  if (!currentResult) { exportMsgEl.textContent = '无结果可导出'; return }
  const body = JSON.stringify({ result: currentResult, title: docTitleEl.value || 'organized', columns: 1 })
  try {
    const blob = await fetchBlob('/export', body)
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = (docTitleEl.value || 'organized') + '.docx'
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
    okMsgEl.textContent = '已下载'
    setTimeout(() => okMsgEl.textContent = '', 1500)
  } catch (e) {
    exportMsgEl.textContent = e.message
  }
})

exportNoteIdBtn.addEventListener('click', async () => {
  exportMsgEl.textContent = ''
  const useId = useNoteIdEl.value.trim()
  if (!useId) { exportMsgEl.textContent = '请填写 note_id'; return }
  const body = JSON.stringify({ note_id: useId, title: docTitleEl.value || 'organized', columns: 1 })
  try {
    const blob = await fetchBlob('/export', body)
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = (docTitleEl.value || 'organized') + '.docx'
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
    okMsgEl.textContent = '已下载'
    setTimeout(() => okMsgEl.textContent = '', 1500)
  } catch (e) {
    exportMsgEl.textContent = e.message
  }
})

;(async function init() {
  try {
    const tax = await fetchJson('/taxonomy', { method: 'GET' })
    renderTaxonomy(tax)
  } catch {}
})()
