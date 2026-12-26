import {
  Component,
  lazy,
  Suspense,
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type ReactNode,
} from 'react'
import { Icon } from './Icons'

const Scene = lazy(() => import('./Scene'))
const stages = [
  {
    name: 'Assembled',
    text: 'The platinum case frames an open dial. Follow the seconds hand over the exposed wheels.',
    photo: 'portrait',
  },
  {
    name: 'Exploded',
    text: 'From the crystal to the case back, each layer lifts along its own axis.',
    photo: 'assembly',
  },
  {
    name: 'Movement',
    text: 'Beneath the hands, the teeth of each wheel turn its neighbour in the opposite direction.',
    photo: 'macro',
  },
]

const details = [
  { name: 'Wheels', target: 'Gear2' },
  { name: 'Spring', target: 'Gear1' },
  { name: 'Balance', target: 'Balance' },
]

export type Orbit = { yaw: number; pitch: number; zoom: number; focus: string }
export type ViewerProps = {
  progress: number
  orbit: Orbit
  speed: number
  active: boolean
  ready: (state: boolean) => void
}

class Boundary extends Component<{ children: ReactNode; onFail: () => void }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  componentDidCatch() {
    this.props.onFail()
  }
  render() {
    return this.state.failed ? null : this.props.children
  }
}

// Hold the movement for 16% of a viewport before the gallery scrolls in.
const travel = (track: HTMLElement) => track.offsetHeight - 1.16 * track.firstElementChild!.clientHeight
const home = { yaw: 0, pitch: 0, zoom: 1, focus: '' }
const limit = (v: number, min: number, max: number) => Math.max(min, Math.min(v, max))

