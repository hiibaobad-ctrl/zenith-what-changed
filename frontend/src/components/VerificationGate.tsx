import { ShieldCheck, ShieldAlert, ArrowDown } from 'lucide-react'

interface Props {
  candidate?: unknown
  gate?: unknown
  zh?: boolean
}

function formatValue(value: unknown): string {
  if (typeof value === 'string') return value
  return JSON.stringify(value, null, 2) ?? '—'
}

export default function VerificationGate({
  candidate,
  gate,
  zh = false
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en

  return (
    <section className="panel verification-panel" id="verification">
      <div className="eyebrow">
        {t("ATGR / VERIFICATION GATE", "ATGR / 验证门控")}
      </div>

      <div className="scientific-heading">
        <ShieldCheck size={26}/>
        <h2>{t('Verification Gate', '证据验证门控')}</h2>
      </div>

      <p>{t(
        'Separate proposed classifications from evidence-verified conclusions.',
        '区分候选分类与经过证据验证的结论。'
      )}</p>

      <div className="gate-stage">
        <small>{t('Candidate conclusion', '候选结论')}</small>
        {candidate === undefined ? (
          <h3>{t('Awaiting engine output', '等待引擎输出')}</h3>
        ) : (
          <pre>{formatValue(candidate)}</pre>
        )}
      </div>

      <div className="gate-arrow">
        <ArrowDown size={24}/>
      </div>

      <div className="gate-stage gate-assessment">
        <ShieldAlert size={26}/>
        <h3>{t('Evidence assessment', '证据评估')}</h3>

        {gate === undefined ? (
          <p>{t(
            'No live verification result has been received.',
            '尚未收到实时验证结果。'
          )}</p>
        ) : (
          <pre>{formatValue(gate)}</pre>
        )}
      </div>

      <div className="gate-arrow">
        <ArrowDown size={24}/>
      </div>

      <div className="gate-pending">
        <ShieldAlert size={22}/>
        <div>
          <strong>{t(
            'Verification status not established',
            '验证状态尚未确定'
          )}</strong>

          <p>{t(
            'A candidate must not be treated as verified without an interpretable verification result.',
            '在缺少可解释验证结果时，不应将候选结论视为已验证结论。'
          )}</p>
        </div>
      </div>
    </section>
  )
}
