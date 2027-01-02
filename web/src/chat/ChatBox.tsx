import { useEffect, useRef, useState, type CSSProperties, type FormEvent } from 'react'
import { sendMessage } from '../api'
import type { ChatMessage } from '../types'
import ErrorMessage from '../shared/ErrorMessage'
import Message from './Message'
import ResizeHandle from './ResizeHandle'
import Thinking from './Thinking'

// onFinished: tells the parent that the coach may have changed today's tasks.
function ChatBox({ onFinished }: { onFinished: () => void }) {
  const [message, setMessage] = useState('')
  const [history, setHistory] = useState<ChatMessage[]>([]) // lost when the page is refreshed
  const [error, setError] = useState('')
  const [waiting, setWaiting] = useState(false)
  const [width, setWidth] = useState(320) // in pixels, only used on a large screen
  const historyBox = useRef<HTMLDivElement>(null) // the element on the page, to scroll it

  // After each new message, scroll down to show it.
  useEffect(() => {
    const box = historyBox.current
    if (box) box.scrollTop = box.scrollHeight
  }, [history, waiting])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault() // without this, the browser reloads the page
    const question: ChatMessage = { role: 'user', content: message }
    setHistory([...history, question]) // show it now, before the reply
    setMessage('')
    setWaiting(true)
    setError('')

    try {
      const reply = await sendMessage(message, history)
      setHistory([...history, question, { role: 'assistant', content: reply }])
    } catch (error) {
      // Put everything back as before, so the user can send it again.
      setHistory(history)
      setMessage(message)
      setError(error instanceof Error ? error.message : 'Something went wrong.')
    } finally {
      setWaiting(false)
      onFinished() // even after an error: some tasks may already be saved
    }
  }

  const nothingYet = !waiting && history.length === 0 && !error

  return (
    <section className="chat" style={{ '--chat-width': `${width}px` } as CSSProperties}>
      <ResizeHandle width={width} onResize={setWidth} />
      <h2>Coach</h2>
      <div className="history" role="log" ref={historyBox}>
        {nothingYet && <p>Tell me how much time you have, and I will plan your day.</p>}
        {history.map((message, index) => (
          <Message key={index} message={message} />
        ))}
        {waiting && <Thinking />}
      </div>
      {error && <ErrorMessage text={error} />}
      <form onSubmit={handleSubmit}>
        <input
          aria-label="Message to the coach"
          placeholder="I have 45 minutes"
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          disabled={waiting}
        />
        <button className="primary" disabled={waiting || message.trim() === ''}>Send</button>
      </form>
    </section>
  )
}

export default ChatBox
