import { useRef, useState } from 'react'
import './App.css'

function ImagePicker({ title, hint, image, onFile, inputRef, accept = 'image/*' }) {
  return (
    <div className="upload-card">
      <div className="upload-heading">
        <span className="step-dot">{title === 'Your photo' ? '01' : '02'}</span>
        <div><h3>{title}</h3><p>{hint}</p></div>
      </div>
      <button className={'drop-zone ' + (image ? 'has-image' : '')} type="button" onClick={() => inputRef.current?.click()}>
        {image ? <img src={image} alt={title + ' preview'} /> : <span className="upload-placeholder"><span className="upload-icon">＋</span><strong>Click to upload</strong><small>PNG, JPG or WEBP</small></span>}
        <span className="change-image">{image ? 'Change image' : 'Browse files'}</span>
      </button>
      <input ref={inputRef} className="visually-hidden" type="file" accept={accept} onChange={onFile} />
    </div>
  )
}

function App() {
  const personInput = useRef(null)
  const garmentInput = useRef(null)
  const [person, setPerson] = useState('')
  const [garment, setGarment] = useState('')
  const [productUrl, setProductUrl] = useState('')
  const [source, setSource] = useState('upload')
  const [category, setCategory] = useState('Top')
  const [fit, setFit] = useState('Natural')
  const [message, setMessage] = useState('')

  function loadImage(event, setter) {
    const file = event.target.files?.[0]
    if (!file) return
    if (!file.type.startsWith('image/')) {
      setMessage('Please choose an image file.')
      return
    }
    if (file.size > 12 * 1024 * 1024) {
      setMessage('Please choose an image smaller than 12 MB.')
      return
    }
    setter(URL.createObjectURL(file))
    setMessage('')
  }

  function generateTryOn() {
    if (!person) {
      setMessage('Add a full-body photo to continue.')
      return
    }
    if (source === 'upload' && !garment) {
      setMessage('Upload a clothing image to continue.')
      return
    }
    if (source === 'url' && !/^https?:\/\/\S+/i.test(productUrl)) {
      setMessage('Enter a valid product URL beginning with http:// or https://.')
      return
    }
    setMessage('Your inputs are ready. AI try-on rendering will activate when the image-generation provider is connected.')
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" aria-label="DressSense AI home"><span className="brand-mark">d</span><span>dresssense<span className="brand-ai">.ai</span></span></a>
        <nav className="main-nav" aria-label="Main navigation"><a className="active" href="#try-on">Virtual try-on</a><a href="#how-it-works">How it works</a></nav>
        <a className="header-cta" href="#try-on">Start styling <span>↗</span></a>
      </header>

      <section className="hero">
        <div className="hero-copy">
          <div className="eyebrow"><span className="eyebrow-line" /> YOUR FIT, REIMAGINED</div>
          <h1>See the fit.<br /><em>Before you buy.</em></h1>
          <p>Try on the pieces you love, right from your screen. Add your photo, choose an outfit, and imagine the possibilities.</p>
          <div className="hero-meta"><span><i className="tiny-check">✓</i> Your photo stays yours</span><span><i className="tiny-check">✓</i> Made for every style</span></div>
        </div>
        <div className="hero-art" aria-label="Fashion editorial preview">
          <div className="art-orbit orbit-one" /><div className="art-orbit orbit-two" />
          <div className="art-card art-back"><span>THE NEW LOOK</span><b>01 / 03</b></div>
          <div className="art-card art-front"><div className="art-sun" /><div className="art-person"><div className="person-head" /><div className="person-body" /><div className="person-leg left" /><div className="person-leg right" /></div><span className="art-caption">STYLE, YOUR WAY.</span></div>
          <div className="floating-tag"><span className="sparkle">✳</span><span><b>A better fit starts here</b><small>Your personal fitting room</small></span></div>
        </div>
      </section>

      <section className="workspace-section" id="try-on">
        <div className="section-heading"><div><div className="eyebrow">THE VIRTUAL FITTING ROOM</div><h2>Build your <em>look.</em></h2></div><span className="private-note"><span>✳</span> Private by design</span></div>
        <div className="workspace">
          <div className="input-column">
            <ImagePicker title="Your photo" hint="A clear, full-body photo works best." image={person} inputRef={personInput} onFile={e => loadImage(e, setPerson)} />
            <div className="upload-card outfit-card">
              <div className="upload-heading"><span className="step-dot">02</span><div><h3>Choose your outfit</h3><p>Upload a clothing photo or paste a product link.</p></div></div>
              <div className="source-tabs"><button className={source === 'upload' ? 'selected' : ''} onClick={() => { setSource('upload'); setMessage('') }} type="button">Upload image</button><button className={source === 'url' ? 'selected' : ''} onClick={() => { setSource('url'); setMessage('') }} type="button">Product link</button></div>
              {source === 'upload' ? <div className="garment-picker">
                <button className={'garment-drop ' + (garment ? 'has-garment' : '')} type="button" onClick={() => garmentInput.current?.click()}>
                  {garment ? <img src={garment} alt="Clothing preview" /> : <><span className="upload-icon">＋</span><strong>Add clothing image</strong><small>Front-facing product photo</small></>}
                </button>
                <input ref={garmentInput} className="visually-hidden" type="file" accept="image/*" onChange={e => loadImage(e, setGarment)} />
              </div> : <label className="url-field"><span>PRODUCT URL</span><input type="url" placeholder="https://shop.com/product/..." value={productUrl} onChange={e => setProductUrl(e.target.value)} /><small>Product image extraction will be enabled with the product-link service.</small></label>}
              <div className="field-row"><label className="select-field"><span>ITEM TYPE</span><select value={category} onChange={e => setCategory(e.target.value)}><option>Top</option><option>Bottom</option><option>Dress</option><option>Outerwear</option><option>Full outfit</option></select></label><label className="select-field"><span>FIT STYLE</span><select value={fit} onChange={e => setFit(e.target.value)}><option>Natural</option><option>Relaxed</option><option>Tailored</option></select></label></div>
            </div>
          </div>
          <div className="preview-panel">
            <div className="preview-topline"><div><span className="preview-label">YOUR TRY-ON PREVIEW</span><span className="preview-subtitle">Your look will appear here</span></div><span className="preview-status"><i /> PREVIEW</span></div>
            <div className="preview-stage">
              {person ? <div className="preview-person"><img src={person} alt="Your uploaded photo" /><span className="preview-overlay-note">Photo added · outfit rendering not connected</span></div> : <div className="preview-empty"><div className="preview-frame"><span className="frame-corner tl" /><span className="frame-corner tr" /><span className="frame-corner bl" /><span className="frame-corner br" /><div className="silhouette"><div className="sil-head" /><div className="sil-body" /><div className="sil-leg one" /><div className="sil-leg two" /></div></div><strong>Your look starts here</strong><span>Add your photo to begin</span></div>}
            </div>
            <div className="preview-footer"><span><b>01</b> Add your photo</span><span className="preview-arrow">→</span><span><b>02</b> Choose an outfit</span><span className="preview-arrow">→</span><span><b>03</b> See the look</span></div>
            <button className="generate-button" type="button" onClick={generateTryOn}><span>✳</span> Generate my try-on <b>↗</b></button>
            {message && <p className="feedback" role="status">{message}</p>}
            <p className="privacy-copy">Your images are used only for this experience. Don't upload photos you don't have permission to use.</p>
          </div>
        </div>
      </section>

      <section className="how-section" id="how-it-works"><div className="eyebrow">SIMPLE AS ONE, TWO, THREE</div><h2>Less guessing. <em>More you.</em></h2><div className="how-grid"><article><span>01</span><h3>Upload your photo</h3><p>Start with a clear full-body picture so you can preview a look on your own proportions.</p></article><article><span>02</span><h3>Pick your piece</h3><p>Choose a clothing image or add a product link from a store you love.</p></article><article><span>03</span><h3>Explore your look</h3><p>Generate a try-on preview and compare styles before making a decision.</p></article></div></section>
      <footer><a className="brand footer-brand" href="#"><span className="brand-mark">d</span><span>dresssense<span className="brand-ai">.ai</span></span></a><span>Find your fit. Find your feel.</span><span>© 2026 DressSense AI</span></footer>
    </main>
  )
}

export default App
