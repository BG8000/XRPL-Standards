import "@/index.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Toaster } from "./components/ui/sonner";
import { WalletProvider } from "./context/WalletContext";
import Navbar from "./components/Navbar";

// Pages
import HomePage from "./pages/HomePage";
import MarketplacePage from "./pages/MarketplacePage";
import ListingDetailPage from "./pages/ListingDetailPage";
import CreateListingPage from "./pages/CreateListingPage";
import MyOrdersPage from "./pages/MyOrdersPage";
import OrderDetailPage from "./pages/OrderDetailPage";
import MyListingsPage from "./pages/MyListingsPage";
import DisputesPage from "./pages/DisputesPage";
import AdminDashboardPage from "./pages/AdminDashboardPage";
import ProfilePage from "./pages/ProfilePage";
import SellerDashboardPage from "./pages/SellerDashboardPage";
import BuyerDashboardPage from "./pages/BuyerDashboardPage";

function App() {
  return (
    <WalletProvider>
      <BrowserRouter>
        <div className="min-h-screen bg-background">
          <Navbar />
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/marketplace" element={<MarketplacePage />} />
            <Route path="/listing/:id" element={<ListingDetailPage />} />
            <Route path="/create-listing" element={<CreateListingPage />} />
            <Route path="/my-orders" element={<MyOrdersPage />} />
            <Route path="/order/:id" element={<OrderDetailPage />} />
            <Route path="/my-listings" element={<MyListingsPage />} />
            <Route path="/disputes" element={<DisputesPage />} />
            <Route path="/admin" element={<AdminDashboardPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/seller-dashboard" element={<SellerDashboardPage />} />
            <Route path="/buyer-dashboard" element={<BuyerDashboardPage />} />
          </Routes>
          <Toaster position="top-right" richColors />
        </div>
      </BrowserRouter>
    </WalletProvider>
  );
}

export default App;
