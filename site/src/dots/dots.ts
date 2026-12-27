import { DISK, DOTS, FINAL, PRELUDE } from "./shaders"
import { SCENES } from "./scenes"

type V4 = [number, number, number, number]
export const quality = { fine: 3 }

export type Shot = {
  scene?: string
  cols: number
  rows: number
  cell: [number, number]
  time: number
  thread?: number
  flow?: number
  light?: number
  spin?: number
  arm?: number
  blocks?: Float32Array
  cam?: V4
  cam2?: V4
  a?: V4
  b?: V4
  c?: V4
  d?: V4
  soft?: boolean
  radius?: number
  dim?: number
}

type Program = { p: WebGLProgram; u: Map<string, WebGLUniformLocation | null> }
type Target = { fb: WebGLFramebuffer; tex: WebGLTexture }
type Engine = {
  gl: WebGL2RenderingContext
  canvas: HTMLCanvasElement
  programs: Map<string, Program>
  targets: Map<string, Target>
  grains: Map<string, WebGLTexture>
}

const RED = [220 / 255, 31 / 255, 58 / 255]
const VERT = `#version 300 es
void main() { vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`

let engine: Engine | null = null
let broken = false

const open = (): Engine | null => {
  if (broken) return null
  if (engine && !engine.gl.isContextLost()) return engine
  const canvas = document.createElement("canvas")
  const gl = canvas.getContext("webgl2", { premultipliedAlpha: true, antialias: false, powerPreference: "low-power" })
  if (!gl) {
    broken = true
    return null
  }
  gl.bindVertexArray(gl.createVertexArray())
  engine = { gl, canvas, programs: new Map(), targets: new Map(), grains: new Map() }
  return engine
}

const program = (e: Engine, key: string, src: string): Program => {
  const got = e.programs.get(key)
  if (got) return got
  const { gl } = e
  const p = gl.createProgram()!
  const parts: [number, string][] = [
    [gl.VERTEX_SHADER, VERT],
    [gl.FRAGMENT_SHADER, src],
  ]
  for (const [kind, text] of parts) {
    const s = gl.createShader(kind)!
    gl.shaderSource(s, text)
    gl.compileShader(s)
    gl.attachShader(p, s)
  }
  gl.linkProgram(p)
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(`${key}: ${gl.getProgramInfoLog(p)}`)
  const made: Program = { p, u: new Map() }
  e.programs.set(key, made)
  return made
}

const flat = (gl: WebGL2RenderingContext) => {
  for (const [k, v] of [
    [gl.TEXTURE_MIN_FILTER, gl.NEAREST],
    [gl.TEXTURE_MAG_FILTER, gl.NEAREST],
    [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
    [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
  ])
    gl.texParameteri(gl.TEXTURE_2D, k, v)
}

const target = (e: Engine, name: string, w: number, h: number): Target => {
  const key = `${name}-${w}-${h}`
  const got = e.targets.get(key)
  if (got) return got
  const { gl } = e
  const tex = gl.createTexture()!
  gl.bindTexture(gl.TEXTURE_2D, tex)
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null)
  flat(gl)
  const fb = gl.createFramebuffer()!
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb)
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0)
  const made = { fb, tex }
  e.targets.set(key, made)
  return made
}

const grain = (e: Engine, w: number, h: number) => {
  const key = `${w}-${h}`
  const got = e.grains.get(key)
  if (got) return got
  const data = new Float32Array(w * h)
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const a = 0.06711056 * x + 0.00583715 * y
      const b = 52.9829189 * (a - Math.floor(a))
      const c = Math.abs(Math.sin(x * 12.9898 + y * 78.233) * 43758.5453)
      data[y * w + x] = Math.floor(110 + ((b - Math.floor(b)) * 0.7 + (c - Math.floor(c)) * 0.3) * 2020)
    }
  const { gl } = e
  const tex = gl.createTexture()!
  gl.bindTexture(gl.TEXTURE_2D, tex)
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, w, h, 0, gl.RED, gl.FLOAT, data)
  flat(gl)
  e.grains.set(key, tex)
  return tex
}

const trim = (e: Engine) => {
  if (e.targets.size < 24) return
  for (const t of e.targets.values()) {
    e.gl.deleteFramebuffer(t.fb)
    e.gl.deleteTexture(t.tex)
  }
  for (const t of e.grains.values()) e.gl.deleteTexture(t)
  e.targets.clear()
  e.grains.clear()
}

