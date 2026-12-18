import { useState } from 'react'
import StepIndicator from './components/StepIndicator'
import StepLayout from './components/StepLayout'
import GithubStep from './pages/GithubStep'
import './App.css'

function App() {
  const [currentStep, setCurrentStep] = useState(1)
  const [githubContents, setGithubContents] = useState(null)

  function handleGithubContinue(contents) {
    setGithubContents(contents)
    setCurrentStep(2)
  }

  return (
    <main className="app">
      <header className="app-header">
        <h1>Candidate Profiler</h1>
        <StepIndicator currentStep={currentStep} />
      </header>

      {currentStep === 1 && <GithubStep onContinue={handleGithubContinue} />}
      {currentStep === 2 && (
        <StepLayout
          title="Upload the candidate's CV"
          description={`GitHub contents loaded for ${Object.keys(githubContents).length} repositories.`}
        />
      )}
    </main>
  )
}

export default App
