import { useState } from 'react'
import api, { getErrorMessage } from '../api'
import StepLayout from '../components/StepLayout'

function MatchStep({ githubContents, cvFilepath }) {
  const [jobDescription, setJobDescription] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    try {
      const { data } = await api.post('/match', {
        candidate_repos: githubContents,
        cv_filepath: cvFilepath,
        jd_text: jobDescription.trim(),
      })
      setResult(data.result)
    } catch (matchError) {
      setError(getErrorMessage(matchError, 'Matching failed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <StepLayout title="Match against a job description">
      <form className="step-form" onSubmit={handleSubmit}>
        <label htmlFor="job-description">Job description</label>
        <textarea
          id="job-description"
          className="text-input text-area"
          value={jobDescription}
          onChange={(event) => setJobDescription(event.target.value)}
          placeholder="Paste the full job description here"
          disabled={loading}
          required
        />

        {error && <p className="error-message">{error}</p>}
        {result && <p className="success-message">Match status: {result.status}</p>}

        <button type="submit" className="button primary" disabled={loading || !jobDescription.trim()}>
          {loading && <span className="spinner" aria-hidden="true" />}
          {loading ? 'Matching...' : 'Match candidate profile'}
        </button>
      </form>
    </StepLayout>
  )
}

export default MatchStep
