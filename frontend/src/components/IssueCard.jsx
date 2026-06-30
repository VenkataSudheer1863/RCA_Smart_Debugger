import React from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Folder, Calendar, Microscope, CheckCircle2 } from 'lucide-react'
import './IssueCard.css'

function IssueCard({ ticket, projectName, onAnalyze }) {
  const navigate = useNavigate()

  const getPriorityClass = (priority) => {
    const p = priority?.toLowerCase()
    if (p === 'high' || p === 'critical') return 'badge-high'
    if (p === 'medium') return 'badge-medium'
    return 'badge-low'
  }

  const formatDate = (dateString) => {
    if (!dateString) return ''
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short', day: 'numeric', year: 'numeric'
    })
  }

  const cleanDescription = (desc) => {
    if (!desc) return ''
    let cleaned = desc
      .replace(/^#+\s*/gm, '')
      .replace(/\[([^\]]+)\]\([^\)]+\)/g, '$1')
      .replace(/```[\s\S]*?```/g, '')
      .replace(/`([^`]+)`/g, '$1')
      .replace(/\*\*([^\*]+)\*\*/g, '$1')
      .replace(/\*([^\*]+)\*/g, '$1')
      .replace(/_{2,}([^_]+)_{2,}/g, '$1')
      .replace(/^[-*]\s+/gm, '')
      .trim()
    const firstSentence = cleaned.split(/[.!?]\s+/)[0]
    return firstSentence.substring(0, 150) + (firstSentence.length > 150 ? '...' : '')
  }

  const isAnalyzed = ticket.rca_analyzed === true

  return (
    <motion.div
      className={`icard glass${isAnalyzed ? ' icard-analyzed' : ''}`}
      onClick={() => navigate(`/project/${projectName}/issue/${ticket.ticket_id}`)}
      whileHover={{ y: -4, transition: { duration: 0.2 } }}
    >
      <div className="icard-accent" />

      <div className="icard-top">
        <code className="icard-id">{ticket.ticket_id}</code>
        <div className="icard-badges">
          <span className={`badge ${ticket.state === 'open' ? 'badge-open' : 'badge-closed'}`}>
            {ticket.state}
          </span>
          {ticket.priority && (
            <span className={`badge ${getPriorityClass(ticket.priority)}`}>
              {ticket.priority}
            </span>
          )}
        </div>
      </div>

      <h3 className="icard-title">{ticket.summary}</h3>

      {ticket.description && (
        <p className="icard-desc">{cleanDescription(ticket.description)}</p>
      )}

      <div className="icard-meta">
        {ticket.module && (
          <span className="icard-meta-item"><Folder size={12} /> {ticket.module}</span>
        )}
        {ticket.created_at && (
          <span className="icard-meta-item"><Calendar size={12} /> {formatDate(ticket.created_at)}</span>
        )}
      </div>

      {ticket.labels && ticket.labels.length > 0 && (
        <div className="icard-labels">
          {ticket.labels.map((label, idx) => (
            <span key={idx} className="icard-label">{label}</span>
          ))}
        </div>
      )}

      {/* Show Analyze button only for unanalyzed tickets */}
      {isAnalyzed ? (
        <div className="icard-analyzed-badge">
          <CheckCircle2 size={13} /> RCA Completed
        </div>
      ) : (
        <motion.button
          className="btn btn-sm icard-analyze"
          onClick={(e) => { e.stopPropagation(); onAnalyze() }}
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.97 }}
        >
          <Microscope size={12} /> Analyze
        </motion.button>
      )}
    </motion.div>
  )
}

export default IssueCard
