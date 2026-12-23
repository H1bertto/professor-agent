import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('electron', () => ({ app: { isPackaged: false } }))

import type { Answer } from '../shared/api'
import { findBuiltinAvatar } from './avatar-library'
import {
  DEMO_AVATAR,
  demoMode,
  demoProvider,
  DemoStudent,
  demoUrl,
  loadQuestions,
  NEXT_DELAY_MS,
  SPEECH_WAIT_MS,
  START_DELAY_MS
} from './demo'

const SOCKET = 'ws://127.0.0.1:8765/ws'
const READY = { state: 'ready', progress: null, message: null } as const

function answer(changes: Partial<Answer>): Answer {
  return {
    id: 'a',
    question: 'Oi',
    segments: [{ text: 'Claro!', lang: null }],
    status: 'complete',
    error: null,
    speech: 'done',
    speechParts: [],
    speakingIndex: null,
    ...changes
  }
}

describe('demo options', () => {
  it('reads the mode from the command line', () => {
    expect(demoMode(['electron', '.', '--demo'])).toBe('typed')
    expect(demoMode(['electron', '.', '--demo=voice'])).toBe('voice')
    expect(demoMode(['electron', '.'])).toBeNull()
  })

  it('points the core at its own demo', () => {
    expect(demoUrl(SOCKET)).toBe('http://127.0.0.1:8765/demo')
    expect(demoProvider(SOCKET).baseUrl).toBe('http://127.0.0.1:8765/demo/v1')
  })

  it('shows an avatar the app has', () => {
    expect(findBuiltinAvatar(DEMO_AVATAR.id)).toEqual(DEMO_AVATAR)
  })

  it('explains an older core, and refuses a script it does not understand', async () => {
    const reply = (body: unknown, status = 200): typeof fetch =>
      vi.fn(async () => new Response(JSON.stringify(body), { status }))
    expect(await loadQuestions(SOCKET, reply({ questions: ['Oi'] }))).toEqual(['Oi'])
    await expect(loadQuestions(SOCKET, reply({}, 404))).rejects.toThrow('Update it')
    await expect(loadQuestions(SOCKET, reply({ questions: [1] }))).rejects.toThrow('understand')
  })
})

describe('DemoStudent', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  function setup(questions = ['Oi', 'Tchau']): {
    student: DemoStudent
    typed: (string | null)[]
    asked: string[]
    logs: string[]
  } {
    const typed: (string | null)[] = []
    const asked: string[] = []
    const logs: string[] = []
    const student = new DemoStudent({
      loadQuestions: async () => questions,
      type: (text) => typed.push(text),
      ask: (question) => {
        asked.push(question)
        return { ok: true }
      },
      log: (text) => logs.push(text)
    })
    return { student, typed, asked, logs }
  }

  it('waits for the voice, then types the question letter by letter and sends it', async () => {
    const { student, typed, asked } = setup()
    student.voiceStatus({ ...READY, state: 'loading' })
    await vi.advanceTimersByTimeAsync(START_DELAY_MS * 2)
    expect(typed).toEqual([])

    student.voiceStatus(READY)
    student.voiceStatus(READY)
    await vi.advanceTimersByTimeAsync(START_DELAY_MS + 2000)
    expect(typed).toEqual(['O', 'Oi', null])
    expect(asked).toEqual(['Oi'])
  })

  it('asks the next question only after the answer was heard', async () => {
    const { student, asked, logs } = setup()
    student.voiceStatus(READY)
    await vi.advanceTimersByTimeAsync(START_DELAY_MS + 2000)

    // The text can be complete before the speech starts, and while it plays.
    student.answer(answer({ speech: 'none' }))
    await vi.advanceTimersByTimeAsync(SPEECH_WAIT_MS / 2)
    student.answer(answer({ speech: 'playing' }))
    await vi.advanceTimersByTimeAsync(60_000)
    expect(asked).toEqual(['Oi'])

    student.answer(answer({ speech: 'done' }))
    await vi.advanceTimersByTimeAsync(NEXT_DELAY_MS + 2000)
    expect(asked).toEqual(['Oi', 'Tchau'])

    student.answer(answer({ id: 'b' }))
    await vi.advanceTimersByTimeAsync(NEXT_DELAY_MS + 2000)
    expect(asked).toHaveLength(2)
    expect(logs.at(-1)).toContain('ended')
  })

  it('goes on without voice when this computer cannot run it', async () => {
    const { student, asked } = setup()
    student.voiceStatus({ state: 'unavailable', progress: null, message: 'No card.' })
    await vi.advanceTimersByTimeAsync(START_DELAY_MS + 2000)
    student.answer(answer({ speech: 'none' }))
    await vi.advanceTimersByTimeAsync(3000)
    expect(asked).toEqual(['Oi', 'Tchau'])
  })

  it('stops when an answer fails', async () => {
    const { student, asked, logs } = setup()
    student.voiceStatus(READY)
    await vi.advanceTimersByTimeAsync(START_DELAY_MS + 2000)
    student.answer(answer({ status: 'error', error: 'Offline.' }))
    await vi.advanceTimersByTimeAsync(60_000)
    expect(asked).toEqual(['Oi'])
    expect(logs.at(-1)).toContain('Offline.')
  })
})
