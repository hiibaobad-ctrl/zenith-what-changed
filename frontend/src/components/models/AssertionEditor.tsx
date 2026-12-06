import type {
  EvidenceAssertion,
  EvidenceSource,
  Scalar
} from '../../types/modelBuilder'

import {
  scalarKey
} from '../../utils/modelDraftValidation'

interface Props {
  zh: boolean
  attributes: Record<string, Scalar[]>
  versions: string[]
  sources: EvidenceSource[]
  assertions: EvidenceAssertion[]
  onChange: (value: EvidenceAssertion[]) => void
}

export default function AssertionEditor({
  zh, attributes, versions, sources,
  assertions, onChange
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en

  function update(
    index: number,
    patch: Partial<EvidenceAssertion>
  ) {
    onChange(assertions.map((a, i) =>
      i === index ? { ...a, ...patch } : a
    ))
  }

  function addAssertion() {
    const used = new Set(
      assertions.map(a => a.assertion_id)
    )

    let number = assertions.length + 1
    while (used.has('A' + number)) number++

    onChange([
      ...assertions,
      {
        assertion_id: 'A' + number,
        version: versions[0] ?? '',
        conditions: {},
        outcome: 'SUPPORTED',
        source_id: sources[0]?.source_id ?? '',
        quote: ''
      }
    ])
  }

  return (
    <section className="vmb-panel">
      <div className="studio-kicker">
        03 / EVIDENCE-BOUND KNOWLEDGE
      </div>

      <h3>{t(
        'Evidence assertions',
        '证据绑定断言'
      )}</h3>

      <p className="studio-muted">
        {t(
          'Bind each assertion to an original source and its applicable context.',
          '将每个断言绑定到原始证据及其适用上下文。'
        )}
      </p>

      {assertions.map((a, index) => {
        const source = sources.find(
          s => s.source_id === a.source_id
        )

        const quoteValid =
          !!a.quote.trim() &&
          !!source?.text.includes(a.quote)

        const orphaned = Object.keys(a.conditions)
          .filter(key => !Object.hasOwn(attributes, key))

        return (
          <article className="vmb-assertion" key={index}>
            <div className="vmb-inline">
              <strong>{a.assertion_id}</strong>

              <span className={
                'vmb-outcome ' + a.outcome.toLowerCase()
              }>
                {a.outcome}
              </span>

              <button
                type="button"
                className="vmb-remove"
                onClick={() => onChange(
                  assertions.filter((_, i) => i !== index)
                )}
              >
                {t('Remove', '删除')}
              </button>
            </div>

            <div className="vmb-fields">
              <label>
                {t('Temporal version', '时间版本')}
                <select
                  value={a.version}
                  onChange={e => update(index, {
                    version: e.target.value
                  })}
                >
                  {!versions.includes(a.version) && (
                    <option value={a.version}>
                      Invalid: {a.version || 'Not selected'}
                    </option>
                  )}

                  {versions.map(v => (
                    <option key={v} value={v}>{v}</option>
                  ))}
                </select>
              </label>

              <label>
                {t('Asserted outcome', '断言结果')}
                <select
                  value={a.outcome}
                  onChange={e => update(index, {
                    outcome: e.target.value as
                      EvidenceAssertion['outcome']
                  })}
                >
                  <option value="SUPPORTED">{t("SUPPORTED", "支持")}</option>
                  <option value="UNSUPPORTED">{t("UNSUPPORTED", "不支持")}</option>
                </select>
              </label>
            </div>

            <h4>{t('Applicable context', '适用上下文')}</h4>

            <div className="vmb-fields">
              {Object.entries(attributes).map(
                ([name, values]) => {
                  const exists = Object.hasOwn(
                    a.conditions, name
                  )

                  const selected = exists
                    ? scalarKey(a.conditions[name])
                    : ''

                  const valid = values.some(
                    v => scalarKey(v) === selected
                  )

                  return (
                    <label key={name}>
                      {name}

                      <select
                        value={selected}
                        onChange={e => {
                          const next = { ...a.conditions }
                          const choice = values.find(
                            v => scalarKey(v) === e.target.value
                          )

                          if (choice === undefined) {
                            delete next[name]
                          } else {
                            next[name] = choice
                          }

                          update(index, {
                            conditions: next
                          })
                        }}
                      >
                        <option value="">
                          {t(
                            'Any admissible value',
                            '任意允许值'
                          )}
                        </option>

                        {exists && !valid && (
                          <option value={selected}>
                            Invalid: {String(a.conditions[name])}
                          </option>
                        )}

                        {values.map(v => (
                          <option
                            key={scalarKey(v)}
                            value={scalarKey(v)}
                          >
                            {String(v)} ({typeof v})
                          </option>
                        ))}
                      </select>
                    </label>
                  )
                }
              )}
            </div>

            {orphaned.map(name => (
              <div className="studio-error" key={name}>
                Removed attribute: {name}
                <button
                  type="button"
                  className="studio-secondary"
                  onClick={() => {
                    const next = { ...a.conditions }
                    delete next[name]
                    update(index, { conditions: next })
                  }}
                >
                  {t("Remove invalid condition", "移除无效条件")}
                </button>
              </div>
            ))}

            <label>
              {t('Evidence source', '证据来源')}
              <select
                value={a.source_id}
                onChange={e => update(index, {
                  source_id: e.target.value
                })}
              >
                {!source && (
                  <option value={a.source_id}>
                    {t("Select a valid source", "选择有效证据来源")}
                  </option>
                )}

                {sources.map(s => (
                  <option
                    key={s.source_id}
                    value={s.source_id}
                  >
                    {s.source_id} — {s.reference}
                  </option>
                ))}
              </select>
            </label>

            {source && (
              <details>
                <summary>
                  {t('Inspect original source', '检查原始证据')}
                </summary>
                <pre>{source.text}</pre>
              </details>
            )}

            <label>
              {t('Exact quotation', '精确引文')}
              <textarea
                rows={3}
                value={a.quote}
                onChange={e => update(index, {
                  quote: e.target.value
                })}
              />
            </label>

            <div className={
              quoteValid ? 'vmb-quote-pass' : 'studio-error'
            }>
              {quoteValid
                ? t(
                    'Exact quotation match — semantic verification not established.',
                    '引文完全匹配，但尚未建立语义验证。'
                  )
                : t(
                    'Quotation missing or not found in the selected source.',
                    '引文缺失或未在选定来源中找到。'
                  )
              }
            </div>

            <small className="studio-muted">
              {t(
                'Evidence fingerprints are assigned by the backend compiler.',
                '证据指纹由后端编译器生成。'
              )}
            </small>
          </article>
        )
      })}

      <button
        type="button"
        className="studio-secondary"
        onClick={addAssertion}
      >
        + {t('Add evidence assertion', '添加证据断言')}
      </button>
    </section>
  )
}
