export default function DisclaimerModal({ onAccept }) {
  return (
    <div className="modal-overlay">
      <div className="modal-box">
        <div className="modal-title">🩸 IntelliBlood</div>
        <div className="modal-sub">AI-Powered Blood Test Analysis Platform</div>

        <div className="disclaimer">
          <strong>⚠️ Medical Disclaimer</strong>
          <br /><br />
          This application uses Artificial Intelligence to analyze blood test reports.
          The results are intended for <strong>educational and informational purposes only</strong>
          and do <strong>NOT</strong> constitute medical advice, diagnosis, or treatment.
          <br /><br />
          Always consult a qualified healthcare professional for medical decisions.
          Do not use this tool as a substitute for professional medical care.
        </div>

        <button
          className="btn btn-primary"
          onClick={onAccept}
          id="disclaimer-accept-btn"
        >
          ✓ &nbsp; I Understand — Continue
        </button>
      </div>
    </div>
  )
}
