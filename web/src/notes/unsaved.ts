// Only dirty flags, never note text. All drafts stay inside the editor component.
const dirtyEditors = new Set<symbol>()
export function setNoteDirty(editor: symbol, dirty: boolean): void {
  if (dirty) dirtyEditors.add(editor)
  else dirtyEditors.delete(editor)
}
export function hasUnsavedNotes(): boolean { return dirtyEditors.size > 0 }
export function confirmLeaveNotes(): boolean {
  if (!hasUnsavedNotes()) return true
  if (!window.confirm('Leave without saving the analyst note? Unsaved changes will be lost.')) return false
  dirtyEditors.clear()
  return true
}
