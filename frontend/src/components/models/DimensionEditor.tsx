import { knowledgeStatus } from '../../utils/knowledgeI18n'
import { useState } from 'react'
import type { Scalar } from '../../types/modelBuilder'
import {
  isScalar,
  scalarKey,
  MODEL_LIMITS
} from '../../utils/modelDraftValidation'

interface Props {
  zh: boolean
  attributes: Record<string, Scalar[]>
  versions: string[]
  onAttributes: (value: Record<string, Scalar[]>) => void
  onVersions: (value: string[]) => void
}

export default function DimensionEditor({
  zh, attributes, versions,
  onAttributes, onVersions
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en
  const [name, setName] = useState('')
  const [version, setVersion] = useState('')
  const [target, setTarget] = useState('')
  const [value, setValue] = useState('')
  const [kind, setKind] = useState('string')
  const [error, setError] = useState('')

  const entries = Object.entries(attributes)

  const contexts = entries.reduce(
    (total, [, values]) => total * values.length, 1
  )

  function addDimension() {
    const key = name.trim()
    setError('')

    if (!key || Object.hasOwn(attributes, key)) {
      setError(t(
        'Enter a unique attribute name.',
        '请输入唯一的属性名称。'
      ))
      return
    }

    if (entries.length >= MODEL_LIMITS.attributes) {
      setError('Maximum 8 attributes.')
      return
    }

    onAttributes({ ...attributes, [key]: [] })
    setTarget(key)
    setName('')
  }

  function addValue() {
    setError('')

    if (!Object.hasOwn(attributes, target)) {
      setError('Select a contextual attribute.')
      return
    }

    let parsed: unknown = value.trim()

    if (kind === 'number') {
      if (!value.trim()) {
        setError('Enter a number.')
        return
      }
      parsed = Number(value)
    }

    if (kind === 'boolean') {
      if (value !== 'true' && value !== 'false') {
        setError('Enter true or false.')
        return
      }
      parsed = value === 'true'
    }

    if (!isScalar(parsed) || parsed === '') {
      setError('Invalid admissible value.')
      return
    }

    if (attributes[target].some(
      v => scalarKey(v) === scalarKey(parsed)
    )) {
      setError('This value already exists.')
      return
    }

    onAttributes({
      ...attributes,
      [target]: [...attributes[target], parsed]
    })

    setValue('')
  }

  function removeDimension(key: string) {
    const next = { ...attributes }
    delete next[key]
    onAttributes(next)
    if (target === key) setTarget('')
  }

  function addVersion() {
    setError('')
    const next = version.trim()

    if (!next || versions.includes(next)) {
      setError('Enter a unique version name.')
      return
    }

    if (versions.length >= MODEL_LIMITS.versions) {
      setError('Maximum 8 versions.')
      return
    }

    onVersions([...versions, next])
    setVersion('')
  }

  return (
    <div className="vmb-editor">
      <section className="vmb-panel">
        <div className="studio-kicker">
          01 / CONTEXTUAL GRANULATION
        </div>

        <h3>{t(
          'Contextual dimensions',
          '上下文维度'
        )}</h3>

        <div className="vmb-stats">
          <div>
            <small>{t('Dimensions', '维度')}</small>
            <strong>{entries.length}</strong>
          </div>
          <div>
            <small>{t('Contexts', '上下文')}</small>
            <strong>{contexts}</strong>
          </div>
          <div>
            <small>{t('Versions', '版本')}</small>
            <strong>{versions.length}</strong>
          </div>
        </div>

        {contexts > MODEL_LIMITS.contexts && (
          <p className="studio-error">
            Decision space exceeds 256 contexts.
          </p>
        )}

        <div className="vmb-inline">
          <input
            value={name}
            placeholder={t(
              'Attribute name',
              '属性名称'
            )}
            onChange={e => setName(e.target.value)}
          />
          <button
            type="button"
            className="studio-secondary"
            onClick={addDimension}
          >
            + {t('Dimension', '维度')}
          </button>
        </div>

        {entries.map(([key, values]) => (
          <article className="vmb-dimension" key={key}>
            <div className="vmb-inline">
              <strong>{key}</strong>
              <button
                type="button"
                className="vmb-remove"
                onClick={() => removeDimension(key)}
              >
                {t('Remove', '删除')}
              </button>
            </div>

            <div className="vmb-values">
              {values.map((v, index) => (
                <span key={scalarKey(v)}>
                  <small>{typeof v}</small>
                  {String(v)}
                  <button
                    type="button"
                    aria-label={t('Remove ', '移除 ') + String(v)}
                    onClick={() => onAttributes({
                      ...attributes,
                      [key]: values.filter(
                        (_, i) => i !== index
                      )
                    })}
                  >×</button>
                </span>
              ))}
              {values.length === 0 && (
                <small className="studio-error">
                  {t(
                    'No admissible values.',
                    '尚无允许值。'
                  )}
                </small>
              )}
            </div>
          </article>
        ))}

        {entries.length > 0 && (
          <div className="vmb-value-form">
            <label>
              {t('Attribute', '属性')}
              <select
                value={target}
                onChange={e => setTarget(e.target.value)}
              >
                <option value="">{t("Select...", "请选择……")}</option>
                {entries.map(([key]) => (
                  <option key={key} value={key}>
                    {key}
                  </option>
                ))}
              </select>
            </label>

            <label>
              {t('Value type', '值类型')}
              <select
                value={kind}
                onChange={e => {
                  setKind(e.target.value)
                  setValue('')
                }}
              >
                <option value="string">{t("String", "字符串")}</option>
                <option value="number">{t("Number", "数值")}</option>
                <option value="boolean">{t("Boolean", "布尔值")}</option>
              </select>
            </label>

            <label>
              {t('Admissible value', '允许值')}
              {kind === 'boolean' ? (
                <select
                  value={value}
                  onChange={e => setValue(e.target.value)}
                >
                  <option value="">{t("Select...", "请选择……")}</option>
                  <option value="true">{t("true", "是")}</option>
                  <option value="false">{t("false", "否")}</option>
                </select>
              ) : (
                <input
                  value={value}
                  type={kind === 'number' ? 'number' : 'text'}
                  onChange={e => setValue(e.target.value)}
                />
              )}
            </label>

            <button
              type="button"
              className="studio-secondary"
              onClick={addValue}
            >
              + {t('Value', '属性值')}
            </button>
          </div>
        )}
      </section>

      <section className="vmb-panel">
        <div className="studio-kicker">
          02 / TEMPORAL STRUCTURE
        </div>

        <h3>{t('Temporal versions', '时间版本')}</h3>

        <div className="vmb-inline">
          <input
            value={version}
            placeholder={t(
              'Version name or date',
              '版本名称或日期'
            )}
            onChange={e => setVersion(e.target.value)}
          />

          <button
            type="button"
            className="studio-secondary"
            onClick={addVersion}
          >
            + {t('Version', '版本')}
          </button>
        </div>

        <div className="vmb-timeline">
          {versions.map((item, index) => (
            <div className="vmb-version" key={item}>
              <span className="vmb-version-index">
                {String(index + 1).padStart(2, '0')}
              </span>
              <strong>{item}</strong>
              <button
                type="button"
                className="vmb-remove"
                onClick={() => onVersions(
                  versions.filter((_, i) => i !== index)
                )}
              >
                {t('Remove', '删除')}
              </button>
            </div>
          ))}
        </div>
      </section>

      <p className="studio-muted">
        {t(
          'Removing a dimension, value or version does not silently delete existing assertions. Review affected evidence bindings before construction.',
          '删除维度、值或版本不会自动删除已有断言。请在构建前检查受影响的证据绑定。'
        )}
      </p>

      {error && (
        <div className="studio-error" role="alert">
          {knowledgeStatus(error, zh)}
        </div>
      )}
    </div>
  )
}
