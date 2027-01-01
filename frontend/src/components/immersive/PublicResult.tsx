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

  const candidate = typeof response.candidate === 'string'
    ? response.candidate.toUpperCase()
    : ''

  const gate = object(response.evidence_execution_gate)
  const verification = object(response.multi_route_verification)

  const blocked =
    status === 'EVIDENCE_EXECUTION_BLOCKED' ||
    response.reasoning_executed === false ||
    gate.reasoning_execution_allowed === false ||
    gate.candidate_release_authorized === false

  const code = blocked
    ? 'BLOCKED'
    : status === 'MODEL_SUPPORTED_CANDIDATE'
      ? candidate
      : (decision || status).toUpperCase()

  const verificationIncomplete =
    verification.status === 'INCOMPLETE' ||
    verification.acceptance_authorized === false ||
    response.independent_acceptance_authorized === false

  const context = object(response.observed_context)
  const contextEntries = Object.entries(context).filter(
    ([, value]) => typeof value === 'string'
  )

  const missingFields = Array.isArray(response.missing_fields)
    ? response.missing_fields.filter(
        (value): value is string => typeof value === 'string'
      )
    : []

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

  const title = blocked
    ? t(
        'Evidence verification blocked execution.',
        '证据完整性检查阻止了推理。'
      )
    : clarification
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

      {!blocked && answer && (
        <p className="public-answer-text">{answer}</p>
      )}

      {blocked && (
        <p>{t(
          'Required evidence is unavailable or invalid. No conclusion has been released.',
          '所需证据缺失或无效，系统未发布推理结论。'
        )}</p>
      )}

      {!blocked && (supported || unsupported) && (
        <div className="public-answer-text">
          <p>{t(
            'This outcome applies to the selected modeled context.',
            '此结果适用于所选模型情境。'
          )}</p>

          {typeof response.version === 'string' && (
            <p>{t('Version', '版本')}: {response.version}</p>
          )}

          {contextEntries.map(([key, value]) => (
            <p key={key}>
              {key.replace(/_/g, ' ')}: {String(value)}
            </p>
          ))}

          {verificationIncomplete && (
            <p>{t(
              'Verification is incomplete. Independent factual acceptance has not been established.',
              '核验尚未完成，独立事实认证尚未建立。'
            )}</p>
          )}
        </div>
      )}

      {clarification && missingFields.length > 0 && (
        <div className="public-answer-questions">
          <strong>{t(
            'Required context',
            '所需情境信息'
          )}</strong>
          {missingFields.map(field => (
            <p key={field}>{field.replace(/_/g, ' ')}</p>
          ))}
        </div>
      )}

      {!blocked && questions.length > 0 && (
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

      {!blocked &&
        !answer &&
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
