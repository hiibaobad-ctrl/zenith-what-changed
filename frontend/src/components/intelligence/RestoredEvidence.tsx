import PersistentIntegrity from './PersistentIntegrity'

type Obj = Record<string, unknown>

function obj(value: unknown): Obj {
  return value && typeof value === 'object' &&
    !Array.isArray(value) ? value as Obj : {}
}

export default function RestoredEvidence({
  retrieval,
  zh
}: {
  retrieval: Obj
  zh: boolean
}) {

  const t = (en: string, cn: string) => zh ? cn : en

  const report = obj(retrieval.evidence_snapshot_report)
  const sources = report.sources

  return (
    <section className="restored-evidence">

      <div className="studio-kicker">
        {t(
          'ZENITH / RESTORED KNOWLEDGE',
          'ZENITH / 已恢复知识'
        )}
      </div>

      <h2>{t(
        'Persistent evidence restoration',
        '持久化证据恢复'
      )}</h2>

      <p className="studio-muted">
        {t(
          'Retrieved directly from the persistent knowledge registry.',
          '直接从持久化知识注册中心恢复。'
        )}
      </p>

      <details>
        <summary>
          {t('Persistent model identity', '持久化模型标识')}
        </summary>
        <pre>{String(retrieval.model_id ?? '')}</pre>
      </details>

      <PersistentIntegrity
        record={retrieval}
        zh={zh}
      />

      <h3>{t(
        'Restored source documents',
        '已恢复原始证据文档'
      )}</h3>

      {sources != null ? (
        <pre>{JSON.stringify(sources, null, 2)}</pre>
      ) : (
        <p className="studio-muted">
          {t(
            'No restored source documents were returned.',
            '未返回已恢复的原始证据文档。'
          )}
        </p>
      )}

      <div className="studio-notice">
        {t(
          'Persistent evidence restoration is separate from AI construction and human review history.',
          '持久化证据恢复独立于 AI 构建和人工审查历史。'
        )}
      </div>

    </section>
  )
}
