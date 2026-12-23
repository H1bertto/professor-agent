import { app } from 'electron'
import type { Answer, AskResult, VoiceStatusView } from '../shared/api'
import type { AvatarChoice } from '../shared/avatar'
import type { ProviderConfig, VoiceConfig } from '../shared/core-protocol'

// A scripted conversation, to show the app or record a video without an AI provider. The core
// answers from its own script (core/src/professor_core/demo.py), and everything else is the real
// app. Packaged builds ignore it.
//
// - `npm run demo` also types the student's questions, one after the other.
// - `npm run demo:voice` leaves the questions to you, by voice or typed.

export type DemoMode = 'typed' | 'voice'

export function demoMode(argv = process.argv): DemoMode | null {
  if (app.isPackaged) return null
  if (argv.includes('--demo=voice')) return 'voice'
  return argv.includes('--demo') ? 'typed' : null
}

/** The core's `/demo` address, from the address of its WebSocket. */
export function demoUrl(socketUrl: string): string {
  return socketUrl.replace(/^ws:/, 'http:').replace(/\/ws$/, '/demo')
}

export function demoProvider(socketUrl: string): ProviderConfig {
  return {
    kind: 'openai-compatible',
    // The core calls itself, so this is its own address.
    baseUrl: `${demoUrl(socketUrl)}/v1`,
    model: 'demo',
    apiKey: 'demo'
  }
}

// The demo always looks and sounds the same, whatever the settings say: Professora, with Dora's
// voice in Portuguese and a native voice in English. PROFESSOR_AVATAR still picks another avatar.
export const DEMO_AVATAR: AvatarChoice = { kind: 'vrm', id: 'builtin:professora' }
export const DEMO_TEACHER_NAME = 'Professora'
export const DEMO_VOICE: VoiceConfig = {
  enabled: true,
  speakAnswers: true,
  spokenLanguage: 'auto',
  englishVoice: 'native',
  teacherVoice: 'dora',
  nativeVoice: 'heart'
}

export async function loadQuestions(
  socketUrl: string,
  request: typeof fetch = fetch
): Promise<string[]> {
  const response = await request(`${demoUrl(socketUrl)}/script`)
  if (!response.ok) throw new Error('This core has no demo. Update it and start it again.')
  const { questions } = (await response.json()) as { questions?: unknown }
  if (!Array.isArray(questions) || !questions.every((item) => typeof item === 'string')) {
    throw new Error('The core sent a demo script this app does not understand.')
  }
  return questions
}

export interface DemoEvents {
  loadQuestions(): Promise<string[]>
  /** Shows this text in the question box, or closes the box with `null`. */
  type(text: string | null): void
  ask(question: string): AskResult
  log(text: string): void
}

/** Time to start the screen recorder after the voice is ready. */
export const START_DELAY_MS = 5000
export const KEY_MS = 45
/** How long the typed question stays in the box before it goes out. */
export const SEND_DELAY_MS = 600
/** The pause between the end of an answer and the next question. */
export const NEXT_DELAY_MS = 1500
/** Without speech, the viewer needs time to read the answer. */
export const READ_MS_PER_CHARACTER = 55
/** The text can end before its speech starts. After this long, there is no speech coming. */
export const SPEECH_WAIT_MS = 10_000

/** Types each question of the script once the answer before it was heard. */
export class DemoStudent {
  private questions: string[] = []
  private next = 0
  private started = false
  private speaks = false
  /** An answer is on its way, so its end leads to the next question. */
  private waiting = false
  private timer: ReturnType<typeof setTimeout> | undefined

  constructor(private readonly events: DemoEvents) {}

  /** Starts once the voice is ready, or without voice when this computer cannot run it. */
  voiceStatus({ state, message }: VoiceStatusView): void {
    if (this.started || !['ready', 'unavailable', 'error'].includes(state)) return
    this.started = true
    this.speaks = state === 'ready'
    if (!this.speaks) this.events.log(`Demo without voice: ${message ?? state}`)
    this.events.log(`The demo starts in ${START_DELAY_MS / 1000} seconds.`)
    this.timer = setTimeout(() => void this.start(), START_DELAY_MS)
  }

  answer(answer: Answer): void {
    if (!this.waiting) return
    if (answer.status === 'error' || answer.status === 'cancelled') {
      this.waiting = false
      clearTimeout(this.timer)
      this.events.log(`The demo stopped: ${answer.error ?? 'the answer was cancelled'}`)
      return
    }
    if (answer.status !== 'complete') return
    clearTimeout(this.timer)
    if (answer.speech === 'playing') return
    if (answer.speech === 'done') return this.continueIn(NEXT_DELAY_MS)
    const characters = answer.segments.reduce((sum, segment) => sum + segment.text.length, 0)
    this.continueIn(this.speaks ? SPEECH_WAIT_MS : characters * READ_MS_PER_CHARACTER)
  }

  stop(): void {
    clearTimeout(this.timer)
    this.waiting = false
  }

  private async start(): Promise<void> {
    try {
      this.questions = await this.events.loadQuestions()
    } catch (error) {
      this.events.log(error instanceof Error ? error.message : String(error))
      return
    }
    this.typeNext()
  }

  private continueIn(delayMs: number): void {
    this.timer = setTimeout(() => {
      this.waiting = false
      this.typeNext()
    }, delayMs)
  }

  private typeNext(): void {
    const question = this.questions[this.next]
    if (question === undefined) {
      this.events.log('The demo ended. Run it again for another take.')
      return
    }
    this.next += 1
    this.typeFrom([...question], 1)
  }

  private typeFrom(characters: string[], count: number): void {
    this.events.type(characters.slice(0, count).join(''))
    this.timer = setTimeout(
      () => {
        if (count < characters.length) this.typeFrom(characters, count + 1)
        else this.send(characters.join(''))
      },
      count < characters.length ? KEY_MS : SEND_DELAY_MS
    )
  }

  private send(question: string): void {
    this.events.type(null)
    this.waiting = true
    const result = this.events.ask(question)
    if (result.ok) return
    this.waiting = false
    this.events.log(`The demo stopped: ${result.message}`)
  }
}
