import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'



createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <div>
      <h1>Olá mundo</h1>
    </div>
  </StrictMode>,
)
