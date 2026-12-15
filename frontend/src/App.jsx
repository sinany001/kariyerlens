import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth.jsx";
import Layout from "./components/Layout.jsx";
import Landing from "./pages/Landing.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import NewAnalysis from "./pages/NewAnalysis.jsx";
import Result from "./pages/Result.jsx";
import Library from "./pages/Library.jsx";

function Protected({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="center-spinner"><span className="spinner" /></div>;
  if (!user) return <Navigate to="/" replace />;
  return children;
}

export default function App() {
  const { user, loading } = useAuth();
  return (
    <Layout>
      <Routes>
        <Route path="/" element={!loading && user ? <Navigate to="/dashboard" replace /> : <Landing />} />
        <Route path="/dashboard" element={<Protected><Dashboard /></Protected>} />
        <Route path="/analyze" element={<Protected><NewAnalysis /></Protected>} />
        <Route path="/analyses/:id" element={<Protected><Result /></Protected>} />
        <Route path="/library" element={<Protected><Library /></Protected>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
