import { FileText, Fingerprint, Copy } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'

type Obj = Record<string, unknown>

export default function ReadableSources({
  sources,
  zh
}: {
  sources: unknown
  zh: boolean
}) {
  const t = (en: string, cn: string) => zh ? cn : en
  const reduced = useReducedMotion()

  const rows = Array.isArray(sources)
    ? sources.filter(
        (s): s is Obj =>
          Boolean(s) && typeof s === 'object'
      )
    : []

  return (
    <div className="readable-sources">
      <p className="source-count">
        {rows.length}{' '}
        {t('source records captured at retrieval',
           '条检索时记录的证据来源')}
      </p>

      {!rows.length && (
        <p>{t('No source records available',
              '暂无证据来源记录')}</p>
      )}

      {rows.map((source, index) => {
        const hash = String(source.sha256 ?? '')
        const integrity = String(
          source.integrity ?? 'NOT_REPORTED'
        )
        const authenticity = String(
          source.source_authenticity ?? 'NOT_REPORTED'
        )

        return (
          <motion.article
            className="readable-source"
            key={String(source.source_id ?? index)}
            initial={reduced ? false : {
              opacity: 0, y: 12
            }}
            animate={{ opacity: 1, y: 0 }}
            transition={{
              delay: reduced ? 0 : index * .06
            }}
          >
            <header>
              <div className="source-icon">
                <FileText size={22}/>
              </div>

              <div>
                <h4>{String(
                  source.reference ??
                  source.source_id ??
                  t('Source document', '证据文档')
                )}</h4>

                <small>
                  {t('Source','来源')}{' '}
                  {String(source.source_id ?? '')}
                </small>
              </div>
            </header>

            <blockquote>
              {typeof source.text === 'string'
                ? source.text
                : t('Source text unavailable',
                    '证据原文不可用')}
            </blockquote>

            <div className="source-status-row">
              <span>{t('Recorded availability','记录可用性')}</span>
              <strong>
                {String(source.status ?? 'NOT_REPORTED')}
              </strong>
            </div>

            <div className="source-status-row">
              <span>{t('Recorded integrity','记录完整性')}</span>
              <strong data-integrity={integrity}>
                {integrity}
              </strong>
            </div>

            <div className="source-status-row">
              <span>{t('Source authenticity','来源真实性')}</span>
              <strong data-integrity={authenticity}>
                {authenticity === 'NOT_ESTABLISHED'
                  ? t('Not established','尚未建立')
                  : authenticity}
              </strong>
            </div>

            {hash && (
              <details>
                <summary>
                  <Fingerprint size={16}/>
                  {t('Digital fingerprint','数字指纹')}
                </summary>

                <code>{hash}</code>

                <button
                  type="button"
                  className="studio-secondary"
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(hash)
                    } catch {
                      // Fingerprint remains selectable.
                    }
                  }}
                >
                  <Copy size={14}/>
                  {t('Copy fingerprint','复制指纹')}
                </button>
              </details>
            )}
          </motion.article>
        )
      })}

      <details className="source-technical">
        <summary>
          {t('Advanced: inspect original JSON records',
             '高级：查看原始JSON记录')}
        </summary>

        <pre>{JSON.stringify(sources, null, 2)}</pre>
      </details>

      <p className="source-boundary">
        {t(
          'Historical retrieval records. Integrity does not establish factual correctness.',
          '历史检索记录。完整性并不等于事实正确性。'
        )}
      </p>
    </div>
  )
}
