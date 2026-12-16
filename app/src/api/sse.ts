import { z } from 'zod'

/** One server-sent event, as it came off the wire. */
export type RawEvent = { event: string; data: string }

/**
 * Reads server-sent events from a response body. An event ends at a blank line, and can arrive
 * cut across chunks: it's yielded once, whole. Comments and fields other than `event` and
 * `data` are skipped.
 */
export async function* readEvents(stream: ReadableStream<Uint8Array>): AsyncIterable<RawEvent> {
  // TypeScript types the decoder's input as any BufferSource, which a byte stream's pipeThrough
  // won't accept, though bytes are exactly what it decodes
  const decoder = new TextDecoderStream() as TransformStream<Uint8Array, string>
  const reader = stream.pipeThrough(decoder).getReader()
  let buffer = ''
  try {
    for (;;) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += value.replace(/\r\n?/g, '\n')
      let end = buffer.indexOf('\n\n')
      while (end !== -1) {
        const block = buffer.slice(0, end)
        buffer = buffer.slice(end + 2)
        const parsed = parseBlock(block)
        if (parsed) yield parsed
        end = buffer.indexOf('\n\n')
      }
    }
  } finally {
    reader.releaseLock()
  }
}

const parseBlock = (block: string): RawEvent | null => {
  let event = 'message'
  const data: string[] = []
  for (const line of block.split('\n')) {
    const colon = line.indexOf(':')
    if (colon === 0) continue // a comment
    const field = colon === -1 ? line : line.slice(0, colon)
    const value = colon === -1 ? '' : line.slice(colon + 1).replace(/^ /, '')
    if (field === 'event') event = value
    else if (field === 'data') data.push(value)
  }
  return data.length === 0 ? null : { event, data: data.join('\n') }
}

/** Parses JSON text into `unknown`, as a Zod step, so a schema can check what comes out. */
const jsonText = z.string().transform((text, ctx): unknown => {
  try {
    return JSON.parse(text) as unknown
  } catch {
    ctx.addIssue({ code: 'custom', message: 'Not JSON' })
    return z.NEVER
  }
})

const deltaData = jsonText.pipe(z.string())
const doneData = jsonText.pipe(z.object({ id: z.uuid() }))
const errorData = jsonText.pipe(z.object({ detail: z.string() }))

/** The reply stream's three events (see S1-01's spec). */
export type ReplyEvent =
  | { kind: 'delta'; text: string }
  | { kind: 'done'; partnerId: string }
  | { kind: 'error'; detail: string }

/** Checks one raw event against the reply stream's schemas. Unknown events are dropped. */
export const toReplyEvent = (raw: RawEvent): ReplyEvent | null => {
  switch (raw.event) {
    case 'delta':
      return { kind: 'delta', text: deltaData.parse(raw.data) }
    case 'done':
      return { kind: 'done', partnerId: doneData.parse(raw.data).id }
    case 'error':
      return { kind: 'error', detail: errorData.parse(raw.data).detail }
    default:
      return null
  }
}
