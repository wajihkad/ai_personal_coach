import Markdown from 'react-markdown'
import type { ChatMessage } from '../types'

// One message of the conversation. The coach writes in Markdown: **bold**, - lists...
function Message({ message }: { message: ChatMessage }) {
  if (message.role === 'user') {
    return <p className="message user">{message.content}</p>
  }

  return (
    <div className="message assistant">
      <Markdown disallowedElements={['img']} components={{ a: NewTabLink }}>
        {message.content}
      </Markdown>
    </div>
  )
}

// In the same tab, a link would close the app and lose the conversation.
function NewTabLink({ href, children }: React.ComponentProps<'a'>) {
  return <a href={href} target="_blank" rel="noreferrer">{children}</a>
}

export default Message
