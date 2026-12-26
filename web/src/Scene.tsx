import { useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import { Canvas, useFrame, useLoader, useThree } from '@react-three/fiber'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import {
  Color,
  Group,
  MathUtils,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  PlaneGeometry,
  PMREMGenerator,
  Scene,
  Vector3,
  ACESFilmicToneMapping,
} from 'three'
import { finish } from './brushing'
import type { ViewerProps } from './Inspection'

// Reflect luminous studio panels and black flags without shipping an environment map.
function Studio() {
  const { scene, gl } = useThree()
  useLayoutEffect(() => {
    const room = new Scene()
    room.background = new Color(0.045, 0.046, 0.05)
    const panel = (
      x: number,
      y: number,
      z: number,
      w: number,
      h: number,
      power: number,
      tint = 0xfff8ea,
      roll = 0,
    ) => {
      const material = new MeshBasicMaterial({ color: new Color(tint).multiplyScalar(power) })
      const card = new Mesh(new PlaneGeometry(w, h), material)
      card.position.set(x, y, z)
      card.lookAt(0, 0, 0)
      card.rotateZ(roll)
      room.add(card)
    }
    panel(-6.3, 3, 5, 2, 12, 3.2, 0xfff8ed, -0.47)
    panel(-4.3, 3, 5, 0.82, 12, 1.22, 0xe7eeff, -0.47)
    panel(-2.2, 2, 5, 1.3, 12, 0.39, 0xe7eeff, -0.47)
    panel(4, -1, 5, 1.4, 12, 3.2, 0xe7eeff, 0.42)
    panel(1, 6, 0, 8, 3, 3.2)
    panel(-2, -6, -1, 6, 1.25, 2.8, 0xffd69f)
    panel(-6, 0, -4, 1, 11, 6.2)
    panel(6, 1, -3, 4, 11, 3.5, 0xe0ebff)
    panel(0, 0, -6, 5, 2, 1.8)
    panel(1, -0.8, 7, 4, 5, 0.26, 0xfff8ed, -0.47)
    panel(0.68, -1.75, 6, 0.9, 6, 1.8, 0xfffbf4, -0.47)
    panel(0.1, -1.75, 6, 0.43, 6, 0.7, 0xe7eeff, -0.47)
    const generator = new PMREMGenerator(gl)
    const texture = generator.fromScene(room, 0.014, 0.1, 30)
    scene.environment = texture.texture
    generator.dispose()
    room.children.forEach((child) => {
      if (child instanceof Mesh) {
        child.geometry.dispose()
        child.material.dispose()
      }
    })
    return () => {
      scene.environment = null
      texture.dispose()
    }
  }, [scene, gl])
  return (
    <>
      <directionalLight
        position={[-43, 54, 105]}
        intensity={1.1}
        castShadow
        shadow-mapSize={[1536, 1536]}
        shadow-radius={4}
        shadow-bias={-0.0002}
        shadow-camera-left={-35}
        shadow-camera-right={35}
        shadow-camera-top={35}
        shadow-camera-bottom={-35}
        shadow-camera-near={30}
        shadow-camera-far={210}
        color="#fff4e8"
      />
      <directionalLight position={[3, 1, -4]} intensity={1.5} color="#ffe1c1" />
    </>
  )
}

const { smoothstep, damp, lerp } = MathUtils

function Watch({ progress, speed, orbit, ready }: ViewerProps) {
  const { scene: source } = useLoader(GLTFLoader, '/tempo.glb', (loader) =>
    loader.setMeshoptDecoder(MeshoptDecoder),
  )
  const scene = useMemo(() => source.clone(), [source])
  const turntable = useRef<Group>(null)
  const motion = useRef({ time: 0, progress, ...orbit })
  const parts = useMemo(() => {
    scene.traverse((o) => {
      if (!(o instanceof Mesh)) return
      o.castShadow = o.material.name !== 'Sapphire'
      o.receiveShadow = o.castShadow
      for (const mat of [o.material].flat()) {
        if (!(mat instanceof MeshStandardMaterial)) continue
        finish(mat)
        if (mat.name === 'Sapphire') {
          mat.transparent = true
          mat.opacity = 0.12
          mat.depthWrite = false
          mat.metalness = 0.88
          mat.envMapIntensity = 1.5
          if ('transmission' in mat) mat.transmission = 0
        }
      }
    })
    return scene.children.map((object) => {
      const { dx = 0, dy = 0, dz = 0, spin = 0, order = 0 } = object.userData
      return {
        object,
        base: object.position.clone(),
        rotation: object.rotation.z,
        offset: new Vector3(dx, dy, dz),
        spin,
        order,
        lift: dz > 1.5,
      }
    })
  }, [scene])
  const focus = parts.find((part) => part.object.name === orbit.focus)?.base
  useEffect(() => {
    ready(true)
  }, [ready])
  useFrame(({ camera, size, invalidate }, dt) => {
    const pose = motion.current
    pose.time += speed * Math.min(dt, 0.12)
    pose.progress = damp(pose.progress, progress, 16, dt)
    pose.yaw = damp(pose.yaw, orbit.yaw, 16, dt)
    pose.pitch = damp(pose.pitch, orbit.pitch, 16, dt)
    pose.zoom = damp(pose.zoom, orbit.zoom, 12, dt)
    const t = pose.progress
    const open = smoothstep(t, 0.05, 0.91)
    const through = smoothstep(t, 1.29, 1.96)
    const lift = smoothstep(t, 1.04, 1.38)
    const separation = Math.min(t / 0.93, 1) * (1 - through)
    for (const { object, base, rotation, offset, spin, order, lift: upperPart } of parts) {
      // The top stack exits along the axle before returning to the gear train.
      const distance =
        upperPart && t > 1 ? 1 + lift * (5 + 110 / offset.z) : smoothstep(separation, order, order + 0.65)
      object.visible = !upperPart || lift < 0.999
      object.position.copy(base).addScaledVector(offset, distance)
      if (object.name === 'Balance') object.rotation.z = rotation + 0.6 * Math.sin(6 * Math.PI * pose.time)
      if (spin) object.rotation.z = rotation + pose.time * spin
    }

    const aspect = size.width / size.height
    const width = lerp(lerp(75, 174, open), 46, through)
    const height = lerp(lerp(82, 128, open), 38, through)
    const span = Math.max(height, width / aspect)
    const distance = span / (2 * Math.tan((Math.PI * 11) / 180))
    camera.position.z = distance / pose.zoom
    const pivot = turntable.current!
    pivot.rotation.set(
      lerp(lerp(0.18, -0.22, open), 0.2, through) + pose.pitch,
      lerp(lerp(-0.36, -1.14, open), -0.18, through) + pose.yaw,
      lerp(lerp(-0.36, -0.12, open), 0.14, through),
      'XYZ',
    )
    scene.position.z = lerp(6, 0, through)
    const x = focus ? -focus.x : 0
    const y = focus ? -focus.y : through
    scene.position.x = damp(scene.position.x, x, 9, dt)
    scene.position.y = damp(scene.position.y, y, 9, dt)
    // Paused inspection uses demand rendering. Stop once the camera settles.
    if (
      !speed &&
      Math.hypot(
        pose.progress - progress,
        pose.yaw - orbit.yaw,
        pose.pitch - orbit.pitch,
        pose.zoom - orbit.zoom,
        scene.position.x - x,
        scene.position.y - y,
      ) > 0.0001
    )
      invalidate()
  })
  return (
    <group ref={turntable}>
      <primitive object={scene} />
    </group>
  )
}

export default function ModelScene(props: ViewerProps) {
  return (
    <Canvas
      shadows="percentage"
      frameloop={props.active && props.speed ? 'always' : 'demand'}
      camera={{ position: [0, 0, 205], near: 1, far: 1500, fov: 22 }}
      dpr={[1, 1.75]}
      gl={{ antialias: true, alpha: true, toneMapping: ACESFilmicToneMapping }}
    >
      <Studio />
      <Watch {...props} />
    </Canvas>
  )
}
