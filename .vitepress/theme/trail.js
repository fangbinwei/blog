import { skyProgress } from './sunCycle.mjs'
import vertex from './trail.vert?raw'
import fragment from './trail.frag?raw'
import { airAsset, motionSheet, sceneImage } from './scenes.mjs'

// CSS owns the resting image. The camera and the moving airship reuse its cached pixels.
export function createTrail(canvas, initial, { study = false } = {}) {
  const gl = canvas.getContext('webgl2', {
    alpha: true,
    antialias: false,
    depth: false,
    powerPreference: 'low-power'
  })
  if (!gl) throw new Error('WebGL 2 unavailable')
  const program = gl.createProgram()
  try {
    for (const [type, source] of [
      [gl.VERTEX_SHADER, vertex],
      [gl.FRAGMENT_SHADER, fragment]
    ]) {
      const shader = gl.createShader(type)
      gl.shaderSource(shader, source)
      gl.compileShader(shader)
      gl.attachShader(program, shader)
      gl.deleteShader(shader)
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS))
        throw new Error(gl.getShaderInfoLog(shader))
    }
    gl.linkProgram(program)
    if (!gl.getProgramParameter(program, gl.LINK_STATUS))
      throw new Error(gl.getProgramInfoLog(program))
  } catch (error) {
    gl.deleteProgram(program)
    throw error
  }

  const time = gl.getUniformLocation(program, 'time')
  const phase = gl.getUniformLocation(program, 'nightfall')
  const morning = gl.getUniformLocation(program, 'dawn')
  const camera = gl.getUniformLocation(program, 'camera')
  const pass = gl.getUniformLocation(program, 'renderPass')
  const airborne = gl.getUniformLocation(program, 'airborne')
  const bakedSun = gl.getUniformLocation(program, 'bakedSun')
  const orbit = gl.getUniformLocation(program, 'orbit')
  const landscape = gl.getUniformLocation(program, 'landscape')
  const season = gl.getUniformLocation(program, 'season')
  gl.useProgram(program)
  gl.uniform1i(gl.getUniformLocation(program, 'study'), study)

  // Composite the moving parts and interpolate fabric edges in premultiplied colour.
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true)

  // Keep all samplers complete, but load the rig only for an active flight.
  function sampler(name, unit) {
    gl.uniform1i(gl.getUniformLocation(program, name), unit)
    const texture = gl.createTexture()
    gl.activeTexture(gl.TEXTURE0 + unit)
    gl.bindTexture(gl.TEXTURE_2D, texture)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
    function clear() {
      gl.activeTexture(gl.TEXTURE0 + unit)
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, null)
    }
    clear()
    let image,
      ready = false,
      failed = false
    return {
      get ready() {
        return ready
      },
      get failed() {
        return failed
      },
      load(url, size, decoded) {
        if (image) return
        image = decoded || new Image()
        const upload = () => {
          // Treat an invalid atlas or a failed GPU upload as unavailable.
          failed = true
          // Keep the static ship if a stale cache returns the old atlas.
          if (size && (image.naturalWidth !== size.width || image.naturalHeight !== size.height))
            return
          gl.activeTexture(gl.TEXTURE0 + unit)
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image)
          // Prefilter the sky and hull mask together. Otherwise the thin lines
          // of the rigging break up as the gondola moves by a fraction of a pixel.
          // Motion frames share their edges with other tiles, so never mip them.
          if (name === 'dayMap' || name === 'nightMap' || name === 'airLayers') {
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, 2)
            gl.generateMipmap(gl.TEXTURE_2D)
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR)
          }
          // Uploads can fail without throwing, e.g. on low-memory GPUs.
          // Only check once per texture, never on the render loop.
          ready = gl.getError() === gl.NO_ERROR && !gl.isContextLost()
          failed = !ready
        }
        if (decoded) return upload()
        image.onerror = () => {
          failed = true
        }
        image.onload = upload
        image.src = url
      },
      reset(release = false) {
        if (release && ready) clear()
        if (image) image.onload = image.onerror = null
        image = null
        ready = false
        failed = false
      },
      dispose() {
        this.reset()
        gl.deleteTexture(texture)
      }
    }
  }
  const periods = ['day', 'night']
  const layers = periods.map((name, unit) => sampler(name + 'Map', unit))
  const rig = sampler('airLayers', 2)
  const rotors = sampler('airMotion', 3)
  const flags = sampler('airFlags', 4)
  gl.enable(gl.BLEND)
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA)
  let id, quarter, seasonIndex
  function select(item) {
    if (id === 'air') {
      for (const layer of [rig, rotors, flags]) layer.reset(true)
    }
    id = item.id
    quarter = study ? 'summer' : item.season || 'summer'
    seasonIndex = { summer: 0, spring: 1, autumn: 2, winter: 3 }[quarter]
    gl.uniform1i(season, seasonIndex)
    gl.uniform1i(landscape, { rail: 1, air: 2, headland: 3, summit: 4 }[id])
    gl.uniform3fv(orbit, item.orbit)
    layers.forEach((layer) => layer.reset())
  }
  select(initial)
  return {
    select,
    get skyReady() {
      return layers.every((layer) => layer.ready)
    },
    get skyFailed() {
      return layers.some((layer) => layer.failed)
    },
    prepareSky(destination, decoded) {
      layers.forEach((layer, i) => {
        // Retry on a new request, never on every frame of an animation.
        if (destination && layer.failed) layer.reset()
        const poster = periods[i] === destination ? decoded : undefined
        layer.load(sceneImage(periods[i], id, false, quarter), undefined, poster)
      })
    },
    draw(
      t,
      progress,
      pose,
      playing,
      poster = false,
      { moving = false, dawn = 0, daylight = 0 } = {}
    ) {
      gl.viewport(0, 0, canvas.width, canvas.height)
      gl.clear(gl.COLOR_BUFFER_BIT)
      gl.uniform1f(time, t)
      gl.uniform1f(phase, progress)
      gl.uniform2f(morning, dawn, daylight)
      // The dusk poster includes the clipped solar disc. Reuse it while
      // resting, without downloading both endpoints or reshading every pixel.
      // An orbit that happens to sample .26 is not a parked dusk scene.
      const resting = !poster && progress === skyProgress.dusk && (!moving || !this.skyReady)
      const between = progress > 0 && progress < 1
      const crossing = between && (!resting || pose.zoom > 0 || (playing && id === 'air'))
      if (crossing && !this.skyReady) this.prepareSky()
      const index = Number(progress >= 0.5)
      const current = layers[index]
      if (!between && (pose.zoom > 0 || (playing && id === 'air')))
        current.load(sceneImage(periods[index], id, false, quarter))
      if (playing && id === 'air') {
        rotors.load(airAsset('motion', quarter), motionSheet)
        rig.load(airAsset('layers', quarter))
        flags.load(airAsset('flags', quarter))
      }
      const ready = between ? this.skyReady : current.ready
      const projecting = (crossing || pose.zoom > 0) && ready
      if (projecting) {
        gl.uniform3f(camera, pose.x, pose.y, pose.zoom)
        gl.uniform1i(pass, 1)
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 434, 72)
      } else {
        gl.uniform3f(camera, 0, 0, 0)
      }
      if (id === 'air') {
        // Swap the baked airship for its separate layers in one frame.
        const lifted = rotors.ready && rig.ready && ready && playing
        gl.uniform1i(airborne, lifted)
        if (lifted) {
          gl.uniform1i(pass, 2)
          gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, flags.ready ? 7 : 5)
        }
      }
      gl.uniform1i(pass, 0)
      gl.uniform1i(bakedSun, resting && !projecting)
      const weather = playing && !study && id !== 'air'
      const extra = weather && seasonIndex === 3 ? 72 : weather && seasonIndex === 1 ? 12 : 0
      gl.drawArraysInstanced(
        gl.TRIANGLE_STRIP,
        0,
        4,
        poster ? 1 : (progress >= 0.5 ? 194 : 89) + extra
      )
    },
    dispose() {
      layers.forEach((layer) => layer.dispose())
      rig.dispose()
      rotors.dispose()
      flags.dispose()
      gl.useProgram(null)
      gl.deleteProgram(program)
      if (!gl.isContextLost()) gl.getExtension('WEBGL_lose_context')?.loseContext()
    }
  }
}
