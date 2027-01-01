import { useMediaQuery } from '@mantine/hooks'
import { DESKTOP_QUERY } from '../styles/breakpoints'

/**
 * True from 1024px. Only for a component that must render differently at the two sizes; layout
 * that only looks different belongs in CSS with $desktop. Read on the first render, so a laptop
 * never flashes the phone layout.
 */
export const useIsDesktop = (): boolean =>
  useMediaQuery(DESKTOP_QUERY, undefined, { getInitialValueInEffect: false }) ?? false
