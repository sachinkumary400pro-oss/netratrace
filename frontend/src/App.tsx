import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { SpeedInsights } from '@vercel/speed-insights/react'
import { AuthProvider, useAuth } from '@/context/AuthContext'
import { Layout } from '@/components/Layout'
import { LoadingScreen } from '@/components/LoadingScreen'
import { LoginPage } from '@/pages/LoginPage'
import { DashboardPage } from '@/pages/DashboardPage'
import { ComplaintsPage } from '@/pages/ComplaintsPage'
import { InvestigationsPage } from '@/pages/InvestigationsPage'
import { WebsitesPage } from '@/pages/WebsitesPage'
import { PatrolPage } from '@/pages/PatrolPage'
import { GraphPage } from '@/pages/GraphPage'
import { RiskEnginePage } from '@/pages/RiskEnginePage'
import { EvidencePage } from '@/pages/EvidencePage'
import { ReportsPage } from '@/pages/ReportsPage'
import { AdminPage } from '@/pages/AdminPage'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <LoadingScreen />
  if (!user) return <Navigate to="/login" replace />
  return <>{children}</>
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="complaints" element={<ComplaintsPage />} />
            <Route path="investigations" element={<InvestigationsPage />} />
            <Route path="websites" element={<WebsitesPage />} />
            <Route path="patrol" element={<PatrolPage />} />
            <Route path="graph" element={<GraphPage />} />
            <Route path="risk" element={<RiskEnginePage />} />
            <Route path="evidence" element={<EvidencePage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="admin" element={<AdminPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        <SpeedInsights />
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
