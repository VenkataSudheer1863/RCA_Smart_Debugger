import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import Dashboard from './pages/Dashboard'
import ProjectPage from './pages/ProjectPage'
import IssueDetails from './pages/IssueDetails'
import ThemeToggle from './components/ThemeToggle'
import './App.css'

const pageVariants = {
  initial:  { opacity: 0, y: 12 },
  animate:  { opacity: 1, y: 0, transition: { duration: 0.35, ease: [0.25, 0.1, 0.25, 1] } },
  exit:     { opacity: 0, y: -8, transition: { duration: 0.2 } },
}

function AnimatedRoutes() {
  const location = useLocation()
  return (
    <AnimatePresence mode="wait">
      <Routes location={location} key={location.pathname}>
        <Route path="/" element={<PageWrap><Dashboard /></PageWrap>} />
        <Route path="/project/:projectName" element={<PageWrap><ProjectPage /></PageWrap>} />
        <Route path="/project/:projectName/issue/:ticketId" element={<PageWrap><IssueDetails /></PageWrap>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AnimatePresence>
  )
}

function PageWrap({ children }) {
  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate" exit="exit">
      {children}
    </motion.div>
  )
}

function App() {
  return (
    <Router>
      <div className="app">
        <ThemeToggle />
        <AnimatedRoutes />
      </div>
    </Router>
  )
}

export default App
