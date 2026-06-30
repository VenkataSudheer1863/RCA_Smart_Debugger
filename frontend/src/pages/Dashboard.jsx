import React, { useState, useEffect, useRef, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  RefreshCw, Plus, FolderGit2, MoreVertical, Pencil, Trash2,
  Check, X, FileCode2, Database, Activity, Search, ChevronDown,
  FolderOpen,
} from 'lucide-react'
import { listProjects, createProject, deleteProject, renameProject } from '../services/api'
import ProjectForm from '../components/ProjectForm'
import Header from '../components/Header'
import { useToast } from '../context/ToastContext'
import './Dashboard.css'

const fadeUp = {
  initial: { opacity: 0, y: 16 },
  animate: { opacity: 1, y: 0, transition: { duration: 0.45, ease: [.25, .1, .25, 1] } },
}
const stagger = { animate: { transition: { staggerChildren: 0.06 } } }

/* ── Stat Card ─────────────────────────────────────────── */
function StatCard({ icon: Icon, label, value, color, delay }) {
  return (
    <motion.div
      className="stat-card"
      variants={fadeUp}
      transition={{ delay }}
      whileHover={{ y: -3 }}
    >
      <div className="stat-card-icon" style={{ background: `${color}18`, color }}>
        <Icon size={20} />
      </div>
      <div className="stat-card-body">
        <span className="stat-card-label">{label}</span>
        <span className="stat-card-value">{value}</span>
      </div>
    </motion.div>
  )
}

/* ── Project Card ──────────────────────────────────────── */
function ProjectCard({ project, index, onDelete, onRename, onClick }) {
  const [menuOpen, setMenuOpen] = useState(false)
  const [renaming, setRenaming] = useState(false)
  const [renameVal, setRenameVal] = useState(project.name)
  const menuRef = useRef(null)

  // Close menu on outside click
  useEffect(() => {
    if (!menuOpen) return
    const handler = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(false)
    }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [menuOpen])

  const handleRenameSubmit = (e) => {
    e.preventDefault()
    if (renameVal.trim() && renameVal.trim() !== project.name) {
      onRename(project.name, renameVal.trim())
    }
    setRenaming(false)
  }

  const handleCardClick = (e) => {
    if (renaming || menuOpen) return
    onClick()
  }

  return (
    <motion.div
      className="proj-card"
      variants={fadeUp}
      custom={index}
      whileHover={{ y: -3 }}
      onClick={handleCardClick}
    >
      <div className="proj-card-top-border" />

      {/* Card header row */}
      <div className="proj-card-header">
        <div className="proj-card-icon-box">
          <FolderGit2 size={20} />
        </div>
        <div className="proj-card-menu-wrap" ref={menuRef}>
          <button
            className="proj-card-menu-btn"
            onClick={e => { e.stopPropagation(); setMenuOpen(v => !v) }}
            aria-label="Project options"
          >
            <MoreVertical size={16} />
          </button>
          <AnimatePresence>
            {menuOpen && (
              <motion.div
                className="proj-card-dropdown"
                initial={{ opacity: 0, scale: 0.9, y: -6 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.9, y: -6 }}
                transition={{ duration: 0.14 }}
                onClick={e => e.stopPropagation()}
              >
                <button className="dropdown-item" onClick={() => { setRenaming(true); setMenuOpen(false) }}>
                  <Pencil size={14} /> Rename
                </button>
                <button className="dropdown-item danger" onClick={() => { onDelete(project); setMenuOpen(false) }}>
                  <Trash2 size={14} /> Delete
                </button>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

      {/* Name / rename */}
      <div className="proj-card-body">
        {renaming ? (
          <form onSubmit={handleRenameSubmit} onClick={e => e.stopPropagation()} className="rename-form">
            <input
              className="rename-input"
              value={renameVal}
              onChange={e => setRenameVal(e.target.value)}
              autoFocus
              onKeyDown={e => { if (e.key === 'Escape') setRenaming(false) }}
            />
            <button type="submit" className="rename-btn rename-confirm" title="Confirm">
              <Check size={14} />
            </button>
            <button type="button" className="rename-btn rename-cancel" title="Cancel" onClick={() => setRenaming(false)}>
              <X size={14} />
            </button>
          </form>
        ) : (
          <h3 className="proj-card-name">{project.name}</h3>
        )}
        {project.repo_url && (
          <span className="proj-card-repo">{project.repo_url.replace('https://github.com/', '')}</span>
        )}
      </div>

      {/* Stats row */}
      <div className="proj-card-stats">
        <div className="proj-card-stat">
          <span className="proj-card-stat-val">{project.stats?.files_parsed ?? 0}</span>
          <span className="proj-card-stat-lbl"><FileCode2 size={10} /> Files</span>
        </div>
        <div className="proj-card-stat-divider" />
        <div className="proj-card-stat">
          <span className="proj-card-stat-val">{project.stats?.business_rules ?? 0}</span>
          <span className="proj-card-stat-lbl"><Activity size={10} /> Rules</span>
        </div>
        <div className="proj-card-stat-divider" />
        <div className="proj-card-stat">
          <span className="proj-card-stat-val">{project.stats?.embeddings ?? 0}</span>
          <span className="proj-card-stat-lbl"><Database size={10} /> Vectors</span>
        </div>
      </div>

      {/* Footer badges */}
      <div className="proj-card-footer">
        {project.code_indexed && (
          <span className="proj-footer-badge badge-indexed">✓ Indexed</span>
        )}
        {project.context_built && (
          <span className="proj-footer-badge badge-ready">⚡ Context Ready</span>
        )}
      </div>
    </motion.div>
  )
}

/* ── Delete Confirm Modal ──────────────────────────────── */
function DeleteModal({ project, onConfirm, onCancel }) {
  return (
    <div className="modal-overlay" onClick={onCancel}>
      <motion.div
        className="modal-card glass"
        onClick={e => e.stopPropagation()}
        initial={{ opacity: 0, scale: 0.9, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.9, y: 20 }}
        transition={{ duration: 0.2 }}
        style={{ textAlign: 'center', maxWidth: '420px' }}
      >
        <div className="modal-accent" />
        <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>🗑️</div>
        <h2 className="modal-title" style={{ marginBottom: '0.75rem' }}>Delete Project?</h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)', marginBottom: '2rem', lineHeight: 1.6 }}>
          This will permanently delete <strong style={{ color: 'var(--text-primary)' }}>{project.name}</strong> and all its data. This action cannot be undone.
        </p>
        <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'center' }}>
          <button className="btn" onClick={onCancel}>Cancel</button>
          <motion.button
            className="btn btn-danger"
            onClick={onConfirm}
            whileTap={{ scale: 0.96 }}
          >
            <Trash2 size={14} /> Delete
          </motion.button>
        </div>
      </motion.div>
    </div>
  )
}

