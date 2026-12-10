import { useEffect, useRef, useState } from 'react'
import './App.css'

function UploadTile({ title, subtitle, accept, file, onFile, inputRef, kind }) {
  return (
    <div className="upload-tile">
      <input ref={inputRef} type="file" accept={accept} hidden onChange={(event) => onFile(event.target.files?.[0] ?? null)} />
      {file ? (
        <div className="file-preview">
          <img src={file.preview} alt={title + ' preview'} />
          <div className="file-meta"><strong>{file.name}</strong><span>{Math.max(1, Math.round(file.size / 1024))} KB</span></div>
          <button className="text-button" type="button" onClick={() => onFile(null)}>Remove</button>
        </div>
      ) : (
        <button className="drop-target" type="button" onClick={() => inputRef.current?.click()}>
          <span className="upload-icon">{kind === 'person' ? '＋' : '◇'}</span>
          <strong>{title}</strong><span>{subtitle}</span><em>Choose image</em>
        </button>
      )}
    </div>
  )
}

function App() {
  const [person, setPerson] = useState(null)
  const [garment, setGarment] = useState(null)
  const [productUrl, setProductUrl] = useState('')
  const [sourceMode, setSourceMode] = useState('upload')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [category, setCategory] = useState('tops')
  const [garmentPhotoType, setGarmentPhotoType] = useState('flat-lay')
  const [resultUrl, setResultUrl] = useState('')
  const personInput = useRef(null)
  const garmentInput = useRef(null)

  useEffect(() => () => {
    if (person?.preview) URL.revokeObjectURL(person.preview)
  }, [person])

  useEffect(() => () => {
    if (garment?.preview) URL.revokeObjectURL(garment.preview)
  }, [garment])

  useEffect(() => () => {
    if (resultUrl) URL.revokeObjectURL(resultUrl)
  }, [resultUrl])

  function setImage(setter, file) {
    if (file && !['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setNotice('Choose a JPG, PNG, or WEBP image.')
      return
    }
    if (file && file.size > 12 * 1024 * 1024) {
      setNotice('Each image must be 12 MB or smaller.')
      return
    }
    setter(file ? { file, name: file.name, size: file.size, preview: URL.createObjectURL(file), type: file.type } : null)
    setResultUrl((current) => { if (current) URL.revokeObjectURL(current); return '' })
    setNotice('')
  }

  async function handleGenerate() {
    if (!person) return setNotice('Upload a clear, full-body photo first.')
    if (sourceMode === 'url') return setNotice('Product-link importing is not connected yet. Switch to Upload image and add a garment photo.')
    if (!garment) return setNotice('Upload a clothing screenshot or product image.')
    const apiBase = (import.meta.env.VITE_TRYON_API_URL || 'http://localhost:8000').replace(/\\/$/, '')
    const body = new FormData()
    body.append('person_image', person.file)
    body.append('garment_image', garment.file)
    body.append('category', category)
    body.append('garment_photo_type', garmentPhotoType)
    setBusy(true)
    setNotice('Generating your try-on. The first request may take longer while the model loads.')
    try {
      const response = await fetch(`${apiBase}/api/try-on`, { method: 'POST', body })
      if (!response.ok) {
        let detail = `Try-on service returned ${response.status}.`
        try { const payload = await response.json(); if (payload.detail) detail = payload.detail } catch { /* response may not be JSON */ }
        throw new Error(detail)
      }
      const blob = await response.blob()
      if (!blob.type.startsWith('image/')) throw new Error('The try-on service returned an unexpected response.')
      const nextUrl = URL.createObjectURL(blob)
      setResultUrl((current) => { if (current) URL.revokeObjectURL(current); return nextUrl })
      setNotice('Your try-on preview is ready. It is a visual approximation, not a physical-fit guarantee.')
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Could not reach the try-on service. Check that the GPU backend is running.')
    } finally {
      setBusy(false)
    }
  }

  const canTry = Boolean(person && (sourceMode === 'upload' ? garment : productUrl.trim()))

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="#"><span className="brand-mark">d</span><span>dresssense<span className="brand-ai"> AI</span></span></a>
        <nav><a className="nav-active" href="#studio">Virtual try-on</a><a href="#how">How it works</a></nav>
        <span className="beta-pill">BETA STUDIO</span>
      </header>

      <section className="intro" id="studio">
        <div className="eyebrow"><span></span> YOUR PERSONAL VIRTUAL FITTING ROOM</div>
        <h1>Try the look.<br /><span>Before you buy.</span></h1>
        <p>Bring any outfit you find online. Add your photo and let AI show you a preview of how it could look on you.</p>
      </section>

      <section className="workspace">
        <div className="workspace-head"><div><span className="section-kicker">THE TRY-ON STUDIO</span><h2>Build your look</h2></div><span className="step-label">01 <i>—</i> 02 <i>—</i> 03</span></div>
        <div className="input-grid">
          <section className="input-panel">
            <div className="panel-heading"><span className="number">01</span><div><h3>Your photo</h3><p>Use a clear, full-body photo facing the camera.</p></div></div>
            <UploadTile title="Upload your photo" subtitle="JPG or PNG · Full body works best" accept="image/jpeg,image/png,image/webp" file={person} onFile={(f) => setImage(setPerson, f)} inputRef={personInput} kind="person" />
            <div className="privacy-note"><span>✳</span> Your photo is used for this try-on session.</div>
          </section>

          <section className="input-panel">
            <div className="panel-heading"><span className="number">02</span><div><h3>Choose an outfit</h3><p>Upload a screenshot or paste a product link.</p></div></div>
            <div className="source-tabs"><button className={sourceMode === 'upload' ? 'selected' : ''} onClick={() => {setSourceMode('upload'); setNotice('')}} type="button">Upload image</button><button className={sourceMode === 'url' ? 'selected' : ''} onClick={() => {setSourceMode('url'); setNotice('')}} type="button">Product URL</button></div>
            {sourceMode === 'upload' ? <UploadTile title="Add outfit image" subtitle="Screenshot or product photo · JPG or PNG" accept="image/jpeg,image/png,image/webp" file={garment} onFile={(f) => setImage(setGarment, f)} inputRef={garmentInput} kind="garment" /> : <div className="url-entry"><label htmlFor="product-url">PASTE PRODUCT LINK</label><input id="product-url" value={productUrl} onChange={(e) => setProductUrl(e.target.value)} placeholder="https://store.com/product/..." /><p>Some stores block automated image access. If a link cannot be read, upload a screenshot instead.</p></div>}
            {sourceMode === 'upload' && <label className="category-field">GARMENT CATEGORY<select value={category} onChange={(event) => setCategory(event.target.value)}><option value="tops">Tops</option><option value="bottoms">Bottoms</option><option value="one-pieces">Dresses / one-pieces</option></select><span>IMAGE TYPE</span><select value={garmentPhotoType} onChange={(event) => setGarmentPhotoType(event.target.value)}><option value="flat-lay">Flat-lay product photo</option><option value="model">Worn on a model</option></select></label>}
            <div className="privacy-note"><span>✳</span> Only use product images you have permission to use.</div>
          </section>
        </div>

        <div className="preview-panel">
          <div className="preview-copy"><span className="section-kicker">03 · YOUR RESULT</span><h3>Your look, reimagined.</h3><p>Your generated try-on will appear here once the AI service is connected.</p></div>
          <div className="preview-stage">
            {person ? <div className="preview-person"><img src={person.preview} alt="Your uploaded photo" /><span>Your photo</span></div> : <div className="preview-placeholder"><span>＋</span><small>YOUR PHOTO</small></div>}
            <div className="preview-arrow">＋</div>
            {garment && sourceMode === 'upload' ? <div className="preview-person"><img src={garment.preview} alt="Selected clothing" /><span>Outfit image</span></div> : <div className="preview-placeholder"><span>◇</span><small>OUTFIT</small></div>}
            <div className="preview-equals">→</div>
            {resultUrl ? <div className="result-image"><img src={resultUrl} alt="Generated virtual try-on result" /><a href={resultUrl} download="dresssense-try-on.png">Download preview</a></div> : <div className="result-placeholder"><span>✧</span><strong>AI try-on result</strong><small>Preview appears here</small></div>}
          </div>
        </div>

        {notice && <div className="notice" role="status">{notice}</div>}
        <div className="action-row"><p>Visual preview only · Not a guarantee of garment size or physical fit.</p><button className="try-button" type="button" onClick={handleGenerate} disabled={busy || !person || (sourceMode === 'upload' && !garment)}>{busy ? 'Generating…' : 'Generate my try-on'} <span>↗</span></button></div>
      </section>

      <section className="how-section" id="how"><span className="section-kicker">SIMPLE BY DESIGN</span><h2>Three steps to a new look.</h2><div className="how-grid"><article><b>01</b><h3>Add your photo</h3><p>Upload a clear picture of yourself.</p></article><article><b>02</b><h3>Pick any outfit</h3><p>Use a clothing screenshot or product link.</p></article><article><b>03</b><h3>See the possibility</h3><p>AI creates a visual preview of the look.</p></article></div></section>
      <footer><a className="brand" href="#"><span className="brand-mark">d</span><span>dresssense<span className="brand-ai"> AI</span></span></a><span>Made for the way you discover style.</span></footer>
    </main>
  )
}

export default App
