import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowLeft, RefreshCw, Microscope, FileCode2, Database, Activity, FolderGit2, GitBranch } from 'lucide-react'
import { getProject, listTickets, runRCAAnalysis, syncGithubIssues } from '../services/api'
import IssueCard from '../components/IssueCard'
import Header from '../components/Header'
import { useToast } from '../context/ToastContext'
import './ProjectPage.css'

const stagger = { animate: { transition: { staggerChildren: 0.06 } } }
const fadeUp = {
  initial: { opacity: 0, y: 16 },
  animate: { opacity: 1, y: 0, transition: { duration: 0.45, ease: [.25,.1,.25,1] } },
}

function ProjectPage() {
  const { projectName } = useParams()
  const navigate = useNavigate()
  const { toast } = useToast()
  const [project, setProject] = useState(null)
  const [tickets, setTickets] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')
  const [analyzing, setAnalyzing] = useState(false)
  const [syncing, setSyncing] = useState(false)

  useEffect(() => { loadProjectData() }, [projectName])

  const loadProjectData = async () => {
    setLoading(true)
    try {
      const [projectRes, ticketsRes] = await Promise.all([
        getProject(projectName),
        listTickets(projectName)
      ])
      setProject(projectRes.data.project)
      setTickets(ticketsRes.data.tickets || [])
    } catch (error) {
      console.error('Error loading project:', error)
      setProject(null)
      setTickets([])
    } finally {
      setLoading(false)
    }
  }

  const handleRunRCA = async (ticketIds = null) => {
    setAnalyzing(true)
    try {
      await runRCAAnalysis(projectName, ticketIds)
      await loadProjectData()
      toast('RCA analysis completed successfully', 'success')
    } catch (error) {
      console.error('Error running RCA:', error)
      toast('Failed to run RCA analysis', 'error')
    } finally {
      setAnalyzing(false)
    }
  }

  const handleRunBulkRCA = async () => {
    // Only pass IDs of tickets that haven't been analyzed yet
    const unanalyzed = tickets.filter(t => !t.rca_analyzed).map(t => t.ticket_id)
    if (unanalyzed.length === 0) {
      toast('All tickets have already been analyzed', 'info')
      return
    }
    await handleRunRCA(unanalyzed)
  }

  const handleSyncJira = async () => {
    setSyncing(true)
    try {
      const res = await syncGithubIssues(projectName)
      await loadProjectData()
      const count = res.data?.synced ?? res.data?.issues_synced ?? 0
      toast(`Synced ${count} ticket${count !== 1 ? 's' : ''} from Jira`, 'success')
    } catch (error) {
      console.error('Error syncing Jira:', error)
      toast('Jira sync failed. Check your configuration.', 'error')
    } finally {
      setSyncing(false)
    }
  }

  const filteredTickets = tickets.filter(ticket => {
    if (filter === 'all') return true
    return ticket.state === filter
  })

  const openCount = tickets.filter(t => t.state === 'open').length
  const closedCount = tickets.filter(t => t.state === 'closed').length

  if (loading) {
    return (
      <div className="project-page">
        <Header />
        <div className="container">
          <div className="loading">
            <div className="spinner"></div>
            <p>Loading project...</p>
          </div>
        </div>
      </div>
    )
  }

  if (!project) {
    return (
      <div className="project-page">
        <Header />
        <div className="container">
          <motion.div initial="initial" animate="animate" variants={fadeUp}>
            <button className="btn btn-ghost back-link" onClick={() => navigate('/')}>
              <ArrowLeft size={16} /> Back to Dashboard
            </button>
            <div className="empty-issues glass">
              <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>❌</div>
              <h2>Project Not Found</h2>
              <p>The project "{projectName}" could not be found or failed to load.</p>
              <button className="btn btn-primary" onClick={() => navigate('/')}>
                Back to Dashboard
              </button>
            </div>
          </motion.div>
        </div>
      </div>
    )
  }

  return (
    <div className="project-page">
      <Header />

      <div className="container">
        <motion.div variants={stagger} initial="initial" animate="animate">

          {/* Back */}
          <motion.button className="btn btn-ghost back-link" onClick={() => navigate('/')} variants={fadeUp}>
            <ArrowLeft size={16} /> Back to Dashboard
          </motion.button>

          {/* ── Project Header ── */}
          <motion.section className="proj-header glass" variants={fadeUp}>
            <div className="proj-header-top">
              <div className="proj-header-info">
                <div className="proj-header-icon"><FolderGit2 size={24} /></div>
                <div>
                  <h1 className="proj-name">{projectName}</h1>
                  {project.repo_url && (
                    <div className="proj-repo"><GitBranch size={12} /> {project.repo_url}</div>
                  )}
                </div>
              </div>
              <div className="proj-header-actions">
                <motion.button
                  className="btn"
                  onClick={handleSyncJira}
                  disabled={syncing}
                  whileTap={{ scale: 0.96 }}
                  title="Sync Jira tickets"
                >
                  <RefreshCw size={14} className={syncing ? 'spin-icon' : ''} />
                  {syncing ? 'Syncing…' : 'Sync Jira'}
                </motion.button>
              </div>
            </div>

            <div className="proj-stats">
              <div className="proj-stat">
                <FileCode2 size={16} className="proj-stat-icon" />
                <div className="proj-stat-val">{project.stats?.files_parsed || 0}</div>
                <div className="proj-stat-lbl">Files Parsed</div>
              </div>
              <div className="proj-stat">
                <Database size={16} className="proj-stat-icon" />
                <div className="proj-stat-val">{project.stats?.embeddings || 0}</div>
                <div className="proj-stat-lbl">Embeddings</div>
              </div>
              <div className="proj-stat">
                <Activity size={16} className="proj-stat-icon" />
                <div className="proj-stat-val">{project.stats?.business_rules || 0}</div>
                <div className="proj-stat-lbl">Business Rules</div>
              </div>
            </div>
          </motion.section>

          {/* ── Issues Section ── */}
          <motion.section className="issues-section" variants={fadeUp}>
            <div className="issues-bar">
              <h2 className="issues-title">Jira Issues</h2>
              <div className="issues-controls">
                <div className="filter-group">
                  {['all', 'open', 'closed'].map(f => (
                    <button
                      key={f}
                      className={`filter-chip ${filter === f ? 'active' : ''}`}
                      onClick={() => setFilter(f)}
                    >
                      {f === 'all' ? `All (${tickets.length})` : f === 'open' ? `Open (${openCount})` : `Closed (${closedCount})`}
                    </button>
                  ))}
                </div>
                <div className="issues-actions">
                  <motion.button
                    className="btn btn-primary"
                    onClick={handleRunBulkRCA}
                    disabled={analyzing || tickets.filter(t => !t.rca_analyzed).length === 0}
                    whileTap={{ scale: 0.96 }}
                  >
                    <Microscope size={14} />
                    {analyzing
                      ? 'Analyzing...'
                      : `Run RCA${tickets.filter(t => !t.rca_analyzed).length > 0 ? ` (${tickets.filter(t => !t.rca_analyzed).length})` : ''}`
                    }
                  </motion.button>
                </div>
              </div>
            </div>

            {filteredTickets.length === 0 ? (
              <div className="empty-issues glass">
                <p>No Jira issues found. Use "Sync Jira" to pull issues from your Jira project.</p>
              </div>
            ) : (
              <motion.div className="issues-grid" variants={stagger}>
                {filteredTickets.map(ticket => (
                  <motion.div key={ticket.id} variants={fadeUp}>
                    <IssueCard
                      ticket={ticket}
                      projectName={projectName}
                      onAnalyze={() => handleRunRCA([ticket.ticket_id])}
                    />
                  </motion.div>
                ))}
              </motion.div>
            )}
          </motion.section>

        </motion.div>
      </div>
    </div>
  )
}

export default ProjectPage
