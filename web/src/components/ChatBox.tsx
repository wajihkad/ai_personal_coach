import { useState, type FormEvent } from 'react'
import { sendMessage } from '../api'

// onFinished: tells the parent that the coach may have changed today's actions.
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
      onFinished() // even after an error: some actions may already be saved
    }
  }

  return (
    <section className="chat">
      <form onSubmit={handleSubmit}>
        <input
          aria-label="Message to the coach"
          placeholder="I have 45 min, chess and guitar please"
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          disabled={waiting}
        />
        <button disabled={waiting || message.trim() === ''}>Plan</button>
      </form>
      <div role="status">
        {waiting && <p>The coach is thinking...</p>}
        {reply && <p className="reply">{reply}</p>}
      </div>
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  )
}

export default ChatBox
