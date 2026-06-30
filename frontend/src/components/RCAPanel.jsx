import React, { useMemo } from 'react'
import { motion } from 'framer-motion'
import { Microscope, MapPin, Search, BarChart3, CheckCircle, Code2 } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import { generateDiff } from '../utils/diffHighlight'
import './RCAPanel.css'

const fadeUp = {
  initial: { opacity: 0, y: 16 },
  animate: { opacity: 1, y: 0, transition: { duration: 0.45, ease: [.25,.1,.25,1] } },
}

function RCAPanel({ rca }) {
  if (!rca) return null

  // Generate diff highlighting
  const diff = useMemo(() => {
    if (rca.existing_code_snippet && rca.suggested_code_snippet) {
      return generateDiff(rca.existing_code_snippet, rca.suggested_code_snippet);
    }
    return null;
  }, [rca.existing_code_snippet, rca.suggested_code_snippet]);

  return (
    <motion.div className="rca glass" initial="initial" animate="animate" variants={{ animate: { transition: { staggerChildren: 0.08 } } }}>
      <div className="rca-accent" />

      <motion.div className="rca-head" variants={fadeUp}>
        <div className="rca-head-left">
          <Microscope size={20} className="rca-head-icon" />
          <h2 className="rca-head-title">Root Cause Analysis</h2>
        </div>
        <div className="rca-head-right">
          <span className="rca-confidence">{(rca.confidence_score * 100).toFixed(0)}% confidence</span>
          {rca.fix_type && <span className={`badge badge-${rca.fix_type?.toLowerCase()}`}>{rca.fix_type}</span>}
        </div>
      </motion.div>

      <div className="rca-body">
        {/* Impacted Location */}
        <motion.div className="rca-block" variants={fadeUp}>
          <h3 className="rca-block-title"><MapPin size={15} /> Impacted Location</h3>
          <div className="rca-location-grid">
            {[
              { label: 'File', value: rca.impacted_file },
              { label: 'Method', value: rca.impacted_method },
              { label: 'Code Pointer', value: rca.code_pointer },
            ].map((item, i) => (
              <div key={i} className="rca-loc-item">
                <span className="rca-loc-label">{item.label}</span>
                <code className="rca-loc-value">{item.value}</code>
              </div>
            ))}
          </div>
        </motion.div>

        {/* Root Cause */}
        <motion.div className="rca-block" variants={fadeUp}>
          <h3 className="rca-block-title"><Search size={15} /> Root Cause</h3>
          <div className="rca-box rca-box-red">
            <span className="rca-box-label">Type</span>
            <div className="rca-box-text markdown-text">
              <ReactMarkdown>{rca.root_cause_type || 'N/A'}</ReactMarkdown>
            </div>
          </div>
        </motion.div>

        {/* Analysis */}
        <motion.div className="rca-block" variants={fadeUp}>
          <h3 className="rca-block-title"><BarChart3 size={15} /> Analysis</h3>
          <div className="rca-analysis-grid">
            <div className="rca-box rca-box-amber">
              <span className="rca-box-label">Current Logic</span>
              <div className="rca-box-text markdown-text">
                <ReactMarkdown>{rca.current_logic || 'N/A'}</ReactMarkdown>
              </div>
            </div>
            <div className="rca-box rca-box-blue">
              <span className="rca-box-label">Expected Business Logic</span>
              <div className="rca-box-text markdown-text">
                <ReactMarkdown>{rca.business_expected_logic || 'N/A'}</ReactMarkdown>
              </div>
            </div>
          </div>
        </motion.div>

        {/* Resolution */}
        <motion.div className="rca-block" variants={fadeUp}>
          <h3 className="rca-block-title"><CheckCircle size={15} /> Resolution</h3>
          <div className="rca-box rca-box-green">
            <span className="rca-box-label">Recommended Fix</span>
            <div className="rca-box-text markdown-text">
              <ReactMarkdown>{rca.resolution_logic || 'N/A'}</ReactMarkdown>
            </div>
          </div>
        </motion.div>

        {/* Suggested Code */}
        {rca.suggested_code_snippet && (
          <motion.div className="rca-block" variants={fadeUp}>
            <h3 className="rca-block-title"><Code2 size={15} /> Code Comparison</h3>
            
            <div className="rca-code-comparison">
              {/* Existing Code */}
              {rca.existing_code_snippet && diff ? (
                <div className="rca-code-section">
                  <div className="rca-code-header rca-code-header-existing">
                    <span className="rca-code-label">Existing Code</span>
                  </div>
                  <div className="rca-code rca-code-existing">
                    <pre>
                      {diff.existing.map((line, idx) => (
                        <div key={idx} className={`code-line code-line-${line.type}`}>
                          <span className="line-number">{line.lineNum}</span>
                          <code>{line.content || '\n'}</code>
                        </div>
                      ))}
                    </pre>
                  </div>
                </div>
              ) : null}
              
              {/* Suggested Code */}
              <div className="rca-code-section">
                <div className="rca-code-header rca-code-header-suggested">
                  <span className="rca-code-label">Suggested Fix</span>
                </div>
                <div className="rca-code rca-code-suggested">
                  <pre>
                    {diff ? (
                      diff.suggested.map((line, idx) => (
                        <div key={idx} className={`code-line code-line-${line.type}`}>
                          <span className="line-number">{line.lineNum}</span>
                          <code>{line.content || '\n'}</code>
                        </div>
                      ))
                    ) : (
                      <code>{rca.suggested_code_snippet}</code>
                    )}
                  </pre>
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </div>
    </motion.div>
  )
}

export default RCAPanel