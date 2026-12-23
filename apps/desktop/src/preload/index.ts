import { contextBridge, ipcRenderer, type IpcRendererEvent } from 'electron'
import { IpcChannel, type ProfessorApi } from '../shared/api'

/** Listens to one channel from the main process, hiding the Electron event from the renderer. */
function subscribe<T>(channel: string, listener: (payload: T) => void): () => void {
  const handler = (_event: IpcRendererEvent, payload: T): void => listener(payload)
  ipcRenderer.on(channel, handler)
  return () => ipcRenderer.off(channel, handler)
}

// The renderer gets only this small API, never raw ipcRenderer or Node.
const api: ProfessorApi = {
  settings: {
    get: () => ipcRenderer.invoke(IpcChannel.settingsGet),
    save: (form) => ipcRenderer.invoke(IpcChannel.settingsSave, form),
    testProvider: (provider) => ipcRenderer.invoke(IpcChannel.settingsTestProvider, provider),
    getCoreStatus: () => ipcRenderer.invoke(IpcChannel.coreStatus),
    onCoreStatus: (listener) => subscribe(IpcChannel.coreStatusChanged, listener),
    getVoiceStatus: () => ipcRenderer.invoke(IpcChannel.voiceStatus),
    onVoiceStatus: (listener) => subscribe(IpcChannel.voiceStatusChanged, listener),
    getAvatars: () => ipcRenderer.invoke(IpcChannel.settingsAvatars),
    onAvatars: (listener) => subscribe(IpcChannel.settingsAvatarsChanged, listener),
    selectAvatar: (id) => ipcRenderer.invoke(IpcChannel.settingsSelectAvatar, id),
    importAvatar: (kind) => ipcRenderer.invoke(IpcChannel.settingsImportAvatar, kind)
  },
  overlay: {
    getAvatar: () => ipcRenderer.invoke(IpcChannel.avatarGet),
    ready: () => ipcRenderer.send(IpcChannel.overlayReady),
    onAvatarChanged: (listener) => subscribe(IpcChannel.avatarChanged, listener),
    onCursor: (listener) => subscribe(IpcChannel.overlayCursor, listener),
    onPose: (listener) => subscribe(IpcChannel.overlayPose, listener),
    setInteractive: (interactive) =>
      ipcRenderer.send(IpcChannel.overlaySetInteractive, interactive),
    startDrag: () => ipcRenderer.send(IpcChannel.overlayDragStart),
    endDrag: () => ipcRenderer.send(IpcChannel.overlayDragEnd),
    resize: (steps) => ipcRenderer.send(IpcChannel.overlayResize, steps),
    click: () => ipcRenderer.send(IpcChannel.overlayClick),
    onMicrophone: (listener) => subscribe(IpcChannel.overlayMicrophone, listener),
    sendMicrophoneAudio: (pcm) => ipcRenderer.send(IpcChannel.overlayMicrophoneAudio, pcm),
    microphoneFailed: (message) => ipcRenderer.send(IpcChannel.overlayMicrophoneFailed, message),
    onSpeech: (listener) => subscribe(IpcChannel.overlaySpeech, listener),
    reportSpeech: (report) => ipcRenderer.send(IpcChannel.overlaySpeechReport, report),
    onConversation: (listener) => subscribe(IpcChannel.overlayConversation, listener)
  },
  ask: {
    ask: (text) => ipcRenderer.invoke(IpcChannel.askSubmit, text),
    close: () => ipcRenderer.send(IpcChannel.askClose),
    onOpened: (listener) => subscribe(IpcChannel.askOpened, listener),
    onTyping: (listener) => subscribe(IpcChannel.askTyping, listener),
    onVoice: (listener) => subscribe(IpcChannel.askVoice, listener)
  },
  bubble: {
    onAnswer: (listener) => subscribe(IpcChannel.bubbleAnswer, listener),
    cancel: () => ipcRenderer.send(IpcChannel.bubbleCancel),
    dismiss: () => ipcRenderer.send(IpcChannel.bubbleDismiss),
    resize: (height) => ipcRenderer.send(IpcChannel.bubbleResize, height)
  }
}

contextBridge.exposeInMainWorld('professor', api)
