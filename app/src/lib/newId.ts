import { v4 } from 'uuid'

/**
 * A new message id, made in the browser so a double tap or a Retry can't save a message twice.
 * `crypto.randomUUID()` exists only on HTTPS or localhost; on the phone over the LAN
 * (`http://192.168…`) it's undefined, so fall back to the uuid package.
 */
export const newId = (): string =>
  typeof globalThis.crypto?.randomUUID === 'function' ? globalThis.crypto.randomUUID() : v4()
