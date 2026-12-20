import { useState } from 'react'
import api, { getErrorMessage } from '../api'
import ResultModal from '../components/ResultModal'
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
      setError(
        getErrorMessage(matchError, 'Something went wrong while matching the candidate. Please try again.'),
      )
    } finally {
      setLoading(false)
    }
  }

  function handleCloseModal() {
    setResult(null)
    setError('')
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

        <button type="submit" className="button primary" disabled={loading || !jobDescription.trim()}>
          {loading && <span className="spinner" aria-hidden="true" />}
          {loading ? 'Matching...' : 'Match candidate profile'}
        </button>
      </form>

      {(result || error) && (
        <ResultModal result={result} error={error} onClose={handleCloseModal} />
      )}
    </StepLayout>
  )
}

export default MatchStep
