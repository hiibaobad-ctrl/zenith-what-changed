import {
  CheckCircle2,
  CircleHelp,
  AlertCircle,
  FileText
} from 'lucide-react'

type Obj = Record<string, unknown>

function object(value: unknown): Obj {
  return typeof value === 'object' &&
    value !== null &&
    !Array.isArray(value)
    ? value as Obj : {}
}

export default function PublicResult({
  result,
  zh
}: {
  result: unknown
  zh: boolean
}) {
  const t = (en: string, cn: string) => zh ? cn : en

  const response = object(result)

  const status = typeof response.status === 'string'
    ? response.status
    : ''

  const answer = typeof response.answer === 'string'
    ? response.answer
    : typeof response.conclusion === 'string'
      ? response.conclusion
      : ''

  const questions = Array.isArray(response.questions)
    ? response.questions.filter(
        (value): value is string =>
          typeof value === 'string'
      )
    : []

  const decision = typeof response.decision === 'string'
    ? response.decision
    : ''

  const code = (decision || status).toUpperCase()

  const clarification = [
    'ASK',
    'NEEDS_CLARIFICATION',
    'CLARIFICATION_REQUIRED'
  ].includes(code)

  const supported = code === 'SUPPORTED'

  const unsupported = code === 'UNSUPPORTED'

  const Icon = clarification
    ? CircleHelp
    : supported
      ? CheckCircle2
      : AlertCircle

  const title = clarification
    ? t(
      'More information is needed.',
      '需要更多信息。'
    )
    : supported
      ? t(
        'Supported by the model.',
        '模型支持此结论。'
      )
      : unsupported
        ? t(
          'Not supported by the model.',
          '模型不支持此结论。'
        )
        : t(
          'Review the available result.',
          '查看可用结果。'
        )

  return (
    <div className="public-answer">

      <div className="public-answer-heading">
        <Icon size={30}/>

        <h3>{title}</h3>
      </div>

      {answer && (
        <p className="public-answer-text">{answer}</p>
      )}

      {questions.length > 0 && (
        <div className="public-answer-questions">

          <strong>{t(
            'Details still needed',
            '仍需确认的信息'
          )}</strong>

          {questions.map((question,i) => (
            <p key={i}>{question}</p>
          ))}
        </div>
      )}

      {!answer &&
        !clarification &&
        !supported &&
        !unsupported && (
          <p>{t(
            'A result was returned, but this public display cannot yet interpret its structure. No definitive conclusion has been inferred.',
            '系统已返回结果，但公共界面暂时无法解释其结构。未推断确定性结论。'
          )}</p>
        )}

      <div className="public-answer-boundary">

        <FileText size={18}/>

        <p>{t(
          'A model result is not necessarily an independently verified fact.',
          '模型结果不一定是经过独立核验的事实。'
        )}</p>

      </div>

    </div>
  )
}
