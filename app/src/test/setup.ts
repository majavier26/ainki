import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'
// jsdom lacks matchMedia, and Mantine uses it. This installs a fake; every test starts phone-sized
import { resetViewport } from './viewport'

afterEach(() => {
  cleanup()
  resetViewport()
})

class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
window.ResizeObserver = ResizeObserverStub
