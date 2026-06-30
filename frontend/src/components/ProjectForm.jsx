import React, { useState, useRef, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { X, Check, Info, UploadCloud, FileText, Trash2 } from 'lucide-react'
import { ingestBusinessDocs } from '../services/api'
import './ProjectForm.css'

const ACCEPTED_TYPES = [
  '.pdf', '.doc', '.docx', '.txt', '.md', '.mmd',
  '.csv', '.xlsx', '.xls', '.rtf', '.html', '.htm',
]
const ACCEPT_ATTR = ACCEPTED_TYPES.join(',')

function FileChip({ file, onRemove }) {
  const ext = file.name.split('.').pop().toLowerCase()
  return (
    <div className="file-chip">
      <FileText size={13} className="file-chip-icon" />
      <span className="file-chip-name" title={file.name}>{file.name}</span>
      <span className="file-chip-size">({(file.size / 1024).toFixed(0)} KB)</span>
      <button
        type="button"
        className="file-chip-remove"
        onClick={() => onRemove(file.name)}
        title="Remove"
      >
        <X size={11} />
      </button>
    </div>
  )
}

function ProjectForm({ onSubmit, onCancel }) {
  const [formData, setFormData] = useState({
    name: '', repo_url: '', jira_project_key: '', description: '',
  })
  const [files, setFiles] = useState([])
  const [dragging, setDragging] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingStep, setLoadingStep] = useState('')
  const [projectCreated, setProjectCreated] = useState(false)
  const [createdProjectName, setCreatedProjectName] = useState('')
  const [docsResult, setDocsResult] = useState(null)
  const fileInputRef = useRef(null)

  // ── File handling ──────────────────────────────────────────────────────────
  const addFiles = useCallback((incoming) => {
    const valid = Array.from(incoming).filter(f => {
      const ext = '.' + f.name.split('.').pop().toLowerCase()
      return ACCEPTED_TYPES.includes(ext)
    })
    setFiles(prev => {
      const existingNames = new Set(prev.map(f => f.name))
      const fresh = valid.filter(f => !existingNames.has(f.name))
      return [...prev, ...fresh]
    })
  }, [])

  const removeFile = useCallback((name) => {
    setFiles(prev => prev.filter(f => f.name !== name))
  }, [])

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    setDragging(false)
    addFiles(e.dataTransfer.files)
  }, [addFiles])

  const handleDragOver = (e) => { e.preventDefault(); setDragging(true) }
  const handleDragLeave = () => setDragging(false)

  // ── Submit ─────────────────────────────────────────────────────────────────
  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    if (!formData.name) { setError('Project name is required'); return }
    if (!formData.repo_url) { setError('GitHub repository URL is required'); return }
    if (!formData.repo_url.startsWith('https://github.com/')) {
      setError('Invalid GitHub URL. Must start with https://github.com/')
      return
    }
    if (!formData.jira_project_key) { setError('Jira project key is required'); return }

    setLoading(true)
    try {
      // Step 1 — create project (repo clone + context + Jira sync)
      setLoadingStep('Creating project and cloning repository…')
      const response = await onSubmit(formData)
      const projectName = formData.name

      // Step 2 — upload documents (optional)
      let docsInfo = null
      if (files.length > 0) {
        setLoadingStep(`Uploading ${files.length} document${files.length > 1 ? 's' : ''} and extracting rules…`)
        try {
          const docsRes = await ingestBusinessDocs(projectName, files)
          docsInfo = docsRes.data
        } catch (docErr) {
          console.warn('Document upload failed (non-fatal):', docErr)
          docsInfo = { error: docErr.response?.data?.detail || 'Upload failed' }
        }
      }

      setDocsResult(docsInfo)
      setCreatedProjectName(projectName)
      setProjectCreated(true)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create project')
    } finally {
      setLoading(false)
      setLoadingStep('')
    }
  }

  // ── Success screen ─────────────────────────────────────────────────────────
  if (projectCreated) {
    return (
      <div className="modal-overlay" onClick={onCancel}>
        <motion.div
          className="modal-card glass"
          onClick={e => e.stopPropagation()}
          initial={{ opacity: 0, scale: 0.95, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95 }}
          transition={{ duration: 0.3 }}
        >
          <div className="modal-accent" />
          <button className="modal-close" onClick={onCancel}><X size={18} /></button>
          <div className="modal-success-icon"><Check size={32} /></div>
          <h2 className="modal-title">Project Created!</h2>
          <div className="webhook-box">
            <ul style={{ listStyle: 'none', padding: 0, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              <li>📝 <strong>Project:</strong> {createdProjectName}</li>
              <li>🔗 <strong>Repository:</strong> {formData.repo_url}</li>
              <li>🎫 <strong>Jira Key:</strong> {formData.jira_project_key.toUpperCase()}</li>
              {docsResult && !docsResult.error && (
                <li>📄 <strong>Rules extracted:</strong> {docsResult.rules_extracted ?? 0} from {files.length} document{files.length > 1 ? 's' : ''}</li>
              )}
              {docsResult?.error && (
                <li style={{ color: 'var(--warning)' }}>⚠️ Document upload: {docsResult.error}</li>
              )}
            </ul>
          </div>
          <button className="btn btn-primary btn-lg" style={{ width: '100%' }} onClick={onCancel}>
            Done
          </button>
        </motion.div>
      </div>
    )
  }

  // ── Form ───────────────────────────────────────────────────────────────────
  return (
    <div className="modal-overlay" onClick={onCancel}>
      <motion.div
        className="modal-card glass"
        onClick={e => e.stopPropagation()}
        initial={{ opacity: 0, scale: 0.95, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95 }}
        transition={{ duration: 0.3 }}
      >
        <div className="modal-accent" />
        <button className="modal-close" onClick={onCancel}><X size={18} /></button>
        <h2 className="modal-title">Create New Project</h2>

        <form onSubmit={handleSubmit} className="modal-form">
          {/* Project Name */}
          <div className="form-field">
            <label className="form-label">Project Name <span className="required">*</span></label>
            <input
              type="text"
              className="input"
              placeholder="e.g. Payment-Gateway-Analysis"
              value={formData.name}
              onChange={e => setFormData({ ...formData, name: e.target.value })}
              required
            />
          </div>

          {/* Repository URL */}
          <div className="form-field">
            <label className="form-label">Repository URL <span className="required">*</span></label>
            <input
              type="text"
              className="input"
              placeholder="https://github.com/username/repository"
              value={formData.repo_url}
              onChange={e => setFormData({ ...formData, repo_url: e.target.value })}
              required
            />
            <span className="form-hint"><Info size={11} /> Used for code analysis and context building</span>
          </div>

          {/* Jira Project Key */}
          <div className="form-field">
            <label className="form-label">Jira Project Key <span className="required">*</span></label>
            <input
              type="text"
              className="input"
              placeholder="e.g. PLAN, PROJ, KEY"
              value={formData.jira_project_key}
              onChange={e => setFormData({ ...formData, jira_project_key: e.target.value.toUpperCase() })}
              maxLength="10"
              required
            />
            <span className="form-hint"><Info size={11} /> Used for syncing issues from your Jira project</span>
          </div>

          {/* Description */}
          <div className="form-field">
            <label className="form-label">Description</label>
            <textarea
              className="textarea"
              placeholder="Brief project description..."
              value={formData.description}
              onChange={e => setFormData({ ...formData, description: e.target.value })}
            />
          </div>

          {/* ── Document Upload (optional) ── */}
          <div className="form-field">
            <label className="form-label">
              Project Documents
              <span className="form-label-optional"> — optional</span>
            </label>

            {/* Drop zone */}
            <div
              className={`doc-dropzone${dragging ? ' doc-dropzone-active' : ''}`}
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onClick={() => fileInputRef.current?.click()}
            >
              <UploadCloud size={28} className="doc-dropzone-icon" />
              <p className="doc-dropzone-text">
                Drag & drop files here, or <span className="doc-dropzone-link">browse</span>
              </p>
              <p className="doc-dropzone-hint">
                PDF, DOC, DOCX, TXT, MD, MMD, CSV, XLSX, RTF, HTML
              </p>
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept={ACCEPT_ATTR}
                style={{ display: 'none' }}
                onChange={e => addFiles(e.target.files)}
              />
            </div>

            {/* File list */}
            {files.length > 0 && (
              <div className="file-chip-list">
                {files.map(f => (
                  <FileChip key={f.name} file={f} onRemove={removeFile} />
                ))}
                <button
                  type="button"
                  className="file-clear-btn"
                  onClick={() => setFiles([])}
                  title="Remove all"
                >
                  <Trash2 size={12} /> Clear all
                </button>
              </div>
            )}

            <span className="form-hint">
              <Info size={11} /> Business rules and requirements will be extracted automatically
            </span>
          </div>

          {error && <div className="error">{error}</div>}

          {/* Loading step indicator */}
          {loading && loadingStep && (
            <div className="loading-step">
              <div className="spinner spinner-sm" />
              <span>{loadingStep}</span>
            </div>
          )}

          <div className="modal-actions">
            <button type="button" className="btn" onClick={onCancel} disabled={loading}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Creating…' : 'Create Project'}
            </button>
          </div>
        </form>
      </motion.div>
    </div>
  )
}

export default ProjectForm
