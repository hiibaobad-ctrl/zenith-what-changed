type Obj = Record<string, unknown>

interface Props {
  record: Obj
  zh: boolean
}

export default function PersistentIntegrity({
  record,
  zh
}: Props) {

  const t = (en: string, cn: string) => zh ? cn : en

  const labels: Record<string, string> = {
    PASS: t('PASS', '通过'),
    FAIL: t('FAIL', '失败'),
    INCOMPLETE: t('INCOMPLETE', '不完整'),
    NOT_APPLICABLE: t('NOT APPLICABLE', '不适用'),
    NOT_ESTABLISHED: t('NOT ESTABLISHED', '尚未建立'),
    NOT_REPORTED: t('NOT REPORTED', '未报告'),
    MODEL_AND_EVIDENCE: t('Model and evidence', '模型与证据'),
    MODEL_ONLY: t('Model only', '仅模型')
  }

  const fields = [
    {
      label: t('Model integrity', '模型完整性'),
      value: record.model_integrity
    },
    {
      label: t('Evidence integrity', '证据完整性'),
      value: record.evidence_integrity
    },
    {
      label: t('Overall integrity', '总体完整性'),
      value: record.integrity
    },
    {
      label: t('Integrity scope', '完整性检查范围'),
      value: record.integrity_scope
    },
    {
      label: t('Factual verification', '事实验证'),
      value: record.factual_verification
    },
    {
      label: t('Independent acceptance', '独立接受授权'),
      value: record.acceptance_authorized
    }
  ]

  function display(value: unknown): string {
    if (value === true) {
      return t('Authorized', '已授权')
    }

    if (value === false) {
      return t('Not authorized', '未授权')
    }

    const key = String(value ?? 'NOT_REPORTED')
    return labels[key] ?? key
  }

  return (
    <section className="persistent-integrity">

      <div className="studio-kicker">
        {t(
          'ZENITH / PERSISTENT EVIDENCE',
          'ZENITH / 持久化证据'
        )}
      </div>

      <h3>{t(
          'Recorded registry integrity',
          '已记录的注册中心完整性'
        )}</h3>

      <p className="pi-notice">
        {t(
          'Historical registration or retrieval result. This is not a live execution-time integrity check.',
          '历史注册或恢复结果，并非实时执行完整性检查。'
        )}
      </p>

      <div className="pi-fields">
        {fields.map(field => (
          <div className="pi-row" key={field.label}>
            <span>{field.label}</span>

            <strong
              data-status={String(
                field.value ?? 'NOT_REPORTED'
              )}
            >
              {display(field.value)}
            </strong>
          </div>
        ))}
      </div>

      <p className="pi-notice">
        {t(
          'Fingerprint integrity does not establish source authenticity or factual correctness.',
          '指纹完整性不代表来源真实性或事实正确性。'
        )}
      </p>

      {record.evidence_snapshot_report != null && (
        <details>
          <summary>{t(
            'Evidence snapshot report',
            '证据快照报告'
          )}</summary>

          <pre>{JSON.stringify(
            record.evidence_snapshot_report,
            null,
            2
          )}</pre>
        </details>
      )}

    </section>
  )
}
