import { linkProgram } from './linkProgram.js'
import fragment from './mist.frag?raw'

const vertex = `#version 300 es
out vec2 uv;
void main() {
  uv = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
  gl_Position = vec4(uv * 2.0 - 1.0, 0., 1.);
}`

// Independent of the panorama's parallax, crop and feathered edges. Fog
// contains no hard edges, so it can use a much smaller surface than the art.
export function createMist(canvas, panorama) {
  const gl = canvas.getContext('webgl2', {
    depth: false,
    antialias: false,
    powerPreference: 'low-power'
  })
  if (!gl) throw new Error('Fog surface unavailable')
  const program = linkProgram(gl, vertex, fragment)
  gl.useProgram(program)
  const wind = gl.getUniformLocation(program, 'wind')
  const light = gl.getUniformLocation(program, 'light')
  const lights = gl.getUniformLocation(program, 'lights')
  const noise = gl.createTexture()
  gl.bindTexture(gl.TEXTURE_2D, noise)
  const field = new Uint8Array(256 * 256)
  crypto.getRandomValues(field)
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, 256, 256, 0, gl.RED, gl.UNSIGNED_BYTE, field)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
  if (gl.getError() !== gl.NO_ERROR) throw new Error('Fog texture unavailable')
  let previous, previousPhase
  return {
    draw(cycle, phase, item) {
      if (!canvas.clientWidth || !canvas.clientHeight) return
      const aspect = canvas.clientWidth / canvas.clientHeight
      const h = Math.round(Math.min(360, 960 / aspect, canvas.clientHeight))
      const w = Math.round(h * aspect)
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w
        canvas.height = h
        gl.viewport(0, 0, w, h)
        previous = null
      }
      if (item !== previous || phase !== previousPhase) {
        previous = item
        previousPhase = phase
        const crop = canvas.getBoundingClientRect()
        const art = panorama.getBoundingClientRect()
        const x = (u) => (art.left - crop.left + art.width * u - crop.width / 2) / crop.height
        const y = (v) => 1 - (art.top - crop.top + art.height * v) / crop.height
        const [sun, high, horizon] = item.orbit
        gl.uniform4f(
          lights,
          x(sun),
          y(phase === 'dusk' ? horizon - 0.03 : high),
          item.id === 'headland' ? x(0.79) : -100,
          y(0.27486)
        )
      }
      gl.uniform3f(wind, cycle.depth, cycle.seconds, aspect)
      gl.uniform1i(light, phase === 'night' ? 2 : phase === 'dusk' ? 1 : 0)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    },
    dispose() {
      gl.deleteTexture(noise)
      gl.deleteProgram(program)
      if (!gl.isContextLost()) gl.getExtension('WEBGL_lose_context')?.loseContext()
    }
  }
}
