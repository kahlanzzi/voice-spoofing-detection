// Display mapping only. The client never computes a verdict from these positions.
export function boardPosition(p: number, lower: number, threshold: number, upper: number): number {
  const points = [[0, 0], [lower, 25], [threshold, 50], [upper, 75], [1, 100]] as const
  for (let i = 1; i < points.length; i += 1) {
    const [right, end] = points[i]!
    const [left, start] = points[i - 1]!
    if (p <= right && right > left) return start + (p - left) / (right - left) * (end - start)
  }
  return 100
}
