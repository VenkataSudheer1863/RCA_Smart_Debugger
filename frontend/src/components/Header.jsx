import React from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Bug } from 'lucide-react'
import './Header.css'

function Header() {
  const navigate = useNavigate()

  return (
    <div className="app-header">
      <div className="app-header-content">
        <motion.div
          className="app-logo"
          onClick={() => navigate('/')}
          whileHover={{ opacity: 0.9 }}
          whileTap={{ scale: 0.97 }}
        >
          <div className="logo-icon">
            <Bug size={24} />
          </div>
          <div>
            <div className="logo-text">Smart Debugger</div>
            <div className="logo-subtitle">AI Debugging Platform</div>
          </div>
        </motion.div>
      </div>
    </div>
  )
}

export default Header
