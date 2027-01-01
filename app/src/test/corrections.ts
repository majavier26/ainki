import type { Correction, CorrectionItem } from '../domain/correction'
import type { LearnerMessage } from '../domain/conversation'

/** "Yo quiero que visito Kioto y Tokio." and its correction, as the server would send it */
export const YO_QUIERO = 'Yo quiero que visito Kioto y Tokio.'

export const yoQuieroItems: CorrectionItem[] = [
  {
    operation: 'unnecessary',
    start: 0,
    end: 2,
    betterStart: 0,
    betterEnd: 0,
    original: 'Yo',
    replacement: '',
    mistakeType: 'naturalness',
    topic: 'Subject pronouns',
    rule: 'Leave out a subject pronoun the verb already shows',
    note: 'You don’t need "Yo": "quiero" already shows who wants.',
  },
  {
    operation: 'replaced',
    start: 10,
    end: 20,
    betterStart: 7,
    betterEnd: 14,
    original: 'que visito',
    replacement: 'visitar',
    mistakeType: 'form',
    topic: 'Subjunctive triggers',
    rule: 'After querer with the same subject, use the infinitive, not que + verb',
    note: 'After "quiero", use the infinitive "visitar".',
  },
]

export const yoQuieroCorrection = (extra: Partial<Correction> = {}): Correction => ({
  better: 'Quiero visitar Kioto y Tokio.',
  items: yoQuieroItems,
  explained: false,
  ...extra,
})

export const learner = (correction: Correction | null, body = YO_QUIERO): LearnerMessage => ({
  id: '00000000-0000-4000-8000-00000000e001',
  role: 'learner',
  body,
  sentAt: new Date('2027-01-01T09:00:00Z'),
  gloss: { status: 'none' },
  correction,
})
