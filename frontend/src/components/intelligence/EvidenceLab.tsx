import { knowledgeStatus } from '../../utils/knowledgeI18n'
import { useState } from 'react'

type Obj = Record<string, unknown>

function obj(value: unknown): Obj {
  return value && typeof value === 'object'
    && !Array.isArray(value)
    ? value as Obj : {}
}


function arr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : []
}

function tone(value: unknown): string {
  if (value === 'PASS') return 'pass'
  if (value === 'FAIL' || value === 'CONTRADICTION') {
    return 'fail'
  }
  return 'pending'
}

function Status({ value, zh }: { value: unknown; zh: boolean }) {
  return (
    <span className={'evidence-status ' + tone(value)}>
      {knowledgeStatus(value, zh)}
    </span>
  )
}

export default function EvidenceLab({
  analysis, zh
}: {
  analysis: Obj
  zh: boolean
}) {
  const t = (en: string, cn: string) => zh ? cn : en

  const verification = obj(
    analysis.multi_route_verification
  )

  const checks = obj(verification.common_checks)
  const routes = obj(verification.routes)

  const [selected, setSelected] =
    useState('semantic')

  const route = obj(routes[selected])

  const unresolved = arr(
    verification.unresolved_common_checks
  )

  const successful = arr(
    verification.successful_routes
  )

  const contradictions = arr(
    verification.contradictory_routes
  )

  const authorized =
    verification.acceptance_authorized

  const labels: Record<string, [string, string]> = {
    mathematical_validity: [
      'Mathematical validity', '数学有效性'
    ],
    source_integrity: [
      'Source integrity', '来源完整性'
    ],
    contextual_applicability: [
      'Contextual applicability', '上下文适用性'
    ],
    evidential_completeness: [
      'Evidence completeness', '证据完备性'
    ],
    semantic: [
      'Semantic verification', '语义验证'
    ],
    structural: [
      'Structural verification', '结构验证'
    ],
    executable: [
      'Executable verification', '可执行验证'
    ]
  }

  function label(key: string) {
    const pair = labels[key]
    return pair ? t(pair[0], pair[1]) : key
  }

  if (!Object.keys(verification).length) {
    return (
      <section className="evidence-lab">
        <h3>{t('Evidence Lab', '证据实验室')}</h3>
        <p>
          {t(
            'Verification results are not available.',
            '当前没有可用的验证结果。'
          )}
        </p>
      </section>
    )
  }

  return (
    <section className="evidence-lab">
      <div className="studio-kicker">
        {t("AMREV / MULTI-ROUTE VERIFICATION", "AMREV / 多路径验证")}
      </div>

      <h3>{t('Evidence Lab', '证据实验室')}</h3>

      <p className="studio-muted">
        {t(
          'Inspect the evidence and verification requirements behind a model-derived conclusion.',
          '检查模型结论背后的证据与验证要求。'
        )}
      </p>

      <div className="evidence-candidate">
        <small>{t(
          'Model-derived candidate',
          '模型推导候选结论'
        )}</small>

        <strong>
          {knowledgeStatus(
            analysis.candidate ?? analysis.status, zh
          )}
        </strong>

        <span>
          {t('Verification status', '验证状态')}:
          {' '}{knowledgeStatus(verification.status, zh)}
        </span>
      </div>

      <div className="evidence-arrow">↓</div>

      <div className="evidence-stage">
        <div className="evidence-stage-heading">
          <h4>{t(
            '01 / Common verification checks',
            '01 / 公共验证检查'
          )}</h4>

          <Status zh={zh} value={verification.common_status}/>
        </div>

        <div className="evidence-check-grid">
          {Object.entries(checks).map(
            ([name, status]) => (
              <article
                key={name}
                className={
                  'evidence-check ' + tone(status)
                }
              >
                <strong>{label(name)}</strong>
                <Status zh={zh} value={status}/>
              </article>
            )
          )}
        </div>
      </div>

      <div className="evidence-arrow">↓</div>

      <div className="evidence-stage">
        <div className="evidence-stage-heading">
          <h4>{t(
            '02 / Alternative verification routes',
            '02 / 替代验证路径'
          )}</h4>

          <Status
            zh={zh}
            value={verification.alternative_route_status}
          />
        </div>

        <div className="evidence-route-grid">
          {Object.entries(routes).map(
            ([name, value]) => {
              const data = obj(value)

              return (
                <button
                  type="button"
                  key={name}
                  className={
                    'evidence-route ' +
                    (selected === name ? 'active' : '')
                  }
                  onClick={() => setSelected(name)}
                >
                  <small>{zh ? knowledgeStatus(name, zh) : name.toUpperCase()}</small>

                  <strong>{label(name)}</strong>

                  <Status zh={zh} value={data.status}/>

                  <span>
                    {data.applicable === true
                      ? t('Applicable', '适用')
                      : data.applicable === false
                        ? t('Not applicable', '不适用')
                        : t('Applicability unknown', '适用性未知')}
                  </span>

                  <span>
                    {t('Contradiction', '矛盾')}:
                    {' '}{knowledgeStatus(data.contradiction, zh)}
                  </span>

                  <small>{t(
                    'Inspect route →',
                    '检查路径 →'
                  )}</small>
                </button>
              )
            }
          )}
        </div>

        <details className="evidence-route-detail">
          <summary>
            {label(selected)} — {t(
              'Actual route data', '实际路径数据'
            )}
          </summary>

          <pre>{JSON.stringify(route, null, 2)}</pre>
        </details>
      </div>

      <div className="evidence-arrow">↓</div>

      <div className="evidence-gate">
        <small>{t(
          '03 / Acceptance decision gate',
          '03 / 接受决策门控'
        )}</small>

        <h3>
          {authorized === true
            ? t('Acceptance authorized', '已授权接受')
            : authorized === false
              ? t('Acceptance not authorized', '未授权接受')
              : t('Authorization not reported', '未报告授权状态')}
        </h3>

        <p>
          {knowledgeStatus(verification.verification_logic, zh)}
        </p>

        <div className="evidence-check-grid">
          <article className="evidence-check">
            <small>{t(
              'Successful routes', '成功路径'
            )}</small>
            <strong>
              {Array.isArray(
                verification.successful_routes
              ) ? successful.length : '—'}
            </strong>
          </article>

          <article className="evidence-check">
            <small>{t(
              'Contradictory routes', '矛盾路径'
            )}</small>
            <strong>
              {Array.isArray(
                verification.contradictory_routes
              ) ? contradictions.length : '—'}
            </strong>
          </article>

          <article className="evidence-check">
            <small>{t(
              'Unresolved common checks', '未解决公共检查'
            )}</small>
            <strong>
              {Array.isArray(
                verification.unresolved_common_checks
              ) ? unresolved.length : '—'}
            </strong>
          </article>
        </div>

        {unresolved.length > 0 && (
          <div className="evidence-unresolved">
            <strong>{t(
              'Remaining verification requirements',
              '剩余验证要求'
            )}</strong>

            {unresolved.map((item, i) => (
              <div key={i}>
                ○ {label(String(item))}
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="vmb-verification-boundary">
        <h4>{t(
          'Verification provenance',
          '验证溯源'
        )}</h4>

        {([
          [t("Assessment origin", "评估来源"),
            verification.assessment_origin],
          [t("Independent review", "独立审查"),
            verification.independent_review],
          [t("All checks passed", "全部检查通过"),
            verification.all_checks_passed],
          [t("Acceptance authorized", "结论接受授权"),
            authorized]
        ] as [string, unknown][]).map(
          ([name, value]) => (
            <div className="library-status" key={name}>
              <span>{name}</span>
              <strong>{knowledgeStatus(value, zh)}</strong>
            </div>
          )
        )}
      </div>

      <details>
        <summary>{t(
          'Full verification response',
          '完整验证响应'
        )}</summary>

        <pre>{JSON.stringify(
          verification, null, 2
        )}</pre>
      </details>

      <p className="studio-muted">
        {t(
          'All verification statuses originate from the backend. A model-derived candidate is not automatically an independently verified fact.',
          '所有验证状态均来自后端。模型候选结论不自动构成独立验证的事实。'
        )}
      </p>
    </section>
  )
}
