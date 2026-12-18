import { useState } from 'react'
import api, { getErrorMessage } from '../api'
import StepLayout from '../components/StepLayout'

function GithubStep({ onContinue }) {
  const [githubUrl, setGithubUrl] = useState('')
  const [contents, setContents] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  function handleUrlChange(event) {
    setGithubUrl(event.target.value)
    setContents(null)
    setError('')
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setContents(null)

    try {
      const { data } = await api.get('/github-contents', {
        params: { github_url: githubUrl.trim() },
      })

      const fileCount = Object.values(data.contents).reduce(
        (total, files) => total + Object.keys(files).length,
        0,
      )
      if (fileCount === 0) {
        throw new Error('No README or text files were found in this profile')
      }
      setContents(data.contents)
    } catch (fetchError) {
      setError(getErrorMessage(fetchError, 'Could not fetch GitHub contents'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <StepLayout
      title="Start with a GitHub profile"
    >
      <form className="step-form" onSubmit={handleSubmit}>
        <label htmlFor="github-url">GitHub profile URL</label>
        <input
          id="github-url"
          className="text-input"
          type="url"
          value={githubUrl}
          onChange={handleUrlChange}
          placeholder="https://github.com/username"
          disabled={loading}
          required
        />

        {error && <p className="error-message">{error}</p>}

        {contents ? (
          <>
            <p className="success-message">
              Found {Object.keys(contents).length} repositories
            </p>
            <button type="button" className="button primary" onClick={() => onContinue(contents)}>
              Continue
            </button>
          </>
        ) : (
          <button type="submit" className="button primary" disabled={loading || !githubUrl.trim()}>
            {loading && <span className="spinner" aria-hidden="true" />}
            {loading ? 'Fetching repositories...' : 'Fetch repositories'}
          </button>
        )}
      </form>
    </StepLayout>
  )
}

export default GithubStep
