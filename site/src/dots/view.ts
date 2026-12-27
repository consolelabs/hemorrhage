export type Eye = { w: number; h: number; x: number; y: number; zoom: number; yaw: number; tip: number; lift: number }
type P3 = [number, number, number]

const turn = (x: number, y: number, a: number): [number, number] => {
  const c = Math.cos(a)
  const s = Math.sin(a)
  return [c * x - s * y, s * x + c * y]
}

export const project = (v: Eye, x: number, y: number, z: number): [number, number] => {
  const [cx, z1] = turn(x, z, -v.yaw)
  const [cy, cz] = turn(y - v.lift, z1, -v.tip)
  const f = (2.4 / (cz + 9)) * v.zoom
  const m = Math.min(v.w, v.h)
  return [v.w / 2 + (cx * f + v.x) * m, v.h / 2 - (cy * f + v.y) * m]
}

export const wall = (v: Eye, px: number, py: number): [number, number] => {
  const m = Math.min(v.w, v.h)
  const q = [((px - v.w / 2) / m - v.x) / v.zoom, ((v.h / 2 - py) / m - v.y) / v.zoom]
  const swing = ([x, y, z]: P3): P3 => {
    const [y1, z1] = turn(y, z, v.tip)
    const [x1, z2] = turn(x, z1, v.yaw)
    return [x1, y1, z2]
  }
  const o = swing([0, 0, -9])
  const d = swing([q[0], q[1], 2.4])
  const s = -o[2] / d[2]
  return [o[0] + d[0] * s, o[1] + d[1] * s + v.lift]
}
