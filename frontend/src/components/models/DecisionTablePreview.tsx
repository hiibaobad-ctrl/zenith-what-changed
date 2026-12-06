import { useMemo } from 'react'
import type {
  ModelDraft,
  DecisionOutcome
} from '../../types/modelBuilder'

import {
  validateDraft
} from '../../utils/modelDraftValidation'

import {
  buildDecisionPreview
} from '../../utils/decisionTablePreview'

const outcomes: DecisionOutcome[] = [
  'SUPPORTED',
  'UNSUPPORTED',
  'UNKNOWN',
  'CONFLICT'
]

export default function DecisionTablePreview({
  zh, draft
}: {
  zh: boolean
  draft: ModelDraft
}) {
  const t = (en: string, cn: string) => zh ? cn : en

  const issues = useMemo(
    () => validateDraft(draft),
    [draft]
  )

  const cells = useMemo(
    () => buildDecisionPreview(draft),
    [draft]
  )

  const errors = issues.filter(
    issue => issue.severity === 'error'
  )

  return (
    <section className="vmb-panel">
      <div className="studio-kicker">
        04 / PROVISIONAL DECISION SPACE
      </div>

      <h3>{t('Live decision table', '实时决策表')}</h3>

      <div className="studio-notice">
        {t(
          'Local draft projection only. Authoritative outcomes require backend construction and validation.',
          '仅为本地草稿预览。权威结果需要后端构建与验证。'
        )}
      </div>

      {issues.length > 0 && (
        <div className="vmb-validation">
          {issues.map((issue, index) => (
            <div
              key={index}
              className={
                issue.severity === 'error'
                  ? 'studio-error'
                  : 'studio-notice'
              }
            >
              <strong>{issue.code}</strong>
              <p>{issue.path}: {issue.message}</p>
            </div>
          ))}
        </div>
      )}

      {errors.length > 0 ? (
        <p>{t(
          'Resolve structural errors to generate the preview.',
          '请解决结构错误后生成预览。'
        )}</p>
      ) : (
        <>
          <div className="vmb-outcome-grid">
            {outcomes.map(outcome => (
              <div
                key={outcome}
                className={
                  'vmb-summary ' + outcome.toLowerCase()
                }
              >
                <small>{outcome}</small>
                <strong>
                  {cells.filter(
                    cell => cell.outcome === outcome
                  ).length}
                </strong>
              </div>
            ))}
          </div>

          <p className="studio-muted">
            {cells.length} version-context cells
          </p>

          <div className="vmb-table-scroll">
            <table className="vmb-table">
              <thead>
                <tr>
                  <th>{t("Version", "版本")}</th>

                  {Object.keys(draft.attributes).map(name => (
                    <th key={name}>{name}</th>
                  ))}

                  <th>{t("Outcome", "结果")}</th>
                  <th>{t("Evidence bindings", "证据绑定")}</th>
                </tr>
              </thead>

              <tbody>
                {cells.map((cell, index) => (
                  <tr key={index}>
                    <td>{cell.version}</td>

                    {Object.keys(draft.attributes).map(name => (
                      <td key={name}>
                        {String(cell.context[name])}
                      </td>
                    ))}

                    <td>
                      <span className={
                        'vmb-outcome ' +
                        cell.outcome.toLowerCase()
                      }>
                        {cell.outcome}
                      </span>
                    </td>

                    <td>
                      {cell.assertionIds.join(', ') ||
                        'No applicable evidence'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  )
}
