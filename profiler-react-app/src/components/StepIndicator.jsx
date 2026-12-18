const STEPS = ['GitHub profile', 'Upload CV', 'Match']

function StepIndicator({ currentStep }) {
  return (
    <ol className="step-indicator">
      {STEPS.map((label, index) => {
        const stepNumber = index + 1
        const state =
          stepNumber < currentStep ? 'done' : stepNumber === currentStep ? 'active' : 'upcoming'

        return (
          <li key={label} className={`step-indicator-item ${state}`}>
            <span className="step-indicator-dot">{state === 'done' ? '✓' : stepNumber}</span>
            <span className="step-indicator-label">{label}</span>
          </li>
        )
      })}
    </ol>
  )
}

export default StepIndicator
