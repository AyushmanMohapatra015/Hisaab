import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from '../worker/App'
import { registerSW } from 'virtual:pwa-register'
import { retireLegacyWorker } from '../pwa'
import '../worker/style.css'

createRoot(document.getElementById('root')!).render(<StrictMode><App/></StrictMode>)

void retireLegacyWorker().then(() => registerSW({ immediate: true }))
