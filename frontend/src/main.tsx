import { installThemeContrast } from './utils/themeContrast'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)



import './v14-immersive.css'

import './v14-unified.css'

import './v15-experience.css'

import './zenith-themes.css'

import './v17-guided.css'

import './public-explore.css'

import './dual-interface.css'

import './knowledge-sculpture.css'

installThemeContrast()
