// Trace the in-place writes from algorithm-practice/array/283.移动零.ts.
export function moveZeroes(initial) {
  const nums = initial.slice(),
    frames = []
  let j = 0,
    c = 0
  function record(note, line) {
    frames.push({ values: nums.slice(), c, j, note, line })
  }
  record('读和写都从第一格开始。', 0)
  if (nums.length < 2) return frames
  while (c < nums.length) {
    const value = nums[c],
      dest = j
    if (value !== 0) nums[j++] = nums[c]
    c++
    record(
      value === 0
        ? '第 ' + c + ' 格是空位，读指针前进。'
        : dest === c - 1
          ? '第 ' + c + ' 格已在正确位置，两个指针一起前进。'
          : '把第 ' + c + ' 格写进第 ' + (dest + 1) + ' 格，原位暂时保留。',
      value === 0 ? 2 : 3
    )
  }
  while (j < nums.length) {
    nums[j++] = 0
    record('将第 ' + j + ' 格清零。', 6)
  }
  return frames
}
