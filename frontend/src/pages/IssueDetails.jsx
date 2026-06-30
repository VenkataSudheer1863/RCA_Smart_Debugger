import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowLeft, Microscope, Folder, Calendar, Hash, Tag, Activity } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import { getTicketDetails, runRCAAnalysis } from '../services/api'
import RCAPanel from '../components/RCAPanel'
import Header from '../components/Header'
import './IssueDetails.css'

const fadeUp = {
  initial: { opacity: 0, y: 16 },
  animate: { opacity: 1, y: 0, transition: { duration: 0.45, ease: [.25,.1,.25,1] } },
}

function IssueDetails() {
  const { projectName, ticketId } = useParams()
  const navigate = useNavigate()
  const [ticket, setTicket] = useState(null)
  const [loading, setLoading] = useState(true)
  const [analyzing, setAnalyzing] = useState(false)

  // Convert Jira syntax to proper Markdown for rendering
  const convertJiraToMarkdown = (desc) => {
    if (!desc) return '**No description provided**'
    
    let markdown = desc
      // Replace Jira headers (h1. h2. etc) with markdown headers
      .replace(/^h([1-6])\.\s+/gm, (match, level) => '#'.repeat(+level) + ' ')
      // Replace Jira bold (*text*) with markdown bold (**text**)
      .replace(/\*([^\*]+)\*/g, '**$1**')
      // Replace Jira code ({{code}}) with markdown code blocks
      .replace(/\{\{([^\}]+)\}\}/g, '`$1`')
      // Keep markdown links as-is
      // Replace Jira links [text|url] with markdown [text](url)
      .replace(/\[([^\]]+)\|([^\]]+)\]/g, '[$1]($2)')
      // Remove multiple newlines
      .replace(/\n{3,}/g, '\n\n')
      // Clean up whitespace
      .trim()
    
    return markdown
  }

  useEffect(() => { loadTicketDetails() }, [projectName, ticketId])

  const loadTicketDetails = async () => {
    try {
      const response = await getTicketDetails(projectName, ticketId)
      if (response.data && response.data.ticket) {
        setTicket(response.data.ticket)
      } else {
        console.error('Invalid response format:', response)
        setTicket(null)
      }
    } catch (error) {
      console.error('Error loading ticket:', error)
      if (error.response) {
        console.error('Error response:', error.response.data)
      }
      setTicket(null)
    } finally {
      setLoading(false)
    }
  }

  const handleRunRCA = async () => {
    setAnalyzing(true)
    try {
      await runRCAAnalysis(projectName, [ticketId])
      loadTicketDetails()
    } catch (error) {
      console.error('Error running RCA:', error)
      alert('Failed to run RCA analysis')
    } finally {
      setAnalyzing(false)
    }
  }

  const handleGenerateTests = async () => {
    setGeneratingTests(true)
    try {
      await generateTestCases(projectName, ticketId)
      loadTicketDetails()
    } catch (error) {
      console.error('Error generating test cases:', error)
      alert('Failed to generate test cases')
    } finally {
      setGeneratingTests(false)
    }
  }

  if (loading) {
    return (
      <div className="issue-page">
        <Header />
        <div className="container">
          <div className="loading">
            <div className="spinner"></div>
            <p>Loading issue details...</p>
          </div>
        </div>
      </div>
    )
  }

  if (!ticket) {
    return (
      <div className="issue-page">
        <Header />
        <div className="container">
          <motion.div initial="initial" animate="animate" variants={fadeUp}>
            <button className="btn btn-ghost back-link" onClick={() => navigate(`/project/${projectName}`)}>
              <ArrowLeft size={16} /> Back to {projectName}
            </button>
            <div className="empty-state glass">
              <div className="empty-icon">❌</div>
              <h2>Issue Not Found</h2>
              <p>The issue "{ticketId}" could not be found in project "{projectName}".</p>
              <p>It may have been deleted or the ID might be incorrect.</p>
              <button className="btn btn-primary" onClick={() => navigate(`/project/${projectName}`)}>
                Back to Project
              </button>
            </div>
          </motion.div>
        </div>
      </div>
    )
  }

  return (
    <div className="issue-page">
      <Header />

      <div className="container">
        <motion.div initial="initial" animate="animate" variants={{ animate: { transition: { staggerChildren: 0.08 } } }}>

          <motion.button className="btn btn-ghost back-link" onClick={() => navigate(`/project/${projectName}`)} variants={fadeUp}>
            <ArrowLeft size={16} /> Back to {projectName}
          </motion.button>

          {/* --- Issue Header --- */}
          <motion.div className="issue-hero glass" variants={fadeUp}>
            <div className="issue-hero-top">
              <div className="issue-hero-left">
                <code className="issue-ticket-id">{ticket.ticket_id}</code>
                <h1 className="issue-headline">{ticket.summary}</h1>
                <div className="issue-badges-row">
                  <span className={`badge ${ticket.state === 'open' ? 'badge-open' : 'badge-closed'}`}>
                    {ticket.state}
                  </span>
                  {ticket.priority && (
                    <span className={`badge badge-${ticket.priority?.toLowerCase()}`}>
                      {ticket.priority}
                    </span>
                  )}
                  {ticket.module && (
                    <span className="badge badge-module"><Folder size={10} /> {ticket.module}</span>
                  )}
                </div>
              </div>
              {!ticket.rca && (
                <motion.button className="btn btn-primary btn-lg" onClick={handleRunRCA} disabled={analyzing} whileTap={{ scale: 0.96 }}>
                  <Microscope size={16} />
                  {analyzing ? 'Analyzing...' : 'Run RCA Analysis'}
                </motion.button>
              )}

            </div>
          </motion.div>

          {/* --- Content Sections --- */}
          <motion.div className="issue-body" variants={fadeUp}>
            {/* Description */}
            <div className="issue-section glass">
              <h2 className="issue-section-title">Description</h2>
              <div className="issue-desc-text markdown-content">
                <ReactMarkdown>
                  {convertJiraToMarkdown(ticket.description)}
                </ReactMarkdown>
              </div>
            </div>

            {/* Labels */}
            {ticket.labels && ticket.labels.length > 0 && (
              <div className="issue-section glass">
                <h2 className="issue-section-title"><Tag size={16} /> Labels</h2>
                <div className="issue-labels-row">
                  {ticket.labels.map((label, idx) => (
                    <span key={idx} className="issue-label-chip">{label}</span>
                  ))}
                </div>
              </div>
            )}

            {/* Metadata */}
            <div className="issue-section glass issue-meta-section">
              <div className="issue-meta-grid">
                <div className="issue-meta-item">
                  <Calendar size={14} className="meta-icon" />
                  <span className="meta-lbl">Created</span>
                  <span className="meta-val">{ticket.created_at ? new Date(ticket.created_at).toLocaleString() : 'N/A'}</span>
                </div>
                <div className="issue-meta-item">
                  <Calendar size={14} className="meta-icon" />
                  <span className="meta-lbl">Updated</span>
                  <span className="meta-val">{ticket.updated_at ? new Date(ticket.updated_at).toLocaleString() : 'N/A'}</span>
                </div>
                {ticket.github_issue_number && (
                  <div className="issue-meta-item">
                    <Hash size={14} className="meta-icon" />
                    <span className="meta-lbl">GitHub Issue</span>
                    <span className="meta-val">#{ticket.github_issue_number}</span>
                  </div>
                )}
              </div>
            </div>
          </motion.div>

          {/* --- RCA Results --- */}
          {ticket.rca && (
            <motion.div variants={fadeUp}>
              <RCAPanel rca={ticket.rca} />
            </motion.div>
          )}


        </motion.div>
      </div>
    </div>
  )
}

export default IssueDetails