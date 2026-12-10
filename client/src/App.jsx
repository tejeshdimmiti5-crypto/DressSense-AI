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
  const personInput = useRef(null)
  const garmentInput = useRef(null)

  useEffect(() => () => {
    if (person?.preview) URL.revokeObjectURL(person.preview)
  }, [person])

  useEffect(() => () => {
    if (garment?.preview) URL.revokeObjectURL(garment.preview)
  }, [garment])

  function setImage(setter, file) {
    setter(file ? { name: file.name, size: file.size, preview: URL.createObjectURL(file), type: file.type } : null)
    setNotice('')
  }

  function handleGenerate() {
    if (!person) return setNotice('Upload a clear, full-body photo first.')
    if (sourceMode === 'upload' && !garment) return setNotice('Upload a clothing screenshot or product image.')
    if (sourceMode === 'url' && !/^https?:\/\//i.test(productUrl.trim())) return setNotice('Enter a valid product URL starting with https:// or http://.')
    setBusy(true)
    setNotice('Your inputs are ready. The AI try-on inference service is not connected yet, so a generated outfit preview is not available in this build.')
    window.setTimeout(() => setBusy(false), 450)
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
            <div className="result-placeholder"><span>✧</span><strong>AI try-on result</strong><small>Preview appears here</small></div>
          </div>
        </div>

        {notice && <div className="notice" role="status">{notice}</div>}
        <div className="action-row"><p>Visual preview only · Not a guarantee of garment size or physical fit.</p><button className="try-button" type="button" onClick={handleGenerate} disabled={busy || !canTry}>{busy ? 'Preparing…' : 'Generate my try-on'} <span>↗</span></button></div>
      </section>

      <section className="how-section" id="how"><span className="section-kicker">SIMPLE BY DESIGN</span><h2>Three steps to a new look.</h2><div className="how-grid"><article><b>01</b><h3>Add your photo</h3><p>Upload a clear picture of yourself.</p></article><article><b>02</b><h3>Pick any outfit</h3><p>Use a clothing screenshot or product link.</p></article><article><b>03</b><h3>See the possibility</h3><p>AI creates a visual preview of the look.</p></article></div></section>
      <footer><a className="brand" href="#"><span className="brand-mark">d</span><span>dresssense<span className="brand-ai"> AI</span></span></a><span>Made for the way you discover style.</span></footer>
    </main>
  )
}

export default App
