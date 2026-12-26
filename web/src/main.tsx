import { useEffect, useRef, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { createRoot } from 'react-dom/client'
import { Icon, PlayButton } from './Icons'
import Inspection from './Inspection'
import './styles.css'

function Modal({ label, close, children }: { label: string; close: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog ref={ref} aria-label={label} onCancel={close}>
      <button className="close circle" aria-label="Close" onClick={close}>
        <Icon name="close" />
      </button>
      {children}
    </dialog>
  )
}

function Film({ close }: { close: () => void }) {
  const [unavailable, setUnavailable] = useState(false)
  return (
    <Modal label="TEMPO film" close={close}>
      {unavailable ? (
        <p>
          Playback unavailable.{' '}
          <a
            className="text-link"
            href="https://github.com/yoonmax/tempo/releases/latest/download/tempo.mp4"
          >
            Download the film
          </a>
        </p>
      ) : (
        <video
          src="/tempo.mp4?v=1.1.0"
          autoPlay
          playsInline
          controls
          onError={() => setUnavailable(true)}
          aria-label="Time, in its purest form. Instrumental film showing the assembly of the TEMPO watch."
        >
          <track kind="captions" src="/captions.vtt" srcLang="en" label="English" />
        </video>
      )}
    </Modal>
  )
}

const sections = ['Timepiece', 'Explore in 3D', 'Gallery']
const anchors = ['watch', 'explore', 'gallery']
function Header({ play }: { play: () => void }) {
  const [menu, setMenu] = useState(false)
  const [current, setCurrent] = useState(0)
  useEffect(() => {
    const pages = anchors.map((id) => document.getElementById(id)!)
    function read() {
      const currentSection = pages.reduce(
        (index, page, i) => (page.getBoundingClientRect().top < innerHeight * 0.42 ? i : index),
        0,
      )
      setCurrent(currentSection)
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') setMenu(false)
    }
    read()
    window.addEventListener('scroll', read, { passive: true })
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('scroll', read)
      window.removeEventListener('keydown', onKey)
    }
  }, [])
  return (
    <header className={menu ? 'menu-open' : ''}>
      <a className="wordmark" href="#watch" aria-label="TEMPO home" onClick={() => setMenu(false)}>
        TEMPO
      </a>
      <button
        className="menu-toggle"
        onClick={() => setMenu(!menu)}
        aria-label="Menu"
        aria-expanded={menu}
        aria-controls="sections"
      >
        <Icon name={menu ? 'close' : 'menu'} size={26} />
      </button>
      <nav id="sections" aria-label="Main">
        {sections.map((s, i) => (
          <a
            key={s}
            aria-current={current === i ? 'location' : undefined}
            onClick={() => setMenu(false)}
            href={'#' + anchors[i]}
          >
            {s}
          </a>
        ))}
        <button
          onClick={() => {
            setMenu(false)
            play()
          }}
        >
          Play film
        </button>
      </nav>
    </header>
  )
}

function Ambience({ suspend }: { suspend: boolean }) {
  const audio = useRef<HTMLAudioElement>(null)
  const [on, setOn] = useState(false)
  const [floating, setFloating] = useState(false)
  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => setFloating(!entry.isIntersecting))
    observer.observe(document.querySelector('.baseline')!)
    return () => observer.disconnect()
  }, [])
  useEffect(() => {
    const track = audio.current!
    track.volume = 0.65
    function update() {
      if (on && !suspend && !document.hidden) track.play().catch(() => setOn(false))
      else track.pause()
    }
    update()
    document.addEventListener('visibilitychange', update)
    return () => document.removeEventListener('visibilitychange', update)
  }, [on, suspend])
  const control = (
    <button
      className={'sound' + (floating ? ' floating' : '')}
      aria-label="Ambient music"
      aria-pressed={on}
      onClick={() => setOn((v) => !v)}
    >
      <span className="wave" aria-hidden="true">
        <i />
        <i />
        <i />
        <i />
        <i />
        <i />
        <i />
      </span>
      Sound {on ? 'on' : 'off'}
    </button>
  )
  return (
    <>
      <audio loop ref={audio} src="/atelier.m4a" preload="none" />
      {floating ? createPortal(control, document.body) : control}
    </>
  )
}

const photographs = [
  {
    file: 'macro',
    title: 'The gear train',
    description: 'Detail of the gears inside the mechanical movement',
  },
  {
    file: 'detail',
    title: 'The balance',
    description: 'A jewel bearing and the coiled spring under the balance bridge',
  },
  { file: 'assembly', title: 'The assembly', description: 'An exploded view of the N° 01' },
  { file: 'portrait', title: 'The timepiece', description: 'A studio portrait of the N° 01' },
]

function Gallery() {
  const [index, setIndex] = useState<number | null>(null)
  const image = index !== null ? photographs[index] : null
  function move(change: number) {
    setIndex((value) =>
      value === null ? null : (value + change + photographs.length) % photographs.length,
    )
  }
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === 'ArrowLeft') move(-1)
      if (e.key === 'ArrowRight') move(1)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])
  return (
    <section id="gallery" aria-labelledby="gallery-title">
      <div className="gallery-head">
        <h2 id="gallery-title">Studio gallery</h2>
        <span className="edition">N° 01 Openwork</span>
      </div>
      <div className="photographs">
        {photographs.map((photo, i) => (
          <button key={photo.file} onClick={() => setIndex(i)} aria-label={'Enlarge ' + photo.description}>
            <div className="crop">
              <img src={'/' + photo.file + '.webp'} alt={photo.description} loading="lazy" />
            </div>
            <div className="image-caption">
              {photo.title}
              <Icon name="expand" />
            </div>
          </button>
        ))}
      </div>
      {image && (
        <Modal label="Studio photography" close={() => setIndex(null)}>
          <img
            className="enlarged"
            key={image.file}
            alt={image.description}
            src={'/' + image.file + '.webp'}
          />
          <div className="image-controls">
            <button className="circle" aria-label="Previous photograph" onClick={() => move(-1)}>
              <Icon name="left" />
            </button>
            <span aria-live="polite">{image.title}</span>
            <button className="circle" aria-label="Next photograph" onClick={() => move(1)}>
              <Icon name="right" />
            </button>
          </div>
        </Modal>
      )}
    </section>
  )
}

function App() {
  const [film, setFilm] = useState(false)
  const play = () => setFilm(true)
  return (
    <>
      <Header play={play} />
      <main>
        <section id="watch" aria-labelledby="title">
          <picture>
            <source media="(max-aspect-ratio: 11/10)" srcSet="/portrait.webp" />
            <img
              src="/hero.webp"
              alt="The TEMPO N° 01 openwork wristwatch with a platinum case, champagne gears and articulated bracelet."
              fetchPriority="high"
            />
          </picture>
          <div className="copy">
            <div className="edition">N° 01 Openwork</div>
            <h1 id="title">
              Time, in its
              <br />
              purest form.
            </h1>
            <PlayButton onClick={play} />
          </div>
          <div className="baseline">
            <a className="scroll" href="#explore">
              <Icon name="down" size={18} /> Scroll to explore
            </a>
            <Ambience suspend={film} />
          </div>
        </section>
        <Inspection paused={film} />
        <Gallery />
      </main>
      <footer>
        <a href="#watch" className="wordmark">
          TEMPO
        </a>
        <button onClick={play}>Play film</button>
        <a className="back" href="#watch">
          Back to top <Icon name="up" size={16} />
        </a>
      </footer>
      {film && <Film close={() => setFilm(false)} />}
    </>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
