import { Route, Routes } from "react-router-dom";
import { Landing } from "@/pages/Landing";
import Login from "@/pages/Login";
import Register from "@/pages/Register";
import ForgotPassword from "@/pages/ForgotPassword";
import Dashboard from "@/pages/Dashboard";
import Predict from "@/pages/Predict";
import Compare from "@/pages/Compare";
import Explorer from "@/pages/Explorer";
import DatasetExplorer from "@/pages/DatasetExplorer";
import MLLab from "@/pages/MLLab";
import History from "@/pages/History";
import Profile from "@/pages/Profile";
import AdminDashboard from "@/pages/AdminDashboard";
import NotFound from "@/pages/NotFound";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { AdminRoute, ProtectedRoute } from "@/components/layout/ProtectedRoute";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/app" element={<DashboardLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="predict" element={<Predict />} />
          <Route path="compare" element={<Compare />} />
          <Route path="explorer" element={<Explorer />} />
          <Route path="dataset" element={<DatasetExplorer />} />
          <Route path="ml-lab" element={<MLLab />} />
          <Route path="history" element={<History />} />
          <Route path="profile" element={<Profile />} />
          <Route element={<AdminRoute />}>
            <Route path="admin" element={<AdminDashboard />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
