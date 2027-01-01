import type { Note } from '../../domain/note'
import type { NoteRow } from '../schemas/note'

export const toNote = (row: NoteRow): Note => ({
  id: row.id,
  front: row.front,
  back: row.back,
  reading: row.reading ?? null,
})
