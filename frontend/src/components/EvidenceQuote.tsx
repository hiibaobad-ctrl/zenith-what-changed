import {
  evidenceText,
  hasEvidenceTranslation
} from '../utils/evidenceI18n'

interface Props {
  quote: string
  zh: boolean
}

export default function EvidenceQuote({
  quote,
  zh
}: Props) {
  const translated =
    !zh && hasEvidenceTranslation(quote)

  return (
    <div className="bilingual-evidence">
      <blockquote>
        {evidenceText(quote, zh)}
      </blockquote>

      {translated && (
        <div className="evidence-language-note">
          <span>English translation</span>

          <details>
            <summary>View original Chinese</summary>

            <blockquote lang="zh-CN">
              {quote}
            </blockquote>
          </details>
        </div>
      )}

      {zh && (
        <small className="original-evidence-label">
          原始证据引文
        </small>
      )}
    </div>
  )
}
