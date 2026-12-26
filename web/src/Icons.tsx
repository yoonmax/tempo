const paths = {
  up: 'M12 22V2m-7 7 7-7 7 7',
  down: 'M12 1V23m-6-6 6 6 6-6',
  left: 'M23 12H1m8-8-8 8 8 8',
  right: 'M1 12h22m-8-8 8 8-8 8',
  close: 'M4 4l16 16M20 4 4 20',
  menu: 'M1 9h22M1 15h22',
  expand: 'M14 3h7v7m0-7-7 7M10 21H3v-7m0 7 7-7',
  plus: 'M4 12h16M12 4v16',
  minus: 'M4 12h16',
  reset: 'M3 4v6h6M3 10a9 9 0 1 1 1 7',
  rotate: 'M4 5v5h5m-5 0c2-7 17-5 17 2 0 6-12 8-17 3',
  pause: 'M8 4v16M16 4v16',
}

export function Icon({ name, size = 20 }: { name: keyof typeof paths; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.25"
      aria-hidden="true"
    >
      <path d={paths[name]} />
    </svg>
  )
}

export function PlayButton({ onClick }: { onClick: () => void }) {
  return (
    <button className="play-film" aria-label="Play film, 45 seconds" onClick={onClick}>
      <svg viewBox="-36 -36 72 72" aria-hidden="true" fill="currentColor">
        <g className="minute-track" stroke="currentColor">
          {Array.from({ length: 60 }, (_, i) => (
            <path
              key={i}
              transform={'rotate(' + i * 6 + ')'}
              strokeOpacity={i % 5 ? 0.52 : 1}
              d={i % 5 ? 'M0 -35v2.5' : 'M0 -35v5'}
            />
          ))}
        </g>
        <circle r="26" fill="none" stroke="currentColor" strokeWidth=".8" />
        <path d="M-4.5-7 7 0-4.5 7z" />
      </svg>
      <span>Play film</span>
      <span className="duration">00:45</span>
    </button>
  )
}
