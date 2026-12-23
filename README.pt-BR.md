# Professor Agent

Um professor de estudos local e open source que fica na sua área de trabalho. Ele aparece como um avatar 2D ou 3D por cima dos seus apps, e você conversa com ele por voz para aprender um idioma ou qualquer outro assunto.

[Read in English](README.md)

> **Status:** a base está pronta para usar no Windows. O avatar, o chat por texto com o seu próprio provedor de IA, a voz e o modo conversa já funcionam. O app roda a partir do código, em dois terminais: veja [Como rodar](#como-rodar). As aulas com memória vêm a seguir, no [roadmap](docs/roadmap.md).

## Por que mais um avatar com IA?

A maioria dos projetos open source de avatar com IA é de companhia. O Professor Agent foi feito para ensinar. A meta é um professor que saiba o seu nível, corrija sem travar a conversa, escreva numa lousa quando só a voz não basta e lembre o que você estudou da última vez. Hoje você já conversa com ele sobre qualquer assunto, e o [roadmap](docs/roadmap.md) mostra o que vem depois.

## O que já funciona

- **Avatar sobreposto.** Um personagem VRM (3D) ou estilo PNGTuber (2D) por cima de qualquer app. O clique passa por tudo, menos pelo avatar. Escolha um dos oito professores que vêm com o app, como o Hoot, a coruja mascote, ou traga o seu do VRoid Studio ([avatares](docs/avatars.md)).
- **Conversa por voz** em português e inglês, e dá para interromper a qualquer momento. O professor fala os dois idiomas com a mesma voz, feminina ou masculina ([vozes](docs/voices.md)).
- **Use o seu provedor de IA.** OpenAI, Anthropic, Google Gemini, OpenRouter, Groq e outras APIs compatíveis com OpenAI.
- **Voz local.** O reconhecimento e a síntese de fala rodam no seu computador. Por enquanto, precisa de uma placa de vídeo NVIDIA. Sem ela, você ainda pode digitar as perguntas.
- **Uma demo sem chave de API.** `npm run demo` mostra uma conversa roteirizada, com o avatar e a voz de verdade ([mais](apps/desktop/README.md#demo)).

## Planejado

- **Prática de idiomas.** Conversas de imersão, correções em cartões ao lado e respostas no seu nível (CEFR A1 a C2).
- **Modo tutor para qualquer assunto**, com uma lousa para anotações, fórmulas e código.
- **Memória de progresso** guardada no seu computador: sessões, vocabulário novo e erros que se repetem.
- **LLMs locais**, como Ollama e LM Studio.
- **Um instalador para Windows**, para quem não usa terminal.

## Como funciona

Dois processos rodam na sua máquina:

| Parte | Stack | Papel |
|---|---|---|
| [`apps/desktop`](apps/desktop) | Electron, React, TypeScript | Janela sobreposta, avatar, microfone, configurações |
| [`core`](core) | Python, FastAPI, Pipecat | Pipeline de voz: detecção de fala, fala para texto, LLM, texto para fala |

Eles conversam por WebSocket em `localhost`. Os motivos dessas escolhas estão no [ADR 0001](docs/adr/0001-architecture-and-stack.md).

## Privacidade

Seu áudio e suas transcrições ficam no seu computador. O único dado que sai dele é o que vai para o provedor de IA que você configurou, com a sua própria chave.

## Como rodar

Você precisa do [Git](https://git-scm.com), do [Node.js](https://nodejs.org) 22.12 ou mais novo e do [uv](https://docs.astral.sh/uv/), que instala a versão certa do Python. O app tem duas partes, então use dois terminais.

```bash
git clone https://github.com/H1bertto/professor-agent.git
cd professor-agent
```

Abra os dois terminais nessa pasta.

```bash
# Terminal 1: o core em Python
cd core
uv sync --extra voice   # sem placa de vídeo NVIDIA, só `uv sync`
uv run professor-core
```

```bash
# Terminal 2: o app
cd apps/desktop
npm install
npm run dev             # ou `npm run demo`, para ver sem chave de API
```

Depois abra **Settings and credits** no menu da bandeja e coloque a chave do seu provedor de IA. Para conversar por voz, ligue a voz na mesma janela. Na primeira vez, o core baixa cerca de 2,4 GB de modelos de fala.

O Windows é a primeira plataforma. Linux e macOS podem funcionar, mas ainda não foram testados. Com WSL, o core pode rodar dentro dele, mas o app precisa rodar no Windows.

## Como contribuir

Ideias, relatos de bugs e pull requests são bem-vindos, em português ou inglês. Comece pelo [CONTRIBUTING.md](CONTRIBUTING.md), em inglês.

## Licença

[MIT](LICENSE). Os avatares e os modelos de fala têm licenças próprias: veja os [avisos de terceiros](THIRD_PARTY_NOTICES.md).
