import { useEffect } from 'react'

const MATCH_LABELS = {
  strong: { title: 'Strong match', tone: 'success' },
  moderate: { title: 'Moderate match', tone: 'warning' },
  weak: { title: 'Weak match', tone: 'danger' },
}

function getView(result, error) {
  if (error) {
    return { title: 'Matching failed', subtitle: error, tone: 'danger' }
  }

  if (result.partial_result) {
    return { title: 'Partial result', subtitle: result.partial_result_reason, tone: 'warning' }
  }

  const total = result.verified_req_count + result.weak_req_count + result.missing_req_count
  return {
    ...MATCH_LABELS[result.status],
    subtitle: `${total} job requirements were checked against the CV and GitHub projects.`,
  }
}

function ResultModal({ result, error, onClose }) {
  const { title, subtitle, tone } = getView(result, error)

  useEffect(() => {
    function handleKeyDown(event) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onClose])

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="result-title"
        onClick={(event) => event.stopPropagation()}
      >
        <h3 id="result-title" className={`modal-title ${tone}`}>
          {title}
        </h3>
        <p className="modal-subtitle">{subtitle}</p>

        {result && (
          <dl className="modal-stats">
            <div>
              <dt>Verified</dt>
              <dd>{result.verified_req_count}</dd>
            </div>
            <div>
              <dt>Weak evidence</dt>
              <dd>{result.weak_req_count}</dd>
            </div>
            <div>
              <dt>Missing</dt>
              <dd>{result.missing_req_count}</dd>
            </div>
          </dl>
        )}

        <button type="button" className="button primary" onClick={onClose}>
          Close
        </button>
      </div>
    </div>
  )
}

export default ResultModal
