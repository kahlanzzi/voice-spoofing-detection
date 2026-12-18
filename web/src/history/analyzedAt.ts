import { utcOffsetLabel } from '../time/utcOffset'

// Format each stored timestamp in the browser's zone. The optional timestamp on
// timeZoneLabel keeps a historical record's offset correct across DST changes.
const CELL = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })

const OFFSET = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', timeZoneName: 'longOffset' })

export function formatAnalyzedAt(iso: string): string {
  return CELL.format(new Date(iso))
}

export function timeZoneLabel(iso?: string): string {
  const offset = OFFSET.formatToParts(iso ? new Date(iso) : new Date()).find((part) => part.type === 'timeZoneName')?.value
  return offset ? utcOffsetLabel(offset) : 'local time'
}
