import { useState, type FormEvent } from 'react'
import { sendMessage } from '../api'
import ErrorMessage from './ErrorMessage'

// onFinished: tells the parent that the coach may have changed today's tasks.
function ChatBox({ onFinished }: { onFinished: () => void }) {
  const [message, setMessage] = useState('')
  const [reply, setReply] = useState('')
  const [error, setError] = useState('')
  const [waiting, setWaiting] = useState(false)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault() // without this, the browser reloads the page
    setWaiting(true)
    setReply('')
    setError('')

    try {
      setReply(await sendMessage(message))
      setMessage('')
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Something went wrong.')
    } finally {
      setWaiting(false)
      onFinished() // even after an error: some tasks may already be saved
    }
  }

  const nothingYet = !waiting && !reply && !error

  return (
    <section className="chat">
      <h2>Coach</h2>
      <div role="status">
        {nothingYet && <p>Tell me how much time you have, and I will plan your day.</p>}
        {waiting && <p>The coach is thinking...</p>}
        {reply && <p className="reply">{reply}</p>}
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
