import { z } from 'zod'

// POST /api/notes answers the note it made (201) or the one that already existed (200)
export const noteSchema = z.strictObject({
  id: z.uuid(),
  front: z.string(),
  back: z.string(),
  reading: z.string().optional(),
})

export type NoteRow = z.infer<typeof noteSchema>
