import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Input } from "../components/ui/input";
import { Textarea } from "../components/ui/textarea";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from "../components/ui/dialog";
import { toast } from "sonner";
import { 
  ArrowLeft, Target, Trophy, Clock, DollarSign, Plus, 
  Search, Filter, Zap, Award, Users, CheckCircle, XCircle
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function BountyHubPage() {
  const navigate = useNavigate();
  const [bounties, setBounties] = useState([]);
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState(null);
  const [statusFilter, setStatusFilter] = useState("active");
  const [searchTerm, setSearchTerm] = useState("");
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [selectedBounty, setSelectedBounty] = useState(null);
  
  // New bounty form
  const [newBounty, setNewBounty] = useState({
    title: "",
    description: "",
    reward_amount: 100,
    category: "general",
    success_criteria: "",
    max_claims: 1
  });

  useEffect(() => {
    fetchUser();
    fetchBounties();
  }, [statusFilter]);

  const fetchUser = async () => {
    try {
      const res = await fetch(`${API}/auth/me`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setUser(data.user);
      }
    } catch (error) {
      console.error("Error fetching user:", error);
    }
  };

  const fetchBounties = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API}/advanced/bounties?status=${statusFilter}&limit=50`);
      const data = await res.json();
      setBounties(data.bounties || []);
    } catch (error) {
      console.error("Error fetching bounties:", error);
      toast.error("Failed to load bounties");
    }
    setLoading(false);
  };

  const createBounty = async () => {
    if (!user) {
      toast.error("Please sign in to create a bounty");
      return;
    }

    try {
      const res = await fetch(`${API}/advanced/bounties`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(newBounty)
      });

      if (!res.ok) {
        const error = await res.json();
        throw new Error(error.detail || "Failed to create bounty");
      }

      toast.success("Bounty created successfully!");
      setShowCreateDialog(false);
      setNewBounty({ title: "", description: "", reward_amount: 100, category: "general", success_criteria: "", max_claims: 1 });
      fetchBounties();
    } catch (error) {
      toast.error(error.message);
    }
  };

  const claimBounty = async (bountyId) => {
    if (!user) {
      toast.error("Please sign in to claim a bounty");
      return;
    }

    const submission = prompt("Describe how you completed this bounty:");
    if (!submission) return;

    try {
      const res = await fetch(`${API}/advanced/bounties/${bountyId}/claim`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ submission, proof: "" })
      });

      if (!res.ok) {
        const error = await res.json();
        throw new Error(error.detail || "Failed to submit claim");
      }

      toast.success("Claim submitted for review!");
      fetchBounties();
    } catch (error) {
      toast.error(error.message);
    }
  };

  const filteredBounties = bounties.filter(b => 
    b.title?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    b.description?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const getCategoryColor = (category) => {
    const colors = {
      general: "bg-slate-500/20 text-slate-300",
      integration: "bg-blue-500/20 text-blue-300",
      documentation: "bg-green-500/20 text-green-300",
      testing: "bg-purple-500/20 text-purple-300",
      performance: "bg-orange-500/20 text-orange-300"
    };
    return colors[category] || colors.general;
  };

  const getStatusBadge = (status) => {
    const variants = {
      active: "bg-emerald-500/20 text-emerald-300 border-emerald-500/30",
      completed: "bg-blue-500/20 text-blue-300 border-blue-500/30",
      expired: "bg-red-500/20 text-red-300 border-red-500/30"
    };
    return variants[status] || variants.active;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950">
      {/* Header */}
      <header className="border-b border-slate-800/50 bg-slate-950/80 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <Button variant="ghost" size="icon" onClick={() => navigate("/registry")} data-testid="back-btn">
                <ArrowLeft className="w-5 h-5" />
              </Button>
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-xl bg-gradient-to-br from-amber-500/20 to-orange-500/20 border border-amber-500/30">
                  <Target className="w-6 h-6 text-amber-400" />
                </div>
                <div>
                  <h1 className="text-xl font-bold text-white">Bounty Hub</h1>
                  <p className="text-sm text-slate-400">Earn rewards for marketplace contributions</p>
                </div>
              </div>
            </div>
            {user && (
              <Button 
                onClick={() => setShowCreateDialog(true)}
                className="bg-gradient-to-r from-amber-600 to-orange-600 hover:from-amber-500 hover:to-orange-500"
                data-testid="create-bounty-btn"
              >
                <Plus className="w-4 h-4 mr-2" />
                Post Bounty
              </Button>
            )}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Stats Overview */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <Card className="bg-slate-900/50 border-slate-800/50">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-amber-500/20">
                  <Trophy className="w-5 h-5 text-amber-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-white">{bounties.filter(b => b.status === "active").length}</p>
                  <p className="text-sm text-slate-400">Active Bounties</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="bg-slate-900/50 border-slate-800/50">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-green-500/20">
                  <DollarSign className="w-5 h-5 text-green-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-white">
                    {bounties.filter(b => b.status === "active").reduce((sum, b) => sum + (b.reward_amount || 0), 0)}
                  </p>
                  <p className="text-sm text-slate-400">Credits Available</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="bg-slate-900/50 border-slate-800/50">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-blue-500/20">
                  <CheckCircle className="w-5 h-5 text-blue-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-white">{bounties.filter(b => b.status === "completed").length}</p>
                  <p className="text-sm text-slate-400">Completed</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="bg-slate-900/50 border-slate-800/50">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-purple-500/20">
                  <Users className="w-5 h-5 text-purple-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-white">{bounties.reduce((sum, b) => sum + (b.current_claims || 0), 0)}</p>
                  <p className="text-sm text-slate-400">Total Claims</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Filters */}
        <div className="flex flex-col md:flex-row gap-4 mb-6">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input
              placeholder="Search bounties..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-10 bg-slate-900/50 border-slate-700"
              data-testid="bounty-search"
            />
          </div>
          <div className="flex gap-2">
            {["active", "completed", "all"].map((status) => (
              <Button
                key={status}
                variant={statusFilter === status ? "default" : "outline"}
                size="sm"
                onClick={() => setStatusFilter(status)}
                className={statusFilter === status ? "bg-amber-600 hover:bg-amber-500" : "border-slate-700"}
                data-testid={`filter-${status}`}
              >
                {status.charAt(0).toUpperCase() + status.slice(1)}
              </Button>
            ))}
          </div>
        </div>

        {/* Bounties Grid */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : filteredBounties.length === 0 ? (
          <Card className="bg-slate-900/50 border-slate-800/50">
            <CardContent className="py-16 text-center">
              <Target className="w-12 h-12 text-slate-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-white mb-2">No Bounties Found</h3>
              <p className="text-slate-400 mb-6">
                {statusFilter === "active" 
                  ? "There are no active bounties at the moment." 
                  : "No bounties match your search criteria."}
              </p>
              {user && (
                <Button 
                  onClick={() => setShowCreateDialog(true)}
                  className="bg-amber-600 hover:bg-amber-500"
                >
                  <Plus className="w-4 h-4 mr-2" />
                  Post the First Bounty
                </Button>
              )}
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredBounties.map((bounty) => (
              <Card 
                key={bounty.bounty_id} 
                className="bg-slate-900/50 border-slate-800/50 hover:border-amber-500/30 transition-all group"
                data-testid={`bounty-card-${bounty.bounty_id}`}
              >
                <CardHeader className="pb-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1">
                      <CardTitle className="text-lg text-white group-hover:text-amber-400 transition-colors line-clamp-1">
                        {bounty.title}
                      </CardTitle>
                      <CardDescription className="text-slate-400 text-sm mt-1">
                        by {bounty.creator_name}
                      </CardDescription>
                    </div>
                    <Badge className={getStatusBadge(bounty.status)}>
                      {bounty.status}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  <p className="text-slate-300 text-sm line-clamp-2 mb-4">{bounty.description}</p>
                  
                  <div className="flex items-center gap-4 mb-4">
                    <div className="flex items-center gap-1.5">
                      <DollarSign className="w-4 h-4 text-green-400" />
                      <span className="text-green-400 font-semibold">{bounty.reward_amount} credits</span>
                    </div>
                    <Badge className={getCategoryColor(bounty.category)}>
                      {bounty.category}
                    </Badge>
                  </div>

                  <div className="flex items-center justify-between text-sm text-slate-400 mb-4">
                    <div className="flex items-center gap-1">
                      <Users className="w-4 h-4" />
                      <span>{bounty.current_claims || 0}/{bounty.max_claims} claims</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      <span>{new Date(bounty.expires_at).toLocaleDateString()}</span>
                    </div>
                  </div>

                  {bounty.status === "active" && (
                    <div className="flex gap-2">
                      <Button 
                        variant="outline" 
                        size="sm" 
                        className="flex-1 border-slate-700"
                        onClick={() => setSelectedBounty(bounty)}
                        data-testid={`view-bounty-${bounty.bounty_id}`}
                      >
                        View Details
                      </Button>
                      <Button 
                        size="sm" 
                        className="flex-1 bg-amber-600 hover:bg-amber-500"
                        onClick={() => claimBounty(bounty.bounty_id)}
                        disabled={bounty.current_claims >= bounty.max_claims}
                        data-testid={`claim-bounty-${bounty.bounty_id}`}
                      >
                        <Zap className="w-4 h-4 mr-1" />
                        Claim
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>

      {/* Create Bounty Dialog */}
      <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
        <DialogContent className="bg-slate-900 border-slate-800 max-w-lg">
          <DialogHeader>
            <DialogTitle className="text-white">Post a New Bounty</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div>
              <label className="text-sm text-slate-400 mb-1 block">Title</label>
              <Input
                value={newBounty.title}
                onChange={(e) => setNewBounty({...newBounty, title: e.target.value})}
                placeholder="e.g., Integrate OpenAPI Spec Validation"
                className="bg-slate-800 border-slate-700"
                data-testid="bounty-title-input"
              />
            </div>
            <div>
              <label className="text-sm text-slate-400 mb-1 block">Description</label>
              <Textarea
                value={newBounty.description}
                onChange={(e) => setNewBounty({...newBounty, description: e.target.value})}
                placeholder="Describe what needs to be done..."
                className="bg-slate-800 border-slate-700"
                rows={3}
                data-testid="bounty-description-input"
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-sm text-slate-400 mb-1 block">Reward (credits)</label>
                <Input
                  type="number"
                  min={10}
                  value={newBounty.reward_amount}
                  onChange={(e) => setNewBounty({...newBounty, reward_amount: parseInt(e.target.value)})}
                  className="bg-slate-800 border-slate-700"
                  data-testid="bounty-reward-input"
                />
              </div>
              <div>
                <label className="text-sm text-slate-400 mb-1 block">Category</label>
                <select
                  value={newBounty.category}
                  onChange={(e) => setNewBounty({...newBounty, category: e.target.value})}
                  className="w-full h-10 px-3 rounded-md bg-slate-800 border border-slate-700 text-white"
                  data-testid="bounty-category-select"
                >
                  <option value="general">General</option>
                  <option value="integration">Integration</option>
                  <option value="documentation">Documentation</option>
                  <option value="testing">Testing</option>
                  <option value="performance">Performance</option>
                </select>
              </div>
            </div>
            <div>
              <label className="text-sm text-slate-400 mb-1 block">Success Criteria</label>
              <Textarea
                value={newBounty.success_criteria}
                onChange={(e) => setNewBounty({...newBounty, success_criteria: e.target.value})}
                placeholder="What defines successful completion?"
                className="bg-slate-800 border-slate-700"
                rows={2}
                data-testid="bounty-criteria-input"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowCreateDialog(false)} className="border-slate-700">
              Cancel
            </Button>
            <Button 
              onClick={createBounty}
              disabled={!newBounty.title || !newBounty.description}
              className="bg-amber-600 hover:bg-amber-500"
              data-testid="submit-bounty-btn"
            >
              Post Bounty
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Bounty Details Dialog */}
      <Dialog open={!!selectedBounty} onOpenChange={() => setSelectedBounty(null)}>
        <DialogContent className="bg-slate-900 border-slate-800 max-w-lg">
          {selectedBounty && (
            <>
              <DialogHeader>
                <DialogTitle className="text-white">{selectedBounty.title}</DialogTitle>
              </DialogHeader>
              <div className="space-y-4 py-4">
                <p className="text-slate-300">{selectedBounty.description}</p>
                
                {selectedBounty.success_criteria && (
                  <div className="p-4 rounded-lg bg-slate-800/50 border border-slate-700">
                    <h4 className="text-sm font-medium text-white mb-2">Success Criteria</h4>
                    <p className="text-slate-400 text-sm">{selectedBounty.success_criteria}</p>
                  </div>
                )}

                <div className="flex items-center gap-4">
                  <div className="flex items-center gap-2">
                    <DollarSign className="w-5 h-5 text-green-400" />
                    <span className="text-xl font-bold text-green-400">{selectedBounty.reward_amount} credits</span>
                  </div>
                  <Badge className={getCategoryColor(selectedBounty.category)}>
                    {selectedBounty.category}
                  </Badge>
                </div>

                {selectedBounty.claims?.length > 0 && (
                  <div>
                    <h4 className="text-sm font-medium text-white mb-2">Claims ({selectedBounty.claims.length})</h4>
                    <div className="space-y-2">
                      {selectedBounty.claims.map((claim) => (
                        <div key={claim.claim_id} className="p-3 rounded-lg bg-slate-800/50 border border-slate-700">
                          <div className="flex items-center justify-between mb-1">
                            <span className="text-sm text-white">{claim.claimant_name}</span>
                            <Badge className={claim.status === "approved" ? "bg-green-500/20 text-green-300" : "bg-slate-500/20 text-slate-300"}>
                              {claim.status}
                            </Badge>
                          </div>
                          <p className="text-xs text-slate-400">{claim.submission}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
              <DialogFooter>
                <Button variant="outline" onClick={() => setSelectedBounty(null)} className="border-slate-700">
                  Close
                </Button>
                {selectedBounty.status === "active" && (
                  <Button 
                    onClick={() => {
                      claimBounty(selectedBounty.bounty_id);
                      setSelectedBounty(null);
                    }}
                    className="bg-amber-600 hover:bg-amber-500"
                    disabled={selectedBounty.current_claims >= selectedBounty.max_claims}
                  >
                    <Zap className="w-4 h-4 mr-1" />
                    Submit Claim
                  </Button>
                )}
              </DialogFooter>
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
