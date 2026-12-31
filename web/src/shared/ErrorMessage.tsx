function ErrorMessage({ text }: { text: string }) {
  return <p className="error" role="alert">{text}</p>
}

export default ErrorMessage
