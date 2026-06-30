import React from 'react'
import { motion } from 'framer-motion'
import { FlaskConical, CheckCircle2, AlertTriangle, XCircle } from 'lucide-react'
import './TestCasePanel.css'

const fadeUp = {
  initial: { opacity: 0, y: 16 },
  animate: { opacity: 1, y: 0, transition: { duration: 0.45, ease: [.25,.1,.25,1] } },
}

const TYPE_META = {
  happy_path:   { label: 'Happy Path',   Icon: CheckCircle2,   cls: 'tc-happy'   },
  edge_case:    { label: 'Edge Case',    Icon: AlertTriangle,  cls: 'tc-edge'    },
  failure_case: { label: 'Failure Case', Icon: XCircle,        cls: 'tc-failure' },
}

function TestCasePanel({ testCases }) {
  if (!testCases) return null

  const { scenario_title, scenario_description, test_cases = [] } = testCases

  return (
    <motion.div
      className="tc-panel glass"
      initial="initial"
      animate="animate"
      variants={{ animate: { transition: { staggerChildren: 0.08 } } }}
    >
      <div className="tc-accent" />

      {/* Header */}
      <motion.div className="tc-head" variants={fadeUp}>
        <div className="tc-head-left">
          <FlaskConical size={20} className="tc-head-icon" />
          <h2 className="tc-head-title">Test Cases</h2>
        </div>
        <span className="tc-badge">{test_cases.length} test cases</span>
      </motion.div>

      {/* Scenario */}
      <motion.div className="tc-scenario" variants={fadeUp}>
        <span className="tc-scenario-label">Scenario</span>
        <h3 className="tc-scenario-title">{scenario_title}</h3>
        <p className="tc-scenario-desc">{scenario_description}</p>
      </motion.div>

      {/* Test Cases */}
      <div className="tc-list">
        {test_cases.map((tc, idx) => {
          const meta = TYPE_META[tc.test_type] || TYPE_META.happy_path
          const { Icon } = meta
          return (
            <motion.div key={idx} className={`tc-card ${meta.cls}`} variants={fadeUp}>
              <div className="tc-card-header">
                <Icon size={15} className="tc-card-icon" />
                <span className="tc-card-title">{tc.title}</span>
                <span className="tc-type-badge">{meta.label}</span>
              </div>

              <div className="tc-card-body">
                <div className="tc-steps">
                  <span className="tc-section-label">Steps</span>
                  <ol className="tc-steps-list">
                    {(tc.steps || []).map((step, si) => (
                      <li key={si}>{step}</li>
                    ))}
                  </ol>
                </div>

                <div className="tc-expected">
                  <span className="tc-section-label">Expected Result</span>
                  <p className="tc-expected-text">{tc.expected_result}</p>
                </div>
              </div>
            </motion.div>
          )
        })}
      </div>
    </motion.div>
  )
}

export default TestCasePanel
