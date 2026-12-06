import { knowledgeStatus } from '../../utils/knowledgeI18n'
type Obj = Record<string, unknown>

function obj(value: unknown): Obj {
  return value && typeof value === 'object'
    && !Array.isArray(value)
    ? value as Obj : {}
}

function show(value: unknown): string {
  return value == null ? '—' : String(value)
}

function entropy(value: unknown): string {
  return typeof value === 'number'
    ? (Object.is(value, -0) ? 0 : value).toFixed(3)
    : '—'
}

interface Props {
  analysis: Obj
  zh: boolean
  busy: boolean
  onRefine: (field: string, value: unknown) => void
}

export default function GranularSpace({
  analysis, zh, busy, onRefine
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en
  const refinement = obj(analysis.refinement)
  const inspection = obj(refinement.inspection)
  const field = refinement.refinement_field

  const granules = Array.isArray(refinement.granules)
    ? refinement.granules.map(obj)
    : []

  const gains = Object.entries(
    obj(refinement.information_gain)
  ).filter(([, value]) =>
    typeof value === 'number'
  ).sort((a, b) => Number(b[1]) - Number(a[1]))

  const canRefine =
    analysis.status === 'ASK' &&
    typeof field === 'string' &&
    field.length > 0

  return (
    <section className="granular-space">
      <div className="studio-kicker">
        {t("ATGR / ADAPTIVE KNOWLEDGE GRANULATION", "ATGR / 自适应知识粒化")}
      </div>

      <h3>{t(
        'Living Granular Space',
        '动态粒化知识空间'
      )}</h3>

      <div className="granular-root">
        <small>{t(
          'Current knowledge granule',
          '当前知识粒'
        )}</small>

        <strong>H = {entropy(inspection.entropy)} {t('bits', '比特')}</strong>

        <span>
          {show(inspection.size)} {t(
            'compatible contexts',
            '个兼容上下文'
          )}
        </span>

        <span>
          {t('Decision preserving', '决策保持')}:
          {' '}{knowledgeStatus(inspection.decision_preserving, zh)}
        </span>
      </div>

      {canRefine && granules.length > 0 && (
        <>
          <div className="granular-connector">
            <span>↓</span>

            <strong>{knowledgeStatus(field, zh)}</strong>

            <small>
              {t('Information gain', '信息增益')}:
              {' '}{entropy(obj(
                refinement.information_gain
              )[String(field)])} {t('bits', '比特')}
            </small>
          </div>

          <h4>{t(
            'Select the applicable context',
            '选择适用上下文'
          )}</h4>

          <div className="granular-branches">
            {granules.map((g, index) => {
              const outcomes = Array.isArray(g.known_outcomes)
                ? g.known_outcomes.map(String)
                : []

              const tone =
                g.unresolved === true ? 'unresolved'
                : outcomes.length === 1
                  ? outcomes[0].toLowerCase()
                  : 'mixed'

              return (
                <button
                  type="button"
                  className={'granular-branch ' + tone}
                  key={index}
                  disabled={busy || g.value == null}
                  onClick={() => {
                    if (typeof field === 'string') {
                      onRefine(field, g.value)
                    }
                  }}
                >
                  <small>{knowledgeStatus(field, zh)}</small>

                  <strong className="granular-value">
                    {knowledgeStatus(g.value, zh)}
                  </strong>

                  <div className="granular-outcomes">
                    {outcomes.length
                      ? outcomes.map(v => knowledgeStatus(v, zh)).join(' · ')
                      : t('No known outcomes', '无已知结果')}
                  </div>

                  <span>
                    H = {entropy(g.entropy)} {t('bits', '比特')}
                  </span>

                  <span>
                    {show(g.size)} {t(
                      'contexts', '个上下文'
                    )}
                  </span>

                  <small>
                    {g.unresolved === true
                      ? t('Unresolved evidence', '证据未解决')
                      : g.decision_preserving === true
                        ? t('Decision preserving', '决策保持')
                        : t('Further refinement may be needed',
                            '可能需要进一步细化')}
                  </small>

                  <span className="granular-action">
                    {t('Refine knowledge', '细化知识')} →
                  </span>
                </button>
              )
            })}
          </div>
        </>
      )}

      {gains.length > 0 && (
        <section className="granular-ranking">
          <h4>{t(
            'Clarification ranking',
            '澄清问题排序'
          )}</h4>

          {gains.map(([name, gain], index) => (
            <div className="granular-rank" key={name}>
              <span>{index + 1}. {knowledgeStatus(name, zh)}</span>

              <meter
                min={0}
                max={Math.max(1, ...gains.map(
                  ([, v]) => Number(v)
                ))}
                value={Number(gain)}
              />

              <strong>{entropy(gain)} {t('bits', '比特')}</strong>
            </div>
          ))}
        </section>
      )}

      <p className="studio-muted">
        {t(
          'Granule sizes, entropy and information gain are reported by the backend. Refinement does not establish independent factual verification.',
          '知识粒大小、熵和信息增益均由后端提供。细化不代表独立事实验证。'
        )}
      </p>
    </section>
  )
}
