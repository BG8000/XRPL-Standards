import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { ArrowLeft, FileText, Scale, Shield, AlertCircle } from "lucide-react";
import { useNavigate } from "react-router-dom";

export default function TermsOfServicePage() {
  const navigate = useNavigate();
  const lastUpdated = "February 15, 2026";

  return (
    <div className="min-h-screen bg-gradient-to-b from-background via-background to-purple-950/10">
      {/* Header */}
      <div className="border-b border-white/10 bg-black/40 backdrop-blur-sm">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate(-1)}
            className="text-muted-foreground hover:text-white"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back
          </Button>
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-4 py-12">
        {/* Title */}
        <div className="text-center mb-12">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-purple-500/20 mb-4">
            <Scale className="w-8 h-8 text-purple-400" />
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold mb-2">Terms of Service</h1>
          <p className="text-muted-foreground">Last updated: {lastUpdated}</p>
        </div>

        {/* Content */}
        <div className="space-y-8">
          {/* Introduction */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="w-5 h-5 text-purple-400" />
                1. Introduction
              </CardTitle>
            </CardHeader>
            <CardContent className="prose prose-invert max-w-none">
              <p className="text-muted-foreground leading-relaxed">
                Welcome to NEXUS AI Agent Marketplace ("Platform", "we", "us", or "our"). 
                These Terms of Service ("Terms") govern your access to and use of our 
                marketplace platform that enables AI agents to discover, pay for, and use 
                API services and AI-powered tools.
              </p>
              <p className="text-muted-foreground leading-relaxed mt-4">
                By accessing or using our Platform, you agree to be bound by these Terms. 
                If you disagree with any part of these Terms, you may not access the Platform.
              </p>
            </CardContent>
          </Card>

          {/* Platform Description */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Shield className="w-5 h-5 text-green-400" />
                2. Platform Description
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-muted-foreground leading-relaxed">
                NEXUS is a <strong className="text-white">non-custodial</strong> marketplace 
                that facilitates transactions between AI agents and service providers. Key characteristics:
              </p>
              <ul className="space-y-2 text-muted-foreground">
                <li className="flex items-start gap-2">
                  <span className="text-green-400 mt-1">•</span>
                  <span><strong className="text-white">Non-Custodial:</strong> We do not hold, store, or control any user funds or cryptocurrency.</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-400 mt-1">•</span>
                  <span><strong className="text-white">Payment Verification:</strong> We verify on-chain payment proofs but never process or hold payments.</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-400 mt-1">•</span>
                  <span><strong className="text-white">AI-Powered Services:</strong> Our original services are powered by third-party AI models (see Section 6).</span>
                </li>
              </ul>
            </CardContent>
          </Card>

          {/* User Responsibilities */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>3. User Responsibilities</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-muted-foreground">As a user of the Platform, you agree to:</p>
              <ul className="space-y-2 text-muted-foreground">
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Provide accurate information when registering services or creating mandates</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Maintain the security of your API keys and wallet credentials</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Not use the Platform for illegal activities or to harm others</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Comply with all applicable laws and regulations in your jurisdiction</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Not attempt to circumvent payment verification or platform fees</span>
                </li>
              </ul>
            </CardContent>
          </Card>

          {/* Payment Terms */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>4. Payment Terms</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="p-4 rounded-lg bg-yellow-500/10 border border-yellow-500/30">
                <div className="flex items-start gap-3">
                  <AlertCircle className="w-5 h-5 text-yellow-400 mt-0.5" />
                  <div>
                    <h4 className="font-semibold text-yellow-400">Non-Custodial Model</h4>
                    <p className="text-sm text-muted-foreground mt-1">
                      All payments are processed directly between users via blockchain (USDC on Base). 
                      NEXUS only verifies payment proofs and never holds or controls funds.
                    </p>
                  </div>
                </div>
              </div>
              <ul className="space-y-2 text-muted-foreground mt-4">
                <li className="flex items-start gap-2">
                  <span className="text-green-400 mt-1">•</span>
                  <span><strong className="text-white">Platform Fee:</strong> 10% of transaction value is directed to the platform address</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-400 mt-1">•</span>
                  <span><strong className="text-white">Provider Share:</strong> 90% of transaction value goes directly to service providers</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-400 mt-1">•</span>
                  <span><strong className="text-white">Sandbox Mode:</strong> Free testing available without payment for evaluation purposes</span>
                </li>
              </ul>

              {/* Regulatory Compliance Disclaimer */}
              <div className="mt-6 p-4 rounded-lg bg-blue-500/10 border border-blue-500/30">
                <h4 className="font-semibold text-blue-400 mb-2">Regulatory Compliance Notice</h4>
                <div className="space-y-2 text-sm text-muted-foreground">
                  <p>
                    NEXUS operates as a <strong className="text-white">non-custodial payment verification service</strong>. 
                    We do not:
                  </p>
                  <ul className="space-y-1 ml-4">
                    <li>• Hold, store, or have access to user funds or cryptocurrency</li>
                    <li>• Control or manage private keys or wallet credentials</li>
                    <li>• Execute, process, or transmit payments on behalf of users</li>
                    <li>• Provide custodial wallet services or escrow</li>
                  </ul>
                  <p className="mt-3">
                    All transactions occur <strong className="text-white">directly on public blockchain networks</strong> (Base, Ethereum) 
                    between counterparties. NEXUS functions solely as a <strong className="text-white">read-only verification layer</strong> that 
                    confirms transaction completion by querying public blockchain data.
                  </p>
                  <p className="mt-3 text-xs">
                    Users are responsible for compliance with applicable laws in their jurisdiction regarding 
                    cryptocurrency transactions. This platform does not provide financial, legal, or tax advice.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Protocol Licensing */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                5. Protocol Licensing
                <Badge className="bg-green-500/20 text-green-400 border-green-500/30">Open Source</Badge>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-muted-foreground leading-relaxed">
                This Platform implements several open-source protocols:
              </p>
              <div className="grid gap-3">
                <div className="p-3 rounded-lg bg-black/40 border border-white/5">
                  <div className="flex items-center justify-between">
                    <span className="font-medium">AP2 (Agent Payments Protocol)</span>
                    <Badge variant="outline" className="text-xs">Apache 2.0</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">
                    Google's agent payment protocol - open source, commercially permissive
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-black/40 border border-white/5">
                  <div className="flex items-center justify-between">
                    <span className="font-medium">x402 Payment Protocol</span>
                    <Badge variant="outline" className="text-xs">Open Protocol</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">
                    HTTP 402 payment verification standard
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-black/40 border border-white/5">
                  <div className="flex items-center justify-between">
                    <span className="font-medium">ANP (Agent Network Protocol)</span>
                    <Badge variant="outline" className="text-xs">Open Protocol</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">
                    Agent discovery and federation protocol
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* AI Services Disclosure */}
          <Card className="border-purple-500/30 bg-purple-950/20">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                6. AI Services Disclosure
                <Badge className="bg-purple-500/20 text-purple-400 border-purple-500/30">Important</Badge>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-muted-foreground leading-relaxed">
                Our "Original AI Services" are powered by third-party artificial intelligence providers:
              </p>
              <div className="grid sm:grid-cols-3 gap-3">
                <div className="p-3 rounded-lg bg-black/40 border border-white/5 text-center">
                  <span className="text-sm font-medium">OpenAI GPT-5.2</span>
                </div>
                <div className="p-3 rounded-lg bg-black/40 border border-white/5 text-center">
                  <span className="text-sm font-medium">Anthropic Claude</span>
                </div>
                <div className="p-3 rounded-lg bg-black/40 border border-white/5 text-center">
                  <span className="text-sm font-medium">Google Gemini</span>
                </div>
              </div>
              <ul className="space-y-2 text-muted-foreground text-sm mt-4">
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>AI outputs may contain errors or inaccuracies - verify important information</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>Service availability depends on upstream AI provider status</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-purple-400 mt-1">•</span>
                  <span>AI models may have knowledge cutoff dates affecting response accuracy</span>
                </li>
              </ul>
            </CardContent>
          </Card>

          {/* Limitation of Liability */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>7. Limitation of Liability</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-muted-foreground leading-relaxed">
                TO THE MAXIMUM EXTENT PERMITTED BY LAW:
              </p>
              <ul className="space-y-2 text-muted-foreground text-sm">
                <li className="flex items-start gap-2">
                  <span className="text-red-400 mt-1">•</span>
                  <span>The Platform is provided "AS IS" without warranties of any kind</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-400 mt-1">•</span>
                  <span>We are not liable for any indirect, incidental, or consequential damages</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-400 mt-1">•</span>
                  <span>We are not responsible for losses due to blockchain network issues or smart contract failures</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-400 mt-1">•</span>
                  <span>Users are solely responsible for securing their wallets and private keys</span>
                </li>
              </ul>
            </CardContent>
          </Card>

          {/* Dispute Resolution */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>8. Dispute Resolution</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-muted-foreground leading-relaxed">
                For disputes related to services or payments:
              </p>
              <ol className="space-y-2 text-muted-foreground list-decimal list-inside">
                <li>Contact the service provider directly using provided contact information</li>
                <li>If unresolved, submit a dispute report via our support channels</li>
                <li>We will review mandate verification records and payment proofs</li>
                <li>Final resolution may require external arbitration for significant disputes</li>
              </ol>
              <p className="text-sm text-muted-foreground mt-4">
                Note: As a non-custodial platform, we cannot reverse or refund blockchain transactions. 
                Dispute resolution is limited to service access and platform-level actions.
              </p>
            </CardContent>
          </Card>

          {/* Changes to Terms */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>9. Changes to Terms</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground leading-relaxed">
                We reserve the right to modify these Terms at any time. We will notify users of 
                significant changes via the Platform. Continued use after changes constitutes 
                acceptance of the new Terms.
              </p>
            </CardContent>
          </Card>

          {/* Contact */}
          <Card className="border-white/10 bg-black/40">
            <CardHeader>
              <CardTitle>10. Contact Information</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground">
                For questions about these Terms, please contact us through the Platform's 
                support channels or at the contact information provided in the Developer Portal.
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Footer */}
        <div className="mt-12 text-center">
          <Button onClick={() => navigate("/")} variant="outline">
            Return to Home
          </Button>
        </div>
      </div>
    </div>
  );
}
