import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('electron', () => ({ app: { isPackaged: false } }))

import type { Answer } from '../shared/api'
import { findBuiltinAvatar } from './avatar-library'
import { wavFile } from './dev-voice'
import {
  DEMO_AVATAR,
  demoMode,
  demoProvider,
  DemoStudent,
  demoStudentVoice,
  demoUrl,
  demoVoice,
  loadQuestions,
  loadVoices,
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

  it('lets other voices be picked, and keeps its own when there is no such voice', () => {
    const log = vi.spyOn(console, 'log').mockImplementation(() => {})
    expect(demoVoice(['--demo', '--teacher=F5']).teacherVoice).toBe('f5')
    expect(demoStudentVoice(['--demo', '--student=alex'])).toBe('alex')
    expect(log).not.toHaveBeenCalled()
    expect(demoVoice(['--teacher=nobody'])).toEqual(demoVoice([]))
    expect(log).toHaveBeenCalledOnce()
    expect(demoStudentVoice([])).not.toBe(demoVoice([]).teacherVoice)
    log.mockRestore()
  })

  it('points the core at its own demo', () => {
    expect(demoUrl(SOCKET)).toBe('http://127.0.0.1:8765/demo')
    expect(demoProvider(SOCKET).baseUrl).toBe('http://127.0.0.1:8765/demo/v1')
  })

  it('shows an avatar the app has', () => {
    expect(findBuiltinAvatar(DEMO_AVATAR.id)).toEqual(DEMO_AVATAR)
  })

  it('loads the voice of every question', async () => {
    const request = vi.fn(async () => new Response(new Uint8Array([7])))
    expect(await loadVoices(SOCKET, 2, 'm1', request)).toHaveLength(2)
    expect(request).toHaveBeenLastCalledWith('http://127.0.0.1:8765/demo/questions/1.wav?voice=m1')
    const missing = vi.fn(async () => new Response(null, { status: 404 }))
    await expect(loadVoices(SOCKET, 1, 'm1', missing)).rejects.toThrow('could not say')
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

  function setup(
    questions = ['Oi', 'Tchau'],
    loadVoices: () => Promise<Uint8Array[]> = async () => []
  ): {
    said: Uint8Array[]
    student: DemoStudent
    typed: (string | null)[]
    asked: string[]
    logs: string[]
  } {
    const typed: (string | null)[] = []
    const asked: string[] = []
    const said: Uint8Array[] = []
    const logs: string[] = []
    const student = new DemoStudent({
      loadQuestions: async () => questions,
      loadVoices,
      say: (wav) => said.push(wav),
      type: (text) => typed.push(text),
      ask: (question) => {
        asked.push(question)
        return { ok: true }
      },
      log: (text) => logs.push(text)
    })
    return { student, typed, asked, said, logs }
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

  it('says each question, and types it for as long as the voice lasts', async () => {
    // Two seconds each.
    const voices = [1, 2].map((n) => wavFile(new Uint8Array(64_000).fill(n), 16_000))
    const { student, typed, asked, said } = setup(['Oi', 'Tchau'], async () => voices)
    student.voiceStatus(READY)
    await vi.advanceTimersByTimeAsync(START_DELAY_MS)
    expect(said).toEqual([voices[0]])
    await vi.advanceTimersByTimeAsync(900)
    expect(typed).toEqual(['O'])
    await vi.advanceTimersByTimeAsync(2000)
    expect(asked).toEqual(['Oi'])
  })

  it('still types the questions when they have no voice', async () => {
    const { student, asked, logs } = setup(['Oi'], async () => {
      throw new Error('No voice.')
    })
    student.voiceStatus(READY)
    await vi.advanceTimersByTimeAsync(START_DELAY_MS + 2000)
    expect(asked).toEqual(['Oi'])
    expect(logs[0]).toContain('No voice.')
  })

  it('stops for good when the app closes while the voices load', async () => {
    const { student, typed } = setup()
    student.voiceStatus(READY)
    student.stop()
    await vi.advanceTimersByTimeAsync(START_DELAY_MS + 2000)
    expect(typed).toEqual([])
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
