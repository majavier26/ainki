import { describe, expect, it } from 'vitest'
import { streamOf } from '../test/streams'
import { readEvents, toReplyEvent, type RawEvent } from './sse'

const collect = async (stream: ReadableStream<Uint8Array>): Promise<RawEvent[]> => {
  const events: RawEvent[] = []
  for await (const event of readEvents(stream)) events.push(event)
  return events
}

describe('readEvents', () => {
  it('yields an event cut across chunks once, whole', async () => {
    const events = await collect(
      streamOf('event: del', 'ta\ndata: "¡Qu', 'é"\n', '\nevent: done\ndata: {"id": "x"}\n\n'),
    )

    expect(events).toEqual([
      { event: 'delta', data: '"¡Qué"' },
      { event: 'done', data: '{"id": "x"}' },
    ])
  })

  it('handles a character cut across chunks, CRLF line ends and comments', async () => {
    const bytes = new TextEncoder().encode('event: delta\r\ndata: "ñ"\r\n\r\n')
    const cut = bytes.indexOf(0xc3) + 1 // inside the two bytes of ñ
    const stream = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(new TextEncoder().encode(': keep-alive\n\n'))
        controller.enqueue(bytes.slice(0, cut))
        controller.enqueue(bytes.slice(cut))
        controller.close()
      },
    })

    expect(await collect(stream)).toEqual([{ event: 'delta', data: '"ñ"' }])
  })
})

describe('toReplyEvent', () => {
  it('parses each event with its schema', () => {
    expect(toReplyEvent({ event: 'delta', data: '"Hola"' })).toEqual({
      kind: 'delta',
      text: 'Hola',
    })
    const id = '00000000-0000-4000-8000-00000000d001'
    expect(toReplyEvent({ event: 'done', data: JSON.stringify({ id }) })).toEqual({
      kind: 'done',
      partnerId: id,
    })
    expect(toReplyEvent({ event: 'error', data: '{"detail": "No"}' })).toEqual({
      kind: 'error',
      detail: 'No',
    })
  })

  it('throws on data that breaks the schema', () => {
    expect(() => toReplyEvent({ event: 'delta', data: '{"text": 1}' })).toThrow()
    expect(() => toReplyEvent({ event: 'done', data: 'not json' })).toThrow()
  })
})
