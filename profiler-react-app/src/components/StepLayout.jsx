function StepLayout({ title, children }) {
  return (
    <section className="step-layout">
      <h3>{title}</h3>
      {children}
    </section>
  )
}

export default StepLayout
