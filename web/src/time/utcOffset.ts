// Intl uses GMT for offsets in en-GB. Display the same offset with a UTC label.
export function utcOffsetLabel(offset: string): string {
  if (offset === 'GMT' || offset === 'UTC') return 'UTC+00:00'
  const match = /^(?:GMT|UTC)([+-])(\d{1,2})(?::(\d{2}))?$/.exec(offset)
  return match ? `UTC${match[1]}${match[2]!.padStart(2, '0')}:${match[3] ?? '00'}` : offset
}