/* ── Dashboard ─────────────────────────────────────────── */
function Dashboard() {
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [search, setSearch] = useState('')
  const [sortBy, setSortBy] = useState('name')
  const navigate = useNavigate()
  const { toast } = useToast()

  const loadProjects = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    else setRefreshing(true)
    try {
      const response = await listProjects()
      setProjects(response.data.projects || [])
    } catch (error) {
      console.error('Error loading projects:', error)
      toast('Failed to load projects', 'error')
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [toast])

  useEffect(() => { loadProjects() }, [loadProjects])

  const handleCreateProject = async (projectData) => {
    try {
      const response = await createProject(projectData)
      setShowCreateForm(false)
      const ai = response.data.auto_ingest
      if (ai?.status === 'success') {
        toast(`Project created — ${ai.files_parsed} files parsed, ${ai.issues_synced ?? 0} issues synced`, 'success')
      } else {
        toast('Project created successfully', 'success')
      }
      loadProjects(true)
      return response
    } catch (error) {
      console.error('Error creating project:', error)
      throw error
    }
  }

  const handleDeleteConfirm = async () => {
    if (!deleteTarget) return
    try {
      await deleteProject(deleteTarget.name)
      toast(`Project "${deleteTarget.name}" deleted`, 'success')
      setDeleteTarget(null)
      loadProjects(true)
    } catch (err) {
      toast('Failed to delete project', 'error')
    }
  }

  const handleRename = async (oldName, newName) => {
    try {
      await renameProject(oldName, newName)
      toast(`Project renamed to "${newName}"`, 'success')
      loadProjects(true)
    } catch (err) {
      const msg = err.response?.data?.detail || 'Failed to rename project'
      toast(msg, 'error')
    }
  }

  // Derived list
  const filtered = projects
    .filter(p => p.name.toLowerCase().includes(search.toLowerCase()))
    .sort((a, b) => {
      if (sortBy === 'name') return a.name.localeCompare(b.name)
      if (sortBy === 'files') return (b.stats?.files_parsed ?? 0) - (a.stats?.files_parsed ?? 0)
      return 0
    })

  const totalFiles = projects.reduce((s, p) => s + (p.stats?.files_parsed ?? 0), 0)
  const totalRules = projects.reduce((s, p) => s + (p.stats?.business_rules ?? 0), 0)

  if (loading) {
    return (
      <div className="dashboard-page">
        <Header />
        <div className="container">
          <div className="loading">
            <div className="spinner" />
            <p>Loading projects...</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="dashboard-page">
      <Header />

      <div className="container">
        <motion.div variants={stagger} initial="initial" animate="animate">

          {/* ── Title Row ── */}
          <motion.div className="dash-title-row" variants={fadeUp}>
            <div>
              <h1 className="dash-title">Projects</h1>
              <p className="dash-subtitle">Manage your AI-powered debugging projects</p>
            </div>
            <div className="dash-title-actions">
              <motion.button
                className="btn btn-ghost btn-icon"
                onClick={() => loadProjects(true)}
                disabled={refreshing}
                title="Refresh"
                whileTap={{ scale: 0.96 }}
              >
                <RefreshCw size={16} className={refreshing ? 'spin-icon' : ''} />
              </motion.button>
              <motion.button
                className="btn btn-primary"
                onClick={() => setShowCreateForm(true)}
                whileTap={{ scale: 0.96 }}
              >
                <Plus size={16} /> New Project
              </motion.button>
            </div>
          </motion.div>

          {/* ── Stat Cards ── */}
          <motion.div className="stat-cards-row" variants={stagger}>
            <StatCard icon={FolderOpen} label="Total Projects" value={projects.length} color="#E30613" delay={0} />
            <StatCard icon={FileCode2} label="Files Parsed" value={totalFiles.toLocaleString()} color="#3b82f6" delay={0.05} />
            <StatCard icon={Activity} label="Business Rules" value={totalRules.toLocaleString()} color="#10b981" delay={0.1} />
          </motion.div>

          {/* ── Search / Filter Toolbar ── */}
          <motion.div className="dash-toolbar card" variants={fadeUp}>
            <div className="dash-search-wrap">
              <Search size={15} className="dash-search-icon" />
              <input
                className="dash-search-input"
                placeholder="Search projects…"
                value={search}
                onChange={e => setSearch(e.target.value)}
              />
            </div>
            <div className="dash-filter-wrap">
              <span className="dash-filter-label">Sort</span>
              <div className="dash-select-wrap">
                <select
                  className="dash-select"
                  value={sortBy}
                  onChange={e => setSortBy(e.target.value)}
                >
                  <option value="name">Name</option>
                  <option value="files">Files</option>
                </select>
                <ChevronDown size={13} className="dash-select-chevron" />
              </div>
            </div>
          </motion.div>

          {/* ── Project Grid ── */}
          {filtered.length === 0 ? (
            <motion.div className="projects-empty" variants={fadeUp}>
              {search ? (
                <>
                  <div className="projects-empty-icon">🔍</div>
                  <h3 className="projects-empty-title">No matching results</h3>
                  <p className="projects-empty-text">No projects match "{search}". Try a different search term.</p>
                </>
              ) : (
                <>
                  <motion.div
                    className="projects-empty-icon"
                    animate={{ y: [0, -8, 0] }}
                    transition={{ duration: 3, repeat: Infinity, ease: 'easeInOut' }}
                  >
                    🚀
                  </motion.div>
                  <h3 className="projects-empty-title">No projects yet</h3>
                  <p className="projects-empty-text">
                    Create your first project to start using AI-powered root cause analysis.
                  </p>
                  <motion.button
                    className="btn btn-primary btn-lg"
                    onClick={() => setShowCreateForm(true)}
                    whileTap={{ scale: 0.96 }}
                  >
                    <Plus size={16} /> Create Your First Project
                  </motion.button>
                </>
              )}
            </motion.div>
          ) : (
            <motion.div className="projects-grid" variants={stagger}>
              {filtered.map((project, index) => (
                <ProjectCard
                  key={project.name}
                  project={project}
                  index={index}
                  onClick={() => navigate(`/project/${project.name}`)}
                  onDelete={setDeleteTarget}
                  onRename={handleRename}
                />
              ))}
            </motion.div>
          )}

        </motion.div>
      </div>

      {/* ── Modals ── */}
      <AnimatePresence>
        {showCreateForm && (
          <ProjectForm
            onSubmit={handleCreateProject}
            onCancel={() => setShowCreateForm(false)}
          />
        )}
      </AnimatePresence>

      <AnimatePresence>
        {deleteTarget && (
          <DeleteModal
            project={deleteTarget}
            onConfirm={handleDeleteConfirm}
            onCancel={() => setDeleteTarget(null)}
          />
        )}
      </AnimatePresence>
    </div>
  )
}

export default Dashboard
