import { useState } from 'react'
import api, { getErrorMessage } from '../api'
import StepLayout from '../components/StepLayout'

function CvUploadStep({ onContinue }) {
  const [file, setFile] = useState(null)
  const [cvFilepath, setCvFilepath] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  function handleFileChange(event) {
    setFile(event.target.files[0] ?? null)
    setCvFilepath('')
    setError('')
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setCvFilepath('')

    const formData = new FormData()
    formData.append('file', file)

    try {
      const { data } = await api.post('/upload-cv', formData)
      setCvFilepath(data.cv_filepath)
    } catch (uploadError) {
      setError(getErrorMessage(uploadError, 'CV upload failed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <StepLayout title="Upload the candidate's CV">
      <form className="step-form" onSubmit={handleSubmit}>
        <label htmlFor="cv-file">CV (PDF)</label>
        <input
          id="cv-file"
          className="text-input"
          type="file"
          accept="application/pdf"
          onChange={handleFileChange}
          disabled={loading}
          required
        />

        {error && <p className="error-message">{error}</p>}

        {cvFilepath ? (
          <>
            <p className="success-message">{file.name} uploaded.</p>
            <button type="button" className="button primary" onClick={() => onContinue(cvFilepath)}>
              Continue
            </button>
          </>
        ) : (
          <button type="submit" className="button primary" disabled={loading || !file}>
            {loading && <span className="spinner" aria-hidden="true" />}
            {loading ? 'Uploading...' : 'Upload CV'}
          </button>
        )}
      </form>
    </StepLayout>
  )
}

export default CvUploadStep
