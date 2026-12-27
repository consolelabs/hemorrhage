const LETTERS: Record<string, string> = {
  drop: "....##....|...####...|..######..|.########.|##########|##########|.########.|...####...",
  H: "###..###|###..###|###..###|########|###..###|###..###|###..###|###..###",
  E: "#######|###....|###....|######.|###....|###....|###....|#######",
  M: "###.....###|####...####|#####.#####|###########|###.###.###|###..#..###|###.....###|###.....###",
  O: ".######.|###..###|###..###|###..###|###..###|###..###|###..###|.######.",
  R: "#######.|###..###|###..###|###..###|#######.|###.###.|###..###|###..###",
  A: "..####..|..####..|.##..##.|.##..##.|.##..##.|########|###..###|###..###",
  G: ".######.|###..###|###.....|###.....|###.####|###..###|###..###|.######.",
}

const built = (() => {
  let x = 0
  let d = ""
  const feet: number[] = []
  ;["drop", ..."HEMORRHAGE"].forEach((part, k) => {
    const rows = LETTERS[part].split("|")
    rows.forEach((row, y) => {
      for (const run of row.matchAll(/#+/g)) d += `M${x + run.index} ${y * 2}h${run[0].length}v2h-${run[0].length}z`
      if (y === 7) [...row].forEach((ch, i) => ch === "#" && feet.push(x + i))
    })
    x += rows[0].length + (k === 0 ? 3 : 1)
  })
  return { d, feet, width: x - 1 }
})()

export const mark = { width: built.width, feet: built.feet }

export function Wordmark({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox={`0 0 ${built.width} 16`} fill="currentColor" shapeRendering="crispEdges" aria-hidden="true">
      <path d={built.d} />
    </svg>
  )
}
