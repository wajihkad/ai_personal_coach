import type { KeyboardEvent, PointerEvent } from 'react'

type Props = {
  width: number
  onResize: (width: number) => void
}

const MIN_WIDTH = 280
const KEY_STEP = 40

// The left edge of the chat: drag it to change the width, or use the arrow keys.
function ResizeHandle({ width, onResize }: Props) {
  // The chat can take at most half of the window.
  function resize(newWidth: number) {
    const maxWidth = document.documentElement.clientWidth / 2
    onResize(Math.round(Math.max(MIN_WIDTH, Math.min(newWidth, maxWidth))))
  }

  function handlePointerDown(event: PointerEvent<HTMLDivElement>) {
    // The handle keeps receiving the moves, even when the mouse leaves it.
    event.currentTarget.setPointerCapture(event.pointerId)
  }

  function handlePointerMove(event: PointerEvent<HTMLDivElement>) {
    if (!event.currentTarget.hasPointerCapture(event.pointerId)) return // not dragging
    // The chat is on the right: its width goes from the mouse to the edge of the window.
    resize(document.documentElement.clientWidth - event.clientX)
  }

  function handleKeyDown(event: KeyboardEvent) {
    if (event.key === 'ArrowLeft') resize(width + KEY_STEP)
    if (event.key === 'ArrowRight') resize(width - KEY_STEP)
  }

  return (
    <div
      className="resize-handle"
      role="separator"
      aria-label="Width of the chat"
      aria-orientation="vertical"
      aria-valuenow={width}
      aria-valuemin={MIN_WIDTH}
      tabIndex={0}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onKeyDown={handleKeyDown}
    />
  )
}

export default ResizeHandle