export default function Inspection({ paused }: { paused: boolean }) {
  const section = useRef<HTMLElement>(null)
  const [approaching, setApproaching] = useState(false)
  const [active, setActive] = useState(false)
  const [ready, setReady] = useState(false)
  const [failed, setFailed] = useState(false)
  const [progress, setProgress] = useState(0)
  const [speed, setSpeed] = useState(() => (matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 1))
  const [orbit, setOrbit] = useState(home)
  const drag = useRef<{ x: number; y: number; orbit: Orbit } | null>(null)
  const selected = Math.round(progress)
  const stage = stages[selected]
  const zoom = (factor: number) => setOrbit((o) => ({ ...o, zoom: limit(o.zoom * factor, 0.65, 3.2) }))

  const focus = (target: string) => {
    seek(2, true)
    setOrbit(orbit.focus === target ? home : { ...home, focus: target, zoom: 2.35 })
  }

  // Scrolling and the range input share one position, so taking over by hand
  // never introduces a jump when the next wheel or touch gesture arrives.
  function seek(value: number, smooth = false) {
    const sectionRect = section.current!.getBoundingClientRect()
    const amount = travel(section.current!)
    const top = window.scrollY + sectionRect.top + (value / 2) * amount
    const animate = smooth && !matchMedia('(prefers-reduced-motion: reduce)').matches
    window.scrollTo({ top, behavior: animate ? 'smooth' : 'instant' })
    setOrbit(home)
  }

  useEffect(() => {
    const track = section.current!
    const visible = new IntersectionObserver(
      ([entry]) => {
        const intersects = entry.intersectionRatio >= 0.005
        if (intersects) setApproaching(true)
        setActive(intersects)
      },
      { threshold: 0.005 },
    )
    visible.observe(track)
    const update = () => {
      const rect = track.getBoundingClientRect()
      const amount = travel(track)
      const value = limit((-rect.top * 2) / amount, 0, 2)
      setProgress(value)
      if (value < 1.5) setOrbit((view) => (view.focus ? home : view))
    }
    update()
    window.addEventListener('scroll', update, { passive: true })
    window.addEventListener('resize', update)
    return () => {
      visible.disconnect()
      window.removeEventListener('scroll', update)
      window.removeEventListener('resize', update)
    }
  }, [])

  return (
    <section id="explore" ref={section} aria-label="Interactive watch inspection">
      <div className="workbench">
        <div className="explanation">
          <h2>{stage.name}</h2>
          <p>{stage.text}</p>
          {selected === 2 && ready && !failed && (
            <div className="details">
              {details.map(({ name, target }) => (
                <button
                  key={target}
                  onClick={() => focus(target)}
                  aria-pressed={orbit.focus === target}
                  aria-label={'Inspect ' + name}
                >
                  <Icon name={orbit.focus === target ? 'minus' : 'plus'} size={15} />
                  {name}
                </button>
              ))}
            </div>
          )}
        </div>
        <div
          className={'model ' + (ready ? 'ready' : '')}
          role="region"
          aria-label="Watch model. Drag or use arrow keys to rotate. Use plus and minus to zoom."
          tabIndex={failed ? -1 : 0}
          onPointerDown={(e) => {
            if (!e.isPrimary || e.button !== 0) return
            e.currentTarget.setPointerCapture(e.pointerId)
            drag.current = { x: e.clientX, y: e.clientY, orbit }
          }}
          onPointerMove={(e) => {
            const start = drag.current
            if (!e.isPrimary || !start) return
            const gain = Math.PI / Math.min(750, e.currentTarget.clientWidth)
            setOrbit({
              ...start.orbit,
              yaw: start.orbit.yaw + (e.clientX - start.x) * gain,
              pitch: limit(start.orbit.pitch + (e.clientY - start.y) * gain, -1.5, 1.5),
            })
          }}
          onLostPointerCapture={() => {
            drag.current = null
          }}
          onKeyDown={(e) => {
            const dx = Number(e.key === 'ArrowRight') - Number(e.key === 'ArrowLeft')
            const dy = Number(e.key === 'ArrowDown') - Number(e.key === 'ArrowUp')
            if (dx || dy) {
              e.preventDefault()
              setOrbit({
                ...orbit,
                yaw: orbit.yaw + dx * 0.16,
                pitch: limit(orbit.pitch + dy * 0.16, -1.5, 1.5),
              })
            }
            if (e.key === '+' || e.key === '=') zoom(1.25)
            if (e.key === '-') zoom(0.8)
            if (e.key === 'Home') {
              e.preventDefault()
              setOrbit(home)
            }
          }}
        >
          {approaching && !failed && (
            <Boundary onFail={() => setFailed(true)}>
              <Suspense fallback={null}>
                <Scene
                  progress={progress}
                  speed={speed}
                  active={active && !paused}
                  orbit={orbit}
                  ready={setReady}
                />
              </Suspense>
            </Boundary>
          )}
          {failed && <img className="fallback" src={'/' + stage.photo + '.webp'} alt={stage.name} />}
        </div>
        <div className="toolbar">
          {failed ? (
            <span>Still view · 3D unavailable</span>
          ) : !ready ? (
            <span role="status">Loading 3D…</span>
          ) : (
            <>
              <span className="drag-label">
                <Icon name="rotate" /> Drag to rotate
              </span>
              <div className="tools">
                <button
                  onClick={() => zoom(0.8)}
                  disabled={orbit.zoom <= 0.65}
                  aria-label="Zoom out"
                  title="Zoom out"
                >
                  <Icon name="minus" />
                </button>
                <button
                  onClick={() => zoom(1.25)}
                  disabled={orbit.zoom >= 3.2}
                  aria-label="Zoom in"
                  title="Zoom in"
                >
                  <Icon name="plus" />
                </button>
                <button onClick={() => setOrbit(home)} aria-label="Reset view" title="Reset view">
                  <Icon name="reset" size={18} />
                </button>
                <button
                  className="speed"
                  onClick={() => setSpeed(speed === 1 ? 0.25 : speed === 0.25 ? 0 : 1)}
                  title="Full speed, slow motion or pause"
                  aria-label={'Motion speed ' + speed + ' times. Change speed.'}
                >
                  {speed === 0 ? 'Paused' : speed + '×'}
                </button>
              </div>
            </>
          )}
        </div>
        <div className="scrubber" style={{ '--progress': progress * 50 + '%' } as CSSProperties}>
          <input
            aria-label="Watch assembly"
            type="range"
            min="0"
            max="200"
            value={Math.round(progress * 100)}
            aria-valuetext={stage.name + ', ' + Math.round(progress * 50) + '%'}
            onChange={(e) => seek(Number(e.target.value) / 100)}
          />
          <div className="stages">
            {stages.map(({ name }, i) => (
              <button key={name} onClick={() => seek(i, true)} aria-pressed={i === selected}>
                {name}
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}