export const drawDots = (ctx: CanvasRenderingContext2D, s: Shot, x = 0, y = 0) => {
  const e = open()
  if (!e) return false
  trim(e)
  const { gl } = e
  const scene = s.scene ?? "disk"
  const fine = quality.fine
  const w = s.cols * 2 * fine
  const h = s.rows * 4 * fine
  const ow = Math.round(s.cols * s.cell[0])
  const oh = Math.round(s.rows * s.cell[1])
  if (e.canvas.width < ow || e.canvas.height < oh) {
    e.canvas.width = Math.max(e.canvas.width, ow)
    e.canvas.height = Math.max(e.canvas.height, oh)
  }
  const set = (pr: Program, name: string, v: number | number[]) => {
    if (!pr.u.has(name)) pr.u.set(name, gl.getUniformLocation(pr.p, name))
    const at = pr.u.get(name) ?? null
    if (typeof v === "number") gl.uniform1f(at, v)
    else if (v.length === 2) gl.uniform2fv(at, v)
    else if (v.length === 3) gl.uniform3fv(at, v)
    else gl.uniform4fv(at, v)
  }
  const thread = s.thread ?? 0
  const one = target(e, "scene", w, h)
  const two = target(e, "dots", s.cols * 2, s.rows * 4)
  const noise = grain(e, s.cols * 2, s.rows * 4)

  const p1 = program(e, scene, PRELUDE + (scene === "disk" ? DISK : SCENES[scene]))
  gl.bindFramebuffer(gl.FRAMEBUFFER, one.fb)
  gl.viewport(0, 0, w, h)
  gl.useProgram(p1.p)
  set(p1, "uRes", [w, h])
  set(p1, "uTime", s.time)
  set(p1, "uThread", thread)
  set(p1, "uPtr", [0, s.flow ?? 0])
  set(p1, "uSeed", s.light ?? 1)
  set(p1, "uSpin", s.spin ?? 0)
  set(p1, "uSeek", s.arm ?? 1.6)
  if (s.blocks) gl.uniform1fv(gl.getUniformLocation(p1.p, "uBlock"), s.blocks)
  set(p1, "uCam", s.cam ?? [0, 0, 1, 0])
  set(p1, "uCam2", s.cam2 ?? [0, 0, 0, -1])
  set(p1, "uA", s.a ?? [0, 0, 0, 0])
  set(p1, "uB", s.b ?? [0, 0, 0, 0])
  set(p1, "uC", s.c ?? [0, 0, 0, 0])
  set(p1, "uD", s.d ?? [0, 0, 0, 0])
  gl.drawArrays(gl.TRIANGLES, 0, 3)

  const p2 = program(e, "dots", DOTS)
  gl.bindFramebuffer(gl.FRAMEBUFFER, two.fb)
  gl.viewport(0, 0, s.cols * 2, s.rows * 4)
  gl.useProgram(p2.p)
  gl.activeTexture(gl.TEXTURE1)
  gl.bindTexture(gl.TEXTURE_2D, noise)
  gl.uniform1i(gl.getUniformLocation(p2.p, "uGrain"), 1)
  gl.activeTexture(gl.TEXTURE0)
  gl.bindTexture(gl.TEXTURE_2D, one.tex)
  set(p2, "uGrid", [s.cols, s.rows])
  set(p2, "uSoft", s.soft ? 1 : 0)
  set(p2, "uFine", fine)
  gl.drawArrays(gl.TRIANGLES, 0, 3)

  const p3 = program(e, "final", FINAL)
  gl.bindFramebuffer(gl.FRAMEBUFFER, null)
  gl.viewport(0, e.canvas.height - oh, ow, oh)
  gl.enable(gl.SCISSOR_TEST)
  gl.scissor(0, e.canvas.height - oh, ow, oh)
  gl.clearColor(0, 0, 0, 0)
  gl.clear(gl.COLOR_BUFFER_BIT)
  gl.useProgram(p3.p)
  gl.bindTexture(gl.TEXTURE_2D, two.tex)
  set(p3, "uGrid", [s.cols, s.rows])
  set(p3, "uCell", s.cell)
  set(p3, "uOut", [ow, e.canvas.height])
  set(p3, "uRadius", s.radius ?? 0.46)
  set(p3, "uRed", RED)
  set(p3, "uDim", s.dim ?? 1)
  gl.drawArrays(gl.TRIANGLES, 0, 3)
  gl.disable(gl.SCISSOR_TEST)

  ctx.drawImage(e.canvas, 0, 0, ow, oh, x, y, ow, oh)
  return true
}
