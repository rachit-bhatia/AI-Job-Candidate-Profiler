import { useState } from 'react'
import StepIndicator from './components/StepIndicator'
import StepLayout from './components/StepLayout'
import GithubStep from './pages/GithubStep'
import CvUploadStep from './pages/CvUploadStep'
import './App.css'

function App() {
  const [currentStep, setCurrentStep] = useState(1)
  const [githubContents, setGithubContents] = useState(null)
  const [cvFilepath, setCvFilepath] = useState('')

  function handleGithubContinue(contents) {
    setGithubContents(contents)
    setCurrentStep(2)
  }

  function handleCvContinue(filepath) {
    setCvFilepath(filepath)
    setCurrentStep(3)
  }

  return (
    <main className="app">
      <header className="app-header">
        <h1>Candidate Profiler</h1>
        <StepIndicator currentStep={currentStep} />
      </header>

      {currentStep === 1 && <GithubStep onContinue={handleGithubContinue} />}
      {currentStep === 2 && <CvUploadStep onContinue={handleCvContinue} />}
      {currentStep === 3 && (
        <StepLayout title="Match against a job description">
          <p>
            Ready to match {Object.keys(githubContents).length} repositories and{' '}
            {cvFilepath.split('/').pop()}.
          </p>
        </StepLayout>
      )}
    </main>
  )
}

export default App
