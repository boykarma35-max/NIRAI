import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/layout/Layout.jsx'
import ImageToVideoPage from './pages/ImageToVideoPage.jsx'
import TextToVideoPage from './pages/TextToVideoPage.jsx'
import ImageGenerationPage from './pages/ImageGenerationPage.jsx'
import JobsPage from './pages/JobsPage.jsx'
import JobDetailPage from './pages/JobDetailPage.jsx'
import DownloadsPage from './pages/DownloadsPage.jsx'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Navigate to="/image-to-video" replace />} />
        <Route path="/image-to-video" element={<ImageToVideoPage />} />
        <Route path="/text-to-video" element={<TextToVideoPage />} />
        <Route path="/image-generation" element={<ImageGenerationPage />} />
        <Route path="/jobs" element={<JobsPage />} />
        <Route path="/jobs/:jobId" element={<JobDetailPage />} />
        <Route path="/downloads" element={<DownloadsPage />} />
        <Route path="*" element={<Navigate to="/image-to-video" replace />} />
      </Routes>
    </Layout>
  )
}
