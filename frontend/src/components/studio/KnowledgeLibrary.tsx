import { knowledgeStatus } from '../../utils/knowledgeI18n'
import { useEffect, useState } from 'react'
import { studioApi } from '../../services/api'

type Obj = Record<string, unknown>

export default function KnowledgeLibrary({
  zh, onLoad
}: {
  zh: boolean
  onLoad: (result: Obj) => void
}) {
  const t = (en: string, cn: string) => zh ? cn : en
  const [models, setModels] = useState<Obj[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function refresh() {
    setBusy(true)
    setError('')
    try {
      const result = await studioApi.catalogue() as Obj
      if (result.status !== 'CATALOGUE_READY') {
        throw new Error(String(result.status))
      }
      setModels(Array.isArray(result.models) ? result.models : [])
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    void refresh()
  }, [])

  async function load(id: string) {
    setBusy(true)
    setError('')
    try {
      const result = await studioApi.retrieve(id) as Obj

      if (
        result.status !== 'MODEL_RETRIEVED' ||
        result.integrity !== 'PASS' ||
        !result.model ||
        typeof result.model !== 'object' ||
        Array.isArray(result.model)
      ) {
        throw new Error(String(result.reason || 'Model retrieval failed'))
      }

      onLoad(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="knowledge-library">
      <header className="studio-header">
        <div>
          <div className="studio-kicker">
            {t("ZENITH / KNOWLEDGE REGISTRY", "ZENITH / 知识注册中心")}
          </div>
          <h2>{t('Knowledge Library', '知识模型库')}</h2>
          <p className="studio-muted">
            {t(
              'Reopen a saved investigation.',
              '重新打开已保存的知识调查。'
            )}
          </p>
        </div>
        <button
          className="studio-secondary"
          disabled={busy}
          onClick={refresh}
        >
          {t('Refresh', '刷新')}
        </button>
      </header>

      {busy && <p role="status">
        {t('Loading…', '加载中…')}
      </p>}

      {error && <p className="studio-error" role="alert">
        {knowledgeStatus(error, zh)}
      </p>}

      {!busy && !error && models.length === 0 && (
        <p className="studio-muted">
          {t('No saved investigations.', '暂无已保存的调查。')}
        </p>
      )}

      <div className="library-grid">
        {models.map(m => (
          <article className="library-model"
            key={String(m.model_id)}>
            <div className="studio-kicker">
              {knowledgeStatus(m.domain, zh)}
            </div>
            <h3>{String(m.claim)}</h3>

            <div className="library-versions">
              {Array.isArray(m.versions) &&
                m.versions.map(v => (
                  <span key={String(v)}>{knowledgeStatus(v, zh)}</span>
                ))
              }
            </div>

            <div className="library-status">
              <span>{t('Integrity', '完整性')}</span>
              <strong>{knowledgeStatus(m.integrity, zh)}</strong>
            </div>

            <div className="library-status">
              <span>{t('Verification', '事实验证')}</span>
              <strong>{knowledgeStatus(m.factual_verification, zh)}</strong>
            </div>

            <button
              className="studio-primary"
              disabled={busy || m.integrity !== 'PASS'}
              onClick={() => load(String(m.model_id))}
            >
              {t('Open investigation', '打开调查')} →
            </button>

            <details>
              <summary>{t('Model ID', '模型标识符')}</summary>
              <pre>{String(m.model_id)}</pre>
            </details>
          </article>
        ))}
      </div>
    </section>
  )
}
